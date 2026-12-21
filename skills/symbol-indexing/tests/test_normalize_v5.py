"""Exercise normalization of a populated, unchanged V4 index through its wrapper."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

SKILLS = Path(__file__).resolve().parents[2]
FLUTTER_SCRIPTS = SKILLS / 'android-flutter-code-index' / 'scripts'
sys.path.insert(0, str(FLUTTER_SCRIPTS))
from index_flutter_v4 import CONFIG
from index_v4 import UPDATE_SCHEMA, init_index, named_path, upsert, validate
from v5_normalize import plan_normalization

SPLASH = 'ca-app-pub-1234567891234567/1234567890'
HOME = 'ca-app-pub-1234567891234567/9876543210'


class ExistingIndexNormalizationTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.keys = self.root / 'lib' / 'keys.dart'
        self.keys.parent.mkdir()
        self.keys.write_text(
            "class Keys {\n"
            "  static const units = <Placement, String>{\n"
            f"    Placement.splash: '{SPLASH}',\n"
            f"    Placement.home: '{HOME}',\n"
            "  };\n}\n", encoding='utf-8')
        self.copy = 'splash uses High 1234567890. home uses High 9876543210.'
        init_index(self.root, CONFIG, 'fixture')
        self.publish({
            'sources': [{
                'path': 'lib/keys.dart', 'architecture': {'purpose': 'Advertising configuration'},
                'symbols': [{'name': 'units', 'qualified_name': 'Keys.units',
                             'type': 'field', 'start_line': 2, 'end_line': 5,
                             'signature': 'static const units'}]}],
            'features': [{'id': 'ads', 'description': self.copy}]})

    def publish(self, updates):
        path = self.root / 'update.json'
        path.write_text(json.dumps({'schema': UPDATE_SCHEMA, **updates}), encoding='utf-8')
        upsert(self.root, CONFIG, path)

    def files(self):
        return {p.relative_to(self.root): p.read_bytes()
                for p in (self.root / '.ai' / 'indexes').rglob('*')
                if p.is_file() and not p.name.startswith('.index-v4-lock-')}

    def normalize(self, *args):
        subprocess.run([sys.executable, '-B', str(FLUTTER_SCRIPTS / 'index_flutter_v4.py'),
                        str(self.root), 'normalize', *args], check=True, capture_output=True)

    def test_preview_and_repeat_apply_preserve_index_and_source(self):
        before = self.files()
        source = self.keys.read_bytes()
        self.normalize()
        self.assertEqual(before, self.files())
        self.normalize('--apply')
        feature = json.loads(named_path(self.root, CONFIG, 'feature', 'ads').read_bytes())
        description = feature['features'][0]['description']
        for placement, value in (('splash', SPLASH), ('home', HOME)):
            self.assertIn(f'Keys.units[Placement.{placement}]', description)
            self.assertNotIn(value.split('/')[1], description)
        after = self.files()
        self.normalize('--apply')
        self.assertEqual(after, self.files())
        self.assertEqual(source, self.keys.read_bytes())
        validate(self.root, CONFIG)

    def test_shared_literal_in_another_source_is_preserved(self):
        other = self.keys.with_name('other.dart')
        other.write_text(f"const another = '{SPLASH}';\n", encoding='utf-8')
        self.publish({'sources': [{
            'path': 'lib/other.dart', 'architecture': {'purpose': 'Other configuration'},
            'symbols': [{'name': 'another', 'qualified_name': 'another',
                         'type': 'constant', 'start_line': 1, 'end_line': 1,
                         'signature': 'const another'}]}]})
        plan, report = plan_normalization(self.root, CONFIG)
        self.assertTrue(report['reviews'])
        self.assertNotIn('Keys.units[Placement.splash]', json.dumps(plan))
        for feature in plan.get('features', []):
            self.assertIn('1234567890', feature['description'])

    def test_stale_owner_never_becomes_a_reference(self):
        self.keys.write_bytes(b'// shifted declarations\n' + self.keys.read_bytes())
        plan, report = plan_normalization(self.root, CONFIG)
        self.assertTrue(report['reviews'])
        self.assertNotIn('Keys.units[Placement.', json.dumps(plan))
        self.assertEqual([], plan['sources'])

    def test_historical_summary_keeps_original_value(self):
        historical = '# History\n\nsplash uses High 1234567890.\n'
        self.publish({'summary_markdown': historical})
        plan, report = plan_normalization(self.root, CONFIG)
        self.assertTrue(report['reviews'])
        self.assertEqual(historical, plan.get('summary_markdown', historical))


if __name__ == '__main__':
    unittest.main()
