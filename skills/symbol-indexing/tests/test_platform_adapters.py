"""Integration checks for standalone adapters and existing project wrappers."""
import hashlib
import importlib.util
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

SKILL = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(SKILL / 'scripts'))
from index_v4 import UPDATE_SCHEMA
from lookup_v5 import lookup


class PlatformAdapterTests(unittest.TestCase):
    def test_standalone_sync_and_legacy_entry_points(self):
        for key, folder, path, declaration in (
            ('flutter', 'android-flutter-code-index', 'lib/sample.dart', 'class Sample {}'),
            ('android', 'android-kotlin-code-index', 'android/app/src/main/kotlin/Sample.kt',
             'class Sample'),
        ):
            with self.subTest(platform=key), tempfile.TemporaryDirectory() as temp:
                root = Path(temp).resolve()
                source = root / path
                source.parent.mkdir(parents=True)
                source.write_text(declaration + '\n', encoding='utf-8')
                # The merged skill must work even without sibling compatibility scripts.
                standalone = root / 'isolated install' / 'symbol-indexing'
                for part in ('scripts', 'platforms'):
                    shutil.copytree(SKILL / part, standalone / part,
                                    ignore=shutil.ignore_patterns('__pycache__'))
                adapter = standalone / 'platforms' / (key + '.py')
                legacy = SKILL.parent / folder / 'scripts' / f'index_{key}_v4.py'

                def cli(*args):
                    result = subprocess.run([sys.executable, '-I', '-B', *args],
                                            cwd=root, capture_output=True)
                    self.assertEqual(result.returncode, 0, result.stderr.decode(errors='replace'))

                cli(adapter, root, 'init')
                envelope = {
                    'schema': UPDATE_SCHEMA, 'expected_generation': 0,
                    'sources': [{
                        'path': path, 'source_hash': hashlib.sha256(source.read_bytes()).hexdigest(),
                        'architecture': {'purpose': 'Adapter fixture'},
                        'symbols': [{'name': 'Sample', 'qualified_name': 'Sample', 'type': 'class',
                                     'signature': 'class Sample', 'start_line': 1, 'end_line': 1}],
                    }],
                }
                spec = importlib.util.spec_from_file_location(
                    'isolated_sync', standalone / 'scripts/sync_v5.py')
                sync = importlib.util.module_from_spec(spec)
                spec.loader.exec_module(sync)
                sync.project_upsert(root, key, envelope)
                found = lookup(root, key, 'qualified', 'Sample', record=True)
                self.assertEqual(found['status'], 'current')
                self.assertEqual(found['targets'][0]['record']['file'], path)
                cli(adapter, root, 'validate')
                # A standalone install does not ship the sibling compatibility paths.
                if not legacy.exists() and not (SKILL.parent / folder).exists():
                    continue
                cli(legacy, root, 'validate')
                cli('-c', 'import sys; sys.path.insert(0, sys.argv[1]); '
                    f'from {legacy.stem} import CONFIG, PlatformConfig, run; '
                    'assert isinstance(CONFIG, PlatformConfig) and CONFIG.key == sys.argv[2]; '
                    'assert callable(run)', legacy.parent, key)
