import unittest

from pagination import page_rows


class PaginationTests(unittest.TestCase):
    def test_first_page_starts_at_first_row(self):
        self.assertEqual(page_rows(["a", "b", "c"], 1, 2), ["a", "b"])

    def test_empty_input_returns_empty_page(self):
        self.assertEqual(page_rows([], 1, 2), [])
