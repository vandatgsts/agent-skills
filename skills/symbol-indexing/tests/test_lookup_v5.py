import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
from index_v4 import PlatformConfig, UPDATE_SCHEMA, init_index, upsert
from lookup_v5 import IndexReadError, lookup, render


class LookupTests(unittest.TestCase):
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
        self.source = 'lib/sample.dart'
        (self.root/'lib').mkdir()
        init_index(self.root,self.config,'fixture')
        sources=[]
        for path in (self.source,'lib/other.dart'):
            (self.root/path).write_text('void example() {\n  print(1);\n}\n', encoding='utf-8')
            sources.append({'path':path,'architecture': {'purpose':'fixture'},
                            'symbols':[{'name':'example','qualified_name':'example',
                                        'type':'function','signature':'void example()',
                                        'start_line':1,'end_line':3}]})
        payload=self.root/'update.json'
        payload.write_text(json.dumps({'schema':UPDATE_SCHEMA,'sources':sources}),encoding='utf-8')
        upsert(self.root,self.config,payload)

    def lookup(self,kind,value,**kw):
        with patch.object(Path,'rglob',side_effect=AssertionError('global scan')):
            return lookup(self.root,'flutter',kind,value,**kw)

    def test_current_symbol_evidence_record_and_pagination(self):
        page=self.lookup('qualified','example',excerpt=2,record=True,limit=1)
        self.assertEqual(page['total_targets'],2)
        item=page['targets'][0]
        self.assertEqual(item['status'],'current')
        self.assertEqual(item['record']['name'],'example')
        self.assertEqual(item['evidence'],'name_seen_near_start')
        self.assertEqual(item['excerpt'],['void example() {','  print(1);'])
        by_id=self.lookup('symbol',item['symbol_id'])
        self.assertEqual(by_id['targets'][0]['file'],item['file'])
        self.assertNotEqual(self.lookup('qualified','example',offset=1)['targets'][0]['file'],item['file'])

    def test_source_returns_owned_architecture(self):
        item=self.lookup('source',self.source,record=True)['targets'][0]
        self.assertEqual(item['record']['purpose'],'fixture')
        self.assertEqual(item['symbol_count'],1)
        self.assertEqual(item['current_hash'],item['indexed_hash'])

    def test_stale_missing_and_mixed_hide_record_and_excerpt(self):
        path=self.root/self.source
        path.write_text('void changed() {}\n', encoding='utf-8')
        result=self.lookup('qualified','example',record=True,excerpt=1)
        self.assertEqual(result['status'],'mixed')
        stale=next(item for item in result['targets'] if item['file']==self.source)
        self.assertEqual(stale['status'],'stale')
        self.assertNotIn('excerpt',stale)
        self.assertNotIn('record',stale)
        path.unlink()
        self.assertEqual(self.lookup('symbol',stale['symbol_id'])['status'],'missing')

    def test_unknown_and_in_progress(self):
        self.assertEqual(self.lookup('qualified','absent')['status'],'unknown')
        self.assertEqual(self.lookup('source','lib/new.dart')['status'],'unknown')
        (self.root/'.ai/indexes/.index-v4-transaction-flutter.json').write_text('{}')
        with self.assertRaises(IndexReadError):
            self.lookup('source',self.source)

    def test_compact_is_lossless_and_default_is_unchanged(self):
        result = self.lookup('qualified', 'example', record=True, excerpt=2)
        original, status = render(result)
        self.assertEqual(original, json.dumps(result, ensure_ascii=True, indent=2))
        compact, other = render(result, compact=True)
        self.assertEqual(json.loads(compact), result)
        self.assertLess(len(compact), len(original))
        self.assertEqual(other, status)

    def test_brief_keeps_status_range_and_excerpt_without_hash_strings(self):
        (self.root/self.source).write_text('void changed() {}', encoding='utf-8')
        result = self.lookup('qualified', 'example', excerpt=2)
        text, status = render(result, brief=True)
        self.assertEqual(status, 'mixed')
        for item in json.loads(text)['targets']:
            self.assertNotIn('current_hash', item)
            self.assertNotIn('indexed_hash', item)
            if item['status'] == 'stale':
                self.assertNotIn('excerpt', item)
            else:
                self.assertEqual(item['start_line'], 1)
                self.assertEqual(item['excerpt'][0], 'void example() {')
        self.assertIn('indexed_hash', result['targets'][0])

    def test_byte_limit_resumes_at_complete_target_and_keeps_page_status(self):
        result = self.lookup('qualified', 'example', record=True)
        (self.root/result['targets'][1]['file']).unlink()
        result = self.lookup('qualified', 'example', record=True)
        result['targets'][0]['record']['description'] = '\u1ea2nh'
        size = len(render(result, compact=True)[0].encode()) - 1
        text, status = render(result, max_bytes=size)
        first = json.loads(text)
        self.assertLessEqual(len(text.encode()), size)
        self.assertEqual(first['next_offset'], 1)
        self.assertEqual(status, 'current')
        rest = self.lookup('qualified', 'example', offset=first['next_offset'], record=True)
        page, status = render(rest, max_bytes=size)
        second = json.loads(page)
        self.assertNotIn('next_offset', second)
        self.assertEqual(status, 'missing')
        self.assertEqual(first['targets'] + second['targets'], result['targets'])
        with self.assertRaisesRegex(ValueError, 'exceeds'):
            render(result, max_bytes=20)
        with self.assertRaisesRegex(ValueError, 'positive'):
            render(result, max_bytes=0)
