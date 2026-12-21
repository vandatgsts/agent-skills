import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
from index_v4 import PlatformConfig, init_index, upsert, validate
from v5_config import plan_config_updates

OLD = 'ca-app-pub-1234567891234567/1234567890'
NEW = 'ca-app-pub-1234567891234567/9876543210'


class ConfigPlanTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.cfg = PlatformConfig(
            key='flutter', platform='flutter', language='dart',
            summary_markdown='.ai/indexes/CODE_INDEX_FLUTTER.md',
            index_manifest='.ai/indexes/codeindex_flutter.json',
            symbol_manifest='.ai/indexes/symbols/flutter_symbols.json',
            architecture_dir='.ai/indexes/flutter', symbol_dir='.ai/indexes/symbols/flutter',
            source_globs=('lib/*.dart',), excludes=(), concern_patterns=(),
        )
        init_index(self.root, self.cfg, 'fixture')
        self.source = 'lib/keys.dart'
        self.file = self.root / self.source
        self.file.parent.mkdir()
        self.file.write_text("class Keys {\n  static const units = <Placement, String>{\n"
                             f"    Placement.splash: '{OLD}',\n  }};\n}}\n", encoding='utf-8')
        self.other = 'lib/service.dart'
        (self.root/self.other).write_text('class Service {}\n', encoding='utf-8')
        self.copy = 'Android splash uses High 1234567890.'
        self.env = {'schema':'code-index-update-v4', 'sources':[
            {'path':self.source, 'architecture':{'purpose':self.copy},'symbols':[
                {'name':'units','qualified_name':'Keys.units','type':'field',
                 'signature':'static const units', 'start_line':2,'end_line':4}]},
            {'path':self.other, 'architecture':{'waterfall_policy':self.copy}, 'symbols':[]}],
            'features':[{'id':'config','description':self.copy}],
            'flows':[{'id':'startup','steps':[self.copy]}],
            'summary_markdown':f'# Ads\n\n| `splash` (Android High 1234567890) |\n'}
        self.publish(self.env)
        self.commit()

    def commit(self):
        for args in (['init','-q'],['-c','core.autocrlf=false','add','lib'],
                     ['-c','user.name=Fixture','-c','user.email=test@invalid','commit','-qm','baseline']):
            subprocess.run(['git','-C',str(self.root),*args],check=True,capture_output=True)

    def publish(self, payload):
        f=self.root/'tmp.json'
        f.write_text(json.dumps(payload), encoding='utf-8')
        upsert(self.root, self.cfg, f)

    def edit(self):
        self.file.write_bytes(self.file.read_bytes().replace(OLD.encode(),NEW.encode(),1))

    def plan(self):
        return plan_config_updates(self.root,'flutter',[self.source])

    def test_first_sync_normalizes_copies_second_update_only_replaces_owner(self):
        self.edit()
        plan,reviews=self.plan()
        self.assertEqual(reviews, [])
        self.assertEqual({r['path'] for r in plan['sources']},{self.source,self.other})
        self.assertIn('Keys.units[Placement.splash]',plan['features'][0]['description'])
        self.assertNotIn('1234567890',json.dumps(plan))
        self.publish(plan)
        validate(self.root,self.cfg)
        self.commit()
        self.file.write_bytes(self.file.read_bytes().replace(NEW.encode(),OLD.encode()))
        second,reviews=self.plan()
        self.assertEqual(reviews, [])
        self.assertEqual([r['path'] for r in second['sources']],[self.source])
        self.assertEqual(set(second),{'sources','schema'})

    def test_stale_extra_owner_never_receives_new_hash(self):
        self.edit()
        (self.root/self.other).write_text('class Service { int x=0; }\n',encoding='utf-8')
        plan,reviews=self.plan()
        self.assertEqual(plan['sources'],[])
        self.assertIn('stale source',reviews[0]['reason'])

    def test_shared_old_value_requires_review(self):
        self.file.write_bytes(self.file.read_bytes().replace(b"  };", f"    Placement.back: '{OLD}',\n  }};".encode()))
        self.publish(self.env)
        self.commit()
        self.edit()
        plan,reviews=self.plan()
        self.assertEqual(plan['sources'],[])
        self.assertIn('Shared configuration',reviews[0]['reason'])

    def test_collision_with_other_source_requires_review(self):
        (self.root/self.other).write_text(f"const alternate = '{OLD}';\n", encoding='utf-8')
        self.edit()
        plan,reviews=self.plan()
        self.assertEqual(plan['sources'],[])
        self.assertIn(self.other,reviews[0]['reason'])

    def test_unlabelled_and_historical_prose_require_review(self):
        self.edit()
        for copy in ('Count 1234567890.', 'Previously splash uses High 1234567890.',
                     'splash uses High 1234567890 (deprecated).'):
            with self.subTest(copy=copy):
                self.publish({'schema':'code-index-update-v4','features':[{'id':'config','description':copy}]})
                plan,reviews=self.plan()
                self.assertEqual(plan['sources'],[])
                self.assertIn('review',reviews[0]['reason'].lower())
        self.publish({'schema':'code-index-update-v4','features':[{'id':'config','description':self.copy}],
                      'summary_markdown':'# History\n'+self.copy})
        self.assertIn('historical',self.plan()[1][0]['reason'])

    def test_missing_baseline_or_semantic_route_edit_requires_review(self):
        self.edit()
        self.file.write_text("class Keys { String call() => 'map'; }\n",encoding='utf-8')
        self.assertTrue(self.plan()[1])
        (self.root/'lib/new.dart').write_text('class New {}',encoding='utf-8')
        plan,reviews=plan_config_updates(self.root,'flutter',['lib/new.dart',self.source])
        self.assertEqual(plan['sources'],[])
        self.assertEqual(len(reviews),2)

    def test_ad_id_in_method_argument_is_not_a_config_map(self):
        src = ("class Keys {\n  void request() {\n    load(\n"
               f"      method: '{OLD}',\n    );\n  }}\n}}\n")
        self.file.write_text(src, encoding='utf-8')
        self.env['sources'][0]['symbols'] = [
            {'name':'request', 'qualified_name':'Keys.request','signature':'void request()',
             'type':'method','start_line':2,'end_line':6}]
        self.publish(self.env)
        self.commit()
        self.edit()
        self.assertTrue(self.plan()[1])

    def test_empty_value_requires_review(self):
        self.file.write_bytes(self.file.read_bytes().replace(OLD.encode(), b''))
        self.assertTrue(self.plan()[1])

if __name__ == '__main__':
    unittest.main()
