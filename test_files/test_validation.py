from unittest import TestCase

from test_files.verify_csv_demo import verify


class OfflineValidationTests(TestCase):
    def test_known_baseline_fails_and_the_reference_fix_passes_without_changing_tests(self):
        report = verify()
        self.assertTrue(report["verified"], report)
        self.assertEqual(report["baseline"]["exit_code"], 1)
        self.assertEqual(report["reference_fix"]["exit_code"], 0)
        self.assertIn("no Codex output", report["mode"])
