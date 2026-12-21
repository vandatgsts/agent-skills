import io
import json
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from index_v4 import PlatformConfig, UPDATE_SCHEMA, run


class FinishBootstrapTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        self.config = PlatformConfig(
            key="flutter", platform="flutter", language="dart",
            summary_markdown=".ai/indexes/CODE_INDEX_FLUTTER.md",
            index_manifest=".ai/indexes/codeindex_flutter.json",
            symbol_manifest=".ai/indexes/symbols/flutter_symbols.json",
            architecture_dir=".ai/indexes/flutter", symbol_dir=".ai/indexes/symbols/flutter",
            source_globs=("lib/*.dart",), excludes=(), concern_patterns=(),
        )
        (self.root / "lib").mkdir()
        (self.root / "lib/keys.dart").write_text(
            "class Keys {\n  static const units = <Placement, String>{\n"
            "    Placement.splash: 'ca-app-pub-1234567891234567/1234567890',\n  };\n}\n",
            encoding="utf-8",
        )
        self.command("init")

    def command(self, *args):
        output = io.StringIO()
        with patch.object(sys, "argv", ["wrapper", str(self.root), *args]), redirect_stdout(output):
            run(self.config)
        return output.getvalue()

    def add(self, **data):
        update = self.root / "update.json"
        update.write_text(json.dumps({"schema": UPDATE_SCHEMA, **data}), encoding="utf-8")
        self.command("upsert", "--input", str(update))

    def generation(self):
        return json.loads((self.root / self.config.index_manifest).read_bytes())["generation"]

    def test_finish_collects_all_batches_and_repeat_preserves_generation(self):
        description = "Android splash uses High 1234567890."
        self.add(features=[{"id": "ads", "description": description}])
        self.add(sources=[{
            "path": "lib/keys.dart", "architecture": {"purpose": "Ad unit configuration"},
            "symbols": [{"name": "units", "qualified_name": "Keys.units", "type": "field",
                         "signature": "static const units", "start_line": 2, "end_line": 4}],
        }])
        self.add(flows=[{"id": "startup", "steps": [description]}])
        before = self.generation()
        self.command("validate")
        self.command("normalize")
        self.assertEqual(before, self.generation())
        self.command("finish-bootstrap")
        self.assertEqual(before + 1, self.generation())
        for folder in ["features", "flows"]:
            path, = (self.root / self.config.architecture_dir / folder).glob("*.json")
            self.assertIn("Keys.units[Placement.splash]", path.read_text(encoding="utf-8"))
        self.command("finish-bootstrap")
        self.assertEqual(before + 1, self.generation())

    def test_finish_requires_complete_initial_full_scope_before_writing(self):
        before = self.generation()
        with self.assertRaisesRegex(SystemExit, "Source coverage mismatch"):
            self.command("finish-bootstrap")
        self.assertEqual(before, self.generation())

    def test_staged_validation_checks_the_live_tree_without_touching_its_index(self):
        self.add(sources=[{"path": "lib/keys.dart", "architecture": {}, "symbols": []}])
        before = self.generation()
        with tempfile.TemporaryDirectory() as directory:
            live = Path(directory)
            (live / "lib").mkdir()
            source = live / "lib/keys.dart"
            source.write_bytes((self.root / "lib/keys.dart").read_bytes())
            self.command("validate", "--source-root", directory)
            (live / "lib/new.dart").write_text("void added() {}", encoding="utf-8")
            with self.assertRaisesRegex(SystemExit, "Source coverage mismatch"):
                self.command("validate", "--source-root", directory)
            source.write_text("class Changed {}", encoding="utf-8")
            with self.assertRaisesRegex(SystemExit, "hash is stale"):
                self.command("validate", "--source-root", directory)
            self.assertFalse((live / ".ai").exists())
        self.assertEqual(before, self.generation())
        self.command("validate")

    def test_missing_live_root_cannot_pass_for_empty_index(self):
        with self.assertRaisesRegex(SystemExit, "Source root does not exist"):
            self.command("validate", "--source-root", str(self.root / "absent"))
