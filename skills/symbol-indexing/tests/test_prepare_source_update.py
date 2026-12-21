import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
from index_v4 import PlatformConfig, UPDATE_SCHEMA, init_index, upsert, validate
from prepare_source_update import prepare


class PrepareSourceTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.config = PlatformConfig(
            key='flutter', platform='flutter', language='dart',
            summary_markdown='.ai/indexes/CODE_INDEX_FLUTTER.md',
            index_manifest='.ai/indexes/codeindex_flutter.json',
            symbol_manifest='.ai/indexes/symbols/flutter_symbols.json',
            architecture_dir='.ai/indexes/flutter', symbol_dir='.ai/indexes/symbols/flutter',
            source_globs=('lib/*.dart',), excludes=(), concern_patterns=(),
        )
        self.source = 'lib/keys.dart'
        self.file = self.root / self.source
        self.file.parent.mkdir()
        self.file.write_bytes(b"const keys = {\r\n  Placement.splash: 'publisher/12345',\r\n};\r\n")
        for cmd in (['init', '-q'], ['config', 'core.autocrlf', 'true'],
                    ['add', self.source], ['-c','user.name=Fixture','-c','user.email=fixture@example.com',
                                           'commit','-qm','initial']):
            subprocess.run(['git','-C',str(self.root),*cmd], capture_output=True, check=True)
        init_index(self.root, self.config, 'fixture')
        self.update = self.root / 'upsert.json'
        self.item = {'path':self.source,'architecture':{'purpose':'Ad configuration'},
                     'symbols':[{'name':'keys','qualified_name':'keys','signature':'const keys',
                                 'type':'field','start_line':1,'end_line':3}]}
        self.index(self.item)

    def index(self,item):
        self.update.write_text(json.dumps({'schema':UPDATE_SCHEMA,'sources':[item]}), encoding='utf-8')
        upsert(self.root,self.config,self.update)

    def change(self,old,new):
        self.file.write_bytes(self.file.read_bytes().replace(old,new))

    def test_hashed_literal_update_roundtrips_with_crlf(self):
        self.change(b'12345',b'67890')
        self.assertEqual(prepare(self.root,'flutter',self.source)['schema'],'code-source-review-v4')
        data = prepare(self.root,'flutter',self.source,config_literal=True)
        self.assertEqual(data['schema'], UPDATE_SCHEMA)
        self.assertEqual(len(data['sources'][0]['symbols']),1)
        self.index(data['sources'][0])
        validate(self.root,self.config)

    def test_unverified_baseline_does_not_become_ready(self):
        self.change(b'12345',b'77331')
        self.index(self.item)
        self.change(b'77331',b'45678')
        data = prepare(self.root,'flutter',self.source)
        self.assertEqual(data['schema'],'code-source-review-v4')
        self.assertIn('could not be verified',data['reason'])

    def test_semantic_change_and_new_file_require_review(self):
        self.change(b'Placement.splash',b'Placement.other')
        data = prepare(self.root,'flutter',self.source)
        self.assertEqual(data['schema'],'code-source-review-v4')
        self.assertEqual(data['source_to_review']['symbols'][0]['qualified_name'],'keys')
        (self.root/'lib/new.dart').write_text('class NewType {}',encoding='utf-8')
        data=prepare(self.root,'flutter','lib/new.dart')
        self.assertIsNone(data['indexed_hash'])

    def test_owned_metadata_mentioning_old_id_suffix_requires_review(self):
        self.item['architecture']['purpose']='Ad unit ending in 12345'
        self.index(self.item)
        self.change(b'12345',b'67890')
        data=prepare(self.root,'flutter',self.source,config_literal=True)
        self.assertIn('old value',data['reason'])

    def test_cli_emits_non_upsertable_draft_and_protects_existing_output(self):
        script=Path(__file__).resolve().parents[1]/'scripts/prepare_source_update.py'
        output=self.root/'draft.json'
        self.change(b'const keys',b'const renamed')
        cmd=[sys.executable,'-B',str(script),str(self.root),'flutter',self.source,'--output',str(output)]
        self.assertEqual(subprocess.run(cmd,capture_output=True).returncode,2)
        draft=output.read_bytes()
        self.assertEqual(subprocess.run(cmd,capture_output=True).returncode,1)
        self.assertEqual(output.read_bytes(),draft)


if __name__ == '__main__':
    unittest.main()
