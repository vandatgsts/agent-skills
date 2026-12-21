"""Isolated accounting regressions. No access to user sessions or usage.sqlite."""
import json
import io
from contextlib import redirect_stdout
from datetime import datetime, timedelta, timezone
import os
import sqlite3
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from uuid import uuid4

import usage


class UsageTest(unittest.TestCase):
    def setUp(self):
        self.now = datetime.now(timezone.utc)
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.thread = str(uuid4())
        self.log = self.root / "sessions" / (self.thread + ".jsonl")
        self.log.parent.mkdir()
        self.enterContext(patch.multiple(usage, HERE=self.root, HOME=self.root))
        self.enterContext(patch.dict(os.environ, CODEX_THREAD_ID=self.thread))
        self.enterContext(patch.object(sys, "argv", ["usage.py", "track", "--category", "test"]))
        self.db = sqlite3.connect(self.root / "usage.sqlite")
        self.addCleanup(self.db.close)
        self.event("session_meta", "session_meta", id=self.thread, cwd="demo")

    def event(self, kind, event="event_msg", **kwargs):
        with self.log.open("a", encoding="utf8") as stream:
            print(json.dumps(dict(timestamp=self.now.isoformat(), type=event,
                                  payload=dict(type=kind, **kwargs))), file=stream)

    def tokens(self, total, **kwargs):
        self.event("token_count", info=dict(total_token_usage=dict(total_tokens=total, **kwargs)))

    def read(self, turn):
        count, detail = self.db.execute(
            "SELECT tokens,metrics FROM tasks JOIN details USING(thread,id) WHERE id=?",
            (turn,)).fetchone()
        return count, json.loads(detail)

    def test_partial_counter_is_not_zero(self):
        self.event("task_started", turn_id="first")
        self.tokens(100)
        self.event("task_complete")
        usage.main()
        self.event("task_started", turn_id="second")
        self.tokens(120, input_tokens=115, output_tokens=5)
        self.event("task_complete")
        usage.main()
        count, detail = self.read("second")
        self.assertEqual(count, 20)
        self.assertNotIn("input_tokens", detail)
        self.assertNotIn("output_tokens", detail)

    def test_duplicate_events_and_noop_refresh(self):
        self.event("task_started", turn_id="a")
        self.event("function_call", "response_item", name="exec_command",
                   arguments=json.dumps({"cmd": "@'\ngradlew assembleDebug\n'@"}), call_id="c")
        self.tokens(10, input_tokens=8, cached_input_tokens=4, output_tokens=2)
        usage.main()
        self.event("task_started", turn_id="a")
        self.event("function_call_output", "response_item", call_id="c", output="ignored")
        self.tokens(10, input_tokens=8, cached_input_tokens=4, output_tokens=2)
        self.event("task_complete")
        usage.main()
        count, detail = self.read("a")
        self.assertEqual((count, detail["uncached_input_tokens"]), (10, 4))
        self.assertEqual((detail["calls"], detail["assembly_calls"]), (1, 0))
        usage.sync(self.db, self.thread)
        self.assertEqual(self.db.total_changes, 0)

    def test_counter_reset(self):
        self.tokens(50, input_tokens=10, output_tokens=40)
        self.event("task_started", turn_id="reset")
        self.tokens(25, input_tokens=20, output_tokens=5)
        self.event("task_complete")
        usage.main()
        count, detail = self.read("reset")
        self.assertIsNone(count)
        self.assertNotIn("input_tokens", detail)

    def test_windows_and_report(self):
        skills = self.root / "skills"
        for name in ("alpha", "beta"):
            folder = skills/name
            folder.mkdir(parents=True)
            (folder/"SKILL.md").write_text("private")
        self.enterContext(patch.object(usage.metrics, "ROOTS", [skills]))
        self.now = datetime.now(timezone.utc) + timedelta(seconds=1)
        self.tokens(20)
        self.event("task_started", turn_id="task")
        self.tokens(25)
        for i, name in enumerate(("alpha", "alpha", "beta")):
            self.event("function_call", "response_item", name="exec_command", call_id=str(i),
                       arguments=json.dumps({"cmd": f"Get-Content /skills/{name}/SKILL.md"}))
            if i == 0:
                usage.main()
            self.now += timedelta(seconds=1)
            self.event("function_call_output", "response_item", call_id=str(i), output="private")
            if i == 0:
                self.tokens(30)
        self.tokens(40)
        self.event("task_complete", duration_ms=3000)
        usage.main()
        total, data = self.read("task")
        self.assertEqual(total, 20)
        self.assertEqual(data["windows"], [[5, [], []], [5, ["alpha"], ["docs"]],
                                           [10, ["alpha", "beta"], ["docs"]]])
        self.assertEqual(data["skill_activity"]["alpha"]["ms"], 2000)
        self.assertEqual(data["phase_bytes"]["docs"], 21)
        self.assertTrue(data["skill_versions"]["alpha"])
        self.assertEqual(data["repeated_skill_reads"], 1)
        self.assertEqual(data["identical_results"], 1)
        self.assertNotIn("private", json.dumps(data))
        with redirect_stdout(io.StringIO()), patch.object(sys, "argv", ["usage.py", "report"]):
            usage.main()
        csv = next(self.root.glob("report-*.csv")).read_text(encoding="utf-8-sig")
        self.assertIn("skill_versions", csv)
        self.assertNotIn("private", csv)

    def test_retention(self):
        now = self.now
        self.now -= timedelta(days=31)
        self.event("task_started", turn_id="old")
        self.event("task_complete")
        self.event("task_started", turn_id="pending")
        self.now = now
        usage.main()
        self.assertEqual(self.db.execute("SELECT id FROM tasks").fetchall(), [("pending",)])
        self.assertFalse(self.db.execute("SELECT * FROM details").fetchall())
        self.assertTrue(self.log.exists())
        old = self.root/"report-20260101-000000-123456.csv"
        unrelated = self.root/"report-20260101-000000-234567.csv"
        old.write_text("local_start,project,category,turn_id,seconds,tokens,status,calls")
        unrelated.write_text("other")
        for path in (old, unrelated):
            os.utime(path, (1, 1))
        usage.prune(self.db, now)
        self.assertFalse(old.exists())
        self.assertTrue(unrelated.exists())
        usage.main()
        self.assertEqual(self.db.execute("SELECT count(*) FROM tasks").fetchone()[0], 1)

    def test_reset_then_recovery(self):
        self.tokens(50)
        self.event("task_started", turn_id="reset")
        self.tokens(5)
        self.tokens(70)
        self.event("task_complete")
        usage.main()
        count, detail = self.read("reset")
        self.assertIsNone(count)
        self.assertEqual(detail["windows"], [])


    def test_legacy_checkpoint_and_details(self):
        self.event("task_started", turn_id="v1")
        self.tokens(15)
        self.event("task_complete")
        self.event("task_started", turn_id="v2")
        self.event("function_call", "response_item", name="exec_command", call_id="pending",
                   arguments=json.dumps({"cmd": "rg example"}))
        usage.main()
        with self.db:
            state = json.loads(self.db.execute("SELECT state FROM progress").fetchone()[0])
            state["waiting"]["pending"].pop()
            for key in ("result_hashes", "windows", "names", "labels", "skill_versions", "skill_activity"):
                state.pop(key, None)
            self.db.execute("UPDATE progress SET state=?", (json.dumps(state),))
            self.db.execute("UPDATE details SET metrics='{}'")
        self.event("function_call_output", "response_item", call_id="pending", output="ok")
        self.tokens(25)
        self.event("task_complete")
        usage.main()
        self.assertEqual(self.read("v1"), (15, {}))
        self.assertEqual(self.read("v2")[1]["windows"], [[10, [], ["read"]]])


if __name__ == "__main__":
    unittest.main()
