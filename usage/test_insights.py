import io
import unittest
from contextlib import redirect_stdout

import insights


def row(version, seconds, tokens, **data):
    if version:
        data["skill_versions"] = {"sample": version}
    return ("2026-01-01", "demo", "docs", "id", seconds, tokens, "task_complete", data)


def render(rows, limit=5):
    buf = io.StringIO()
    with redirect_stdout(buf):
        insights.explain(rows, limit)
    return buf.getvalue()


class InsightsTest(unittest.TestCase):
    def test_disjoint_windows_and_legacy(self):
        output = render([row(None, 3, 42),
                         row("v1", 2, 18, windows=[[5, ["sample"], []],
                             [9, ["other", "sample"], []], [4, [], []]],
                             skill_activity={"sample": dict(ms=40, calls=2, paired=1, bytes=17)})])
        self.assertIn("turns 2 with windows 1", output)
        self.assertIn("single=5 shared=9 unknown=4", output)
        self.assertIn("sample paired/calls 1/2 ms 40 bytes 17 single-window tokens 5", output)

    def test_rollback_missing_metrics_and_cohorts(self):
        a = row("a", 5, 4, repeated_reads=0)
        b = row("b", 7, 9)
        rows = [a, row("a", 9, None), (b[0], "another", *b[2:]),
                (*b[:2], "ui", *b[3:]), (*b[:6], "turn_aborted", b[7]), b, a]
        self.assertEqual(len(insights.comparisons(rows)), 2)
        output = render(rows)
        self.assertIn("a n=2 seconds=7(2) tokens=4(1) repeated_reads=0(1) -> b n=1", output)
        self.assertIn("repeated_reads=missing -> a n=1", output)

    def test_rank_and_bound(self):
        rows = [row(None, 3, 1, repeated_reads=2, repeated_checks=40),
                row(None, 4, 2, repeated_reads=1, phase_bytes={"index": 65536},
                    phases={"wait": [1, 1, 11000]})]
        output = render(rows, 1)
        self.assertIn("repeated_reads turns 2 sum 3", output)
        self.assertNotIn("repeated_checks", output)
        self.assertIn("wait_ms turns 1", render(rows))
        self.assertIn("index_bytes turns 1", render(rows))

    def test_week_boundary(self):
        now = insights.datetime.fromisoformat("2026-01-08T00:00:00")
        old = row(None, 50, 100)
        new = ("2026-01-07", *row(None, 10, 40)[1:])
        out = io.StringIO()
        with redirect_stdout(out):
            insights.weekly([old, new], 5, now)
        self.assertIn("matched groups 1 of 1", out.getvalue())
        self.assertIn("tokens=40(1)", out.getvalue())
