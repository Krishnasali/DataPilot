import io
import unittest
from unittest.mock import patch
from engine import analyze, load, plan


class QueryTests(unittest.TestCase):
    def test_aggregate(self):
        report = analyze([], 'total revenue by city', 'Ask data')
        self.assertEqual(report['rows'][0], ['Pune', 62900])

    def test_excel(self):
        book = io.BytesIO()
        load([]).to_excel(book, index=False)
        self.assertEqual(len(load([('sample.xlsx', book.getvalue())])), 12)

    def test_plan_validation(self):
        with patch('engine.complete', return_value='{"op":"OTHER","column":"week"}'):
            with self.assertRaises(ValueError):
                plan(load([]), 'total week', True)

    def test_projection(self):
        self.assertEqual(len(analyze([], 'revenue', 'Forecast')['rows']), 5)
