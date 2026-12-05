import unittest
from csv_export import render_csv

class ExportTests(unittest.TestCase):
    def test_required_semicolon_delimiter(self):
        self.assertEqual(render_csv([['name','total'],['Ada',12]]), 'name;total\nAda;12\n')

    def test_quotes_a_multiline_cell(self):
        self.assertIn('"first\nsecond"', render_csv([['first\nsecond','x']]))
