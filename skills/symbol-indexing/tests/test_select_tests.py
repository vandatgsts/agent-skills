"""Selector fixtures. No Flutter or Gradle process is needed."""
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
from select_tests import select


class SelectTests(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name).resolve()

    def put(self, path, text):
        target = self.root / path
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(text, encoding='utf-8')
        return path

    def test_dart_cycle_depth_and_explicit_candidate(self):
        self.put('pubspec.yaml', 'name: sample')
        leaf = self.put('lib/leaf.dart', "import 'barrel.dart';")
        self.put('lib/barrel.dart', "export 'leaf.dart';")
        unit = self.put('test/leaf_test.dart', "import 'package:sample/leaf.dart';\nvoid main() {}")
        integration = self.put('integration_test/app_test.dart', "import '../lib/barrel.dart';\nvoid main() {}")
        self.put('test/noise_test.dart', "import 'package:other/leaf.dart';\nvoid main() {}")
        self.put('test/no_main_test.dart', "import '../lib/leaf.dart';")
        result = select(self.root, [leaf])
        self.assertEqual([t['path'] for t in result['tests']], [unit, integration])
        self.assertEqual(result['tests'][1]['chain'], [integration, 'lib/barrel.dart', leaf])
        self.assertEqual(result['tests'][1]['kind'], 'integration')
        self.assertEqual(len(select(self.root, [leaf], depth=1)['tests']), 1)
        self.assertEqual(select(self.root, [unit])['tests'][0]['reason'], 'changed_test')

    def test_android_package_matching_and_source_sets(self):
        file = self.put('app/src/main/kotlin/a/Tasks.kt', 'package a\nclass Worker')
        jvm = self.put('app/src/testDebug/kotlin/a/WorkerTest.kt',
                       'package a\nclass Example { @Test fun works() { Worker() } }')
        device = self.put('app/src/androidTest/java/ui/ViewTest.java',
                          'package ui;\nimport a.Worker;\nclass ViewTest { @org.junit.Test void check() {} }')
        self.put('app/src/test/java/b/WorkerTest.java', 'package b;\n// import a.Worker;\n@Test void f(){Worker w;}')
        self.put('app/src/test/java/a/Helper.java', 'package a;\nclass Helper { Worker worker; }')
        result = select(self.root, [file])
        self.assertEqual([(t['path'], t['kind'], t['reason']) for t in result['tests']],
                         [(jvm, 'jvm', 'same_package_symbol'), (device, 'device', 'import')])
        self.assertEqual(select(self.root, [file], limit=1)['omitted_tests'], 1)

    def test_git_rename_deleted_import_untracked_and_explicit_override(self):
        def git(*args):
            subprocess.run(['git', '-C', str(self.root), *args], capture_output=True, check=True)
        git('init')
        old = self.put('lib/old.dart', 'class A {}')
        new = 'lib/new.dart'
        unit = self.put('test/use_test.dart', "import '../lib/old.dart';\nvoid main() {}")
        git('add', '.')
        git('-c', 'user.name=Test', '-c', 'user.email=test@example.invalid', 'commit', '-m', 'fixture')
        self.assertEqual(select(self.root)['changed_count'], 0)
        git('mv', old, new)
        self.put('lib/extra.dart', '')
        result = select(self.root)
        self.assertEqual(result['changed_count'], 3)
        self.assertEqual(result['tests'][0]['chain'], [unit, old])
        self.assertEqual(result['unmatched'], ['lib/extra.dart', new])
        self.assertEqual(select(self.root, [new])['tests'], [])
        self.assertEqual(select(self.root, limit=1)['omitted_unmatched'], 1)

    def test_shared_test_keeps_bounded_source_associations(self):
        paths = [self.put(f'lib/p{i}.dart', '') for i in range(7)]
        self.put('test/all_test.dart', ''.join(f"import '../{p}';\n" for p in paths) + 'void main() {}')
        result = select(self.root, paths)
        self.assertEqual(result['unmatched'], [])
        self.assertEqual(result['tests'][0]['matched_sources'], paths[:5])
        self.assertEqual(result['tests'][0]['omitted_sources'], 2)

    def test_non_source_changes_skip_discovery(self):
        with patch('select_tests.files', side_effect=AssertionError):
            self.assertEqual(select(self.root, ['README.md'])['unmatched'], ['README.md'])

    def test_refuses_escape_and_invalid_limits(self):
        for kwargs in [dict(paths=['../x.dart']), dict(depth=0), dict(limit=101), dict(base_ref='--help')]:
            with self.assertRaises(ValueError):
                select(self.root, **kwargs)
