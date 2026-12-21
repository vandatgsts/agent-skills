import contextlib
import io
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest import mock

SCRIPTS = Path(__file__).resolve().parents[1] / 'scripts'
sys.path.insert(0, str(SCRIPTS))
import index_v4 as v4
import sync_v5
from v5_impact import hunk_candidates


class SyncTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name).resolve()
        self.config = v4.PlatformConfig(
            key='flutter', platform='flutter', language='dart',
            summary_markdown='.ai/indexes/CODE_INDEX_FLUTTER.md',
            index_manifest='.ai/indexes/codeindex_flutter.json',
            symbol_manifest='.ai/indexes/symbols/flutter_symbols.json',
            architecture_dir='.ai/indexes/flutter', symbol_dir='.ai/indexes/symbols/flutter',
            source_globs=('lib/*.dart',), excludes=('**/*.gen.dart',), concern_patterns=(),
        )
        self.git('init', '-q')
        self.git('config', 'core.autocrlf', 'false')
        (self.root / 'lib').mkdir()
        self.sources = ['lib/first.dart', 'lib/second.dart']
        for path, suffix in zip(self.sources, ['1234567890', '2345678901']):
            (self.root / path).write_text(
                "const ids = {\n  Placement.splash: 'ca-app-pub-9999999999999999/" + suffix + "',\n};\n",
                encoding='utf-8',
            )
        self.git('add', 'lib')
        self.git('-c', 'user.name=Fixture', '-c', 'user.email=fixture@localhost', 'commit', '-qm', 'baseline')
        self.wrapper = self.root / '.ai/tools/index_project.py'
        self.wrapper.parent.mkdir(parents=True)
        # The fixture wrapper has project-specific scope and observes real atomic writes.
        self.wrapper.write_text(
            "from pathlib import Path\nimport sys\n"
            + "sys.path.insert(0, " + repr(str(SCRIPTS)) + ")\n"
            + "from index_v4 import PlatformConfig, run\n"
            + "root = Path(__file__).resolve().parents[2]\n"
            + "sys.argv[1] = str(root)\n"
            + "with (root / 'wrapper-calls').open('a') as log: print('upsert', file=log)\n"
            + "run(" + repr(self.config) + ")\n",
            encoding='utf-8',
        )
        with contextlib.redirect_stdout(io.StringIO()):
            v4.init_index(self.root, self.config, 'fixture')
            self.baseline_sources = [
                {'path': path, 'architecture': {'purpose': 'Configuration'},
                 'symbols': [{'name': 'ids', 'qualified_name': 'ids', 'signature': 'const ids',
                              'type': 'field', 'start_line': 1, 'end_line': 3}]}
                for path in self.sources
            ]
            self.upsert({'schema': v4.UPDATE_SCHEMA, 'sources': self.baseline_sources})

    def git(self, *args):
        return subprocess.check_output(['git', '-C', str(self.root), *args])

    def upsert(self, envelope):
        file = self.root / 'update.json'
        file.write_text(json.dumps(envelope), encoding='utf-8')
        v4.upsert(self.root, self.config, file)

    def change(self, path, old, new):
        target = self.root / path
        data = target.read_bytes()
        self.assertIn(old, data)
        target.write_bytes(data.replace(old, new))

    def run_sync(self, *args, **kwargs):
        return sync_v5.sync(self.root, 'flutter', *args, **kwargs)

    def test_semantic_review_reuses_verified_blob_only_within_one_sync(self):
        source = self.sources[0]
        self.change(source, b'const ids', b'const otherIds')
        with mock.patch('subprocess.run', wraps=subprocess.run) as run:
            for expected in (1, 2):
                report = self.run_sync([source])
                self.assertEqual(report['status'], 'review')
                self.assertEqual(report['reviews'][0]['impact']['status'], 'hints')
                reads = [call for call in run.call_args_list if 'cat-file' in call.args[0]]
                self.assertEqual(len(reads), expected)

    def test_all_ready_batch_one_transaction_and_repeat_noop(self):
        first, second = self.sources
        self.change(first, b'1234567890\'', b'3456789012\'')
        self.git('add', first)
        self.change(second, b'2345678901\'', b'4567890123\'')
        preview = self.run_sync(config_literal=True)
        self.assertEqual(preview['status'], 'ready', preview)
        self.assertEqual(preview['changed'], self.sources)
        self.assertFalse((self.root / 'wrapper-calls').exists())
        written = self.run_sync(config_literal=True, apply=True)
        self.assertEqual(written['generation_after'], preview['generation'] + 1)
        self.assertEqual((self.root / 'wrapper-calls').read_text().splitlines(), ['upsert'])
        self.assertEqual(self.run_sync(apply=True)['unchanged'], self.sources)
        self.assertEqual((self.root / 'wrapper-calls').read_text().splitlines(), ['upsert'])

    def test_add_delete_and_code_change_do_not_partially_apply(self):
        first, second = self.sources
        self.change(first, b'1234567890\'', b'3456789012\'')
        (self.root / second).unlink()
        new = self.root / 'lib/new.dart'
        new.write_text('class NewType {}', encoding='utf-8')
        (self.root / 'lib/example.gen.dart').write_text('class Generated {}', encoding='utf-8')
        result = self.run_sync(apply=True)
        self.assertEqual(result['status'], 'review')
        self.assertIn(second, [r['path'] for r in result['reviews']])
        self.assertIn('lib/new.dart', [r['path'] for r in result['reviews']])
        self.assertTrue(all(r['impact']['status'] == 'unknown' for r in result['reviews']))
        self.assertNotIn('lib/example.gen.dart', result['changed'])
        self.assertFalse((self.root / 'wrapper-calls').exists())
        self.assertEqual(sync_v5.manifests(self.root, 'flutter')[0]['generation'], result['generation'])
        self.change(first, b'const ids', b'const otherIds')
        semantic = self.run_sync([first], apply=True)
        self.assertEqual(semantic['status'], 'review')
        self.assertEqual(semantic['reviews'][0]['path'], first)
        hunk = semantic['reviews'][0]['impact']['hunks'][0]
        self.assertEqual(hunk['old_lines'], [1, 2])
        self.assertEqual(hunk['new_lines'], [1, 2])
        self.assertEqual(hunk['symbol_candidates'][0]['qualified_name'], 'ids')

    def test_review_hints_only_for_overlapping_local_declarations(self):
        method = {'type': 'method', 'qualified_name': 'Owner.run', 'start_line': 2, 'end_line': 4,
                  'called_by': ['Screen.run'], 'callers': [{'qualified_name': 'Screen.run'}, 'Other.run']}
        symbols = [dict(method, type='class', qualified_name='Owner', start_line=1, end_line=12),
                   method, dict(method, qualified_name='Owner.stop', start_line=6, end_line=8)]
        self.assertEqual(hunk_candidates(symbols, 2, 3),
                         ([{'qualified_name': 'Owner.run', 'caller_hints': ['Screen.run', 'Other.run']}], False))
        self.assertEqual(hunk_candidates(symbols, 4, 4), ([], False))

    def test_no_git_blob_for_indexed_source_returns_unknown(self):
        first = self.sources[0]
        self.change(first, b'ids', b'otherIds')
        with contextlib.redirect_stdout(io.StringIO()):
            self.upsert({'schema': v4.UPDATE_SCHEMA, 'sources': [self.baseline_sources[0]]})
        self.change(first, b'otherIds', b'newIds')
        report = self.run_sync([first])
        self.assertEqual(report['reviews'][0]['impact']['status'], 'unknown')

    def test_committed_change_supports_base_ref(self):
        first = self.sources[0]
        self.change(first, b'1234567890\'', b'3456789012\'')
        self.git('add', first)
        self.git('-c', 'user.name=Fixture', '-c', 'user.email=fixture@localhost', 'commit', '-qm', 'updated')
        self.assertEqual(self.run_sync()['status'], 'unchanged')
        self.assertEqual(self.run_sync(base_ref='HEAD~1', config_literal=True)['status'], 'ready')

    def test_refuse_generation_race_at_wrapper_write(self):
        first = self.sources[0]
        self.change(first, b'1234567890\'', b'3456789012\'')
        original = sync_v5.project_upsert

        def racing(root, platform, envelope, wrapper):
            # A V4 writer changes a named record after V5 finishes its read.
            with contextlib.redirect_stdout(io.StringIO()):
                self.upsert({'schema': v4.UPDATE_SCHEMA, 'summary_markdown': '# Concurrent change\n'})
            return original(root, platform, envelope, wrapper)

        with mock.patch.object(sync_v5, 'project_upsert', racing):
            with self.assertRaisesRegex(ValueError, '(?i)generation'):
                self.run_sync([first], config_literal=True, apply=True)
        self.assertEqual((self.root / self.config.summary_markdown).read_text(), '# Concurrent change\n')
        symbols = sync_v5.manifests(self.root, 'flutter')[1]
        self.assertNotEqual(sync_v5.indexed_route(self.root, symbols, first)['source_hash'],
                            v4.source_hash(self.root / first))

    def test_explicit_out_of_scope_and_clean_git_tree(self):
        self.assertEqual(self.run_sync()['status'], 'unchanged')
        with self.assertRaisesRegex(ValueError, 'outside'):
            self.run_sync(['lib/example.gen.dart'])
        self.assertFalse((self.root / 'wrapper-calls').exists())


if __name__ == '__main__':
    unittest.main()
