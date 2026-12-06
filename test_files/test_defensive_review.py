from unittest import TestCase

from defensive_review import MAX_SOURCE_BYTES, review_python_change


class PythonReviewTests(TestCase):
    def test_compares_policy_indicators_without_executing_source(self):
        before = b"raise RuntimeError('must not run')\n"
        allowed = review_python_change(before, before + b"value = 7\n")
        self.assertEqual("passed", allowed["status"])
        new_import = review_python_change(before, b"import socket\n" + before)
        self.assertEqual({"policy": "python-syntax-delta.v1", "status": "blocked",
                          "findings": ["restricted_import"]}, new_import)
        self.assertEqual("passed", review_python_change(b"import socket", b"import socket\nx = 1")["status"])

    def test_over_budget_and_invalid_source_fail_closed(self):
        self.assertEqual(["source_too_large"], review_python_change(b"", b" " * (MAX_SOURCE_BYTES + 1))["findings"])
        self.assertEqual(["source_not_parseable"], review_python_change(b"", b"value =")["findings"])
