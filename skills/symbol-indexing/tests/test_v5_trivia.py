import hashlib
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
from v5_trivia import prepare_trivia


class TriviaTests(unittest.TestCase):
    def plan(self, before, after, start=1, end=3):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            data = after.encode()
            (root / 'a.dart').write_bytes(data)
            source = {'path':'a.dart', 'source_hash':hashlib.sha256(data).hexdigest(),
                      'architecture':{'path':'a.dart'},
                      'symbols':[{'start_line': start, 'end_line': end}]}
            draft = {'indexed_hash':hashlib.sha256(before.encode()).hexdigest(),
                     'source_to_review':source}
            with patch('v5_trivia.git_baseline', return_value=before.encode()):
                return prepare_trivia(root, 'flutter', 'a.dart', draft)

    def test_layout_and_added_comment(self):
        result = self.plan('void f() {\n  print(1);\n}', '\nvoid f() {\n  // Show the count\n    print(1);\n}')
        self.assertEqual([{'start_line':2, 'end_line':5}], result['symbols'])

    def test_changed_code_directive_and_multiline_literal_require_review(self):
        for before, after in [('f() {\n return 1;\n}', 'f() {\n return 2;\n}'),
                              ('f() {\n return 1;\n}', '// ignore: lint\nf() {\n return 1;\n}'),
                              ('const s = """\nx\n""";','const s = """\n  x\n""";')]:
            with self.subTest(after=after):
                self.assertIsNone(self.plan(before, after))
