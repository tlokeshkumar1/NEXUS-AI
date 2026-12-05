from unittest import TestCase

from pagination_validation import verify


class PaginationValidationTests(TestCase):
    def test_same_tests_fail_at_baseline_and_pass_with_reference(self):
        result = verify()
        self.assertTrue(result["verified"])
        self.assertEqual(result["baseline"]["tests"], 2)
        self.assertEqual(len(result["baseline"]["failures"]), 1)
        self.assertEqual(result["reference_fix"]["failures"], [])
        self.assertEqual(result["baseline"]["tests_sha256"], result["reference_fix"]["tests_sha256"])
