"""Regression checks with isolated synthetic project data."""
import json
import sys
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from bugs import Catalog


class BugCatalogTest(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.base = self.root / ".ai" / "bugs"
        (self.base / "ads").mkdir(parents=True)
        self.md = self.base / "BUG_INDEX.md"
        self.manifest = self.base / "bugindex.json"
        self.patterns = self.root / "patterns.md"
        self.patterns.write_text("### Pattern ID: PAT-ADS-001\nCallback trễ\n", encoding="utf8")
        self.rows = []
        lines = []
        for i, (title, status) in enumerate([("Mất callback", "VERIFIED"),
                ("Callback khi thoát", "REGRESSION"), ("Activity crash", "FIXED")], 1):
            key = f"BUG-{i:04}"
            path = f"ads/{key}.json"
            data = dict(id=key, status=status, title=title, severity="high", feature="ads",
                        affected_symbols=["AdsManager"], global_pattern="PAT-ADS-001")
            self.rows.append(dict(**data, shard=".ai/bugs/" + path))
            self.write(self.base / path, dict(**data, symptoms=["timedout"], fix="cleanup",
                                             root_cause="late", verification_result="passed"))
            lines.append(f"| [{key}]({path}) | {status} | Ads | {title} |")
        self.md.write_text("\n".join(lines), encoding="utf8")
        self.write(self.manifest, dict(schema="bug-index-manifest-v2", bugs=self.rows))
        self.first = self.base / "ads/BUG-0001.json"
        self.args = SimpleNamespace(query="mat callback", feature=None, deep=False,
                                    id=None, verified=True, limit=3)

    def write(self, path, data):
        path.write_text(json.dumps(data, ensure_ascii=False), encoding="utf8")

    def catalog(self):
        return Catalog(self.root, self.patterns)

    def test_scope_ranking_and_recurrence(self):
        db = self.catalog()
        result = db.search(self.args)
        self.assertEqual([m["id"] for m in result["verified_candidates"]], ["BUG-0001"])
        self.assertEqual(list(db.loaded), ["BUG-0001"])
        self.assertEqual(db.stats()["regression_ids"], ["BUG-0002"])
        self.assertEqual(db.stats("ui")["regression_records"], 0)
        self.args.id = "BUG-0002"
        self.assertEqual(db.search(self.args)["matches"][0]["id"], "BUG-0001")
        self.args.id, self.args.query, self.args.deep = None, "timedout", True
        self.assertEqual(len(db.search(self.args)["matches"]), 1)
        db.check()
        self.assertFalse(db.errors)

    def test_disputed_status_never_recommended(self):
        for path in (self.md, self.first):
            original = path.read_text(encoding="utf8")
            path.write_text(original.replace("VERIFIED", "REGRESSION"), encoding="utf8")
            db = self.catalog()
            result = db.search(self.args)
            self.assertTrue(db.errors)
            self.assertEqual(result["verified_candidates"], [])
            self.assertEqual(result["matches"], [])
            self.args.id = "BUG-0001"
            self.assertFalse(self.catalog().search(self.args)["matches"])
            self.args.id = None
            path.write_text(original, encoding="utf8")

    def test_bad_link_duplicate_and_orphan(self):
        text = self.md.read_text(encoding="utf8")
        self.md.write_text(text.replace("[BUG-0001](ads/BUG-0001.json)",
                           "BUG-0001 | VERIFIED | otherads/BUG-0001.json"), encoding="utf8")
        self.write(self.manifest, dict(schema="bug-index-manifest-v2", bugs=self.rows + self.rows[:1]))
        self.write(self.base / "ads/BUG-9999.json", {})
        db = self.catalog()
        db.check()
        self.assertEqual(len(db.errors), 3, db.errors)

    def test_unsafe_path_rejected(self):
        self.rows[0]["shard"] = "../BUG-0001.json"
        self.write(self.manifest, dict(schema="bug-index-manifest-v2", bugs=self.rows))
        db = self.catalog()
        self.assertEqual(db.detail("BUG-0001"), {})
        self.assertTrue(db.errors)

    def test_legacy_read_only(self):
        original = self.first.read_bytes()
        self.write(self.manifest, {"bugs": [json.loads(original)]})
        db = self.catalog()
        self.assertTrue(db.legacy)
        self.assertEqual(db.detail("BUG-0001")["fix"], "cleanup")
        self.assertEqual(original, self.first.read_bytes())


if __name__ == "__main__":
    unittest.main()
