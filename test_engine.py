import unittest
from engine import inspect_sources, analyze


class ReviewTests(unittest.TestCase):
    def test_nested_function(self):
        src='def a():\n def b():\n  if ok: return 1\n return b()'
        _,scores=inspect_sources([('x',src)])
        self.assertEqual([x[1] for x in scores],[2,1])

    def test_never_executes(self):
        report=analyze([], 'raise AssertionError("should not run")', 'Static review')
        self.assertEqual(report['rows'],[])

    def test_async(self):
        src='async def fetch(records={}):\n return records'
        self.assertEqual(inspect_sources([('x',src)])[0][0][2],'CS03')

    def test_duplicate(self):
        src='def a():\n x=1\n return x\ndef b():\n x=1\n return x'
        self.assertEqual(inspect_sources([('x',src)])[0][0][2],'CS06')

    def test_syntax(self):
        with self.assertRaisesRegex(ValueError,'line 1'):
            inspect_sources([('example','def (')])

    def test_duplicate_across_uploads(self):
        files = [('first.py',b'def one():\n x=0\n return x'),
                 ('second.py',b'def two():\n x=0\n return x')]
        rows = analyze(files,'','Static review')['rows']
        self.assertEqual(rows[0][:3],['second.py',1,'CS06'])
        self.assertIn('first.py:1',rows[0][3])
