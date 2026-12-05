"""Offline pagination regression from digest-pinned synthetic fixture bytes."""
from pathlib import Path
from tempfile import TemporaryDirectory

from demo_validation import FIXTURE, run_case, sha

DIRECTORY = FIXTURE.with_name("pagination")
SOURCE_DIGEST = "86e890ab8104c6484976426fe6fb78ad6c264b6a0bd61beee39617a755a0d38e"
TEST_DIGEST = "ba457f33a956ab49a8c2ef751dc840462c8c511b7ce528d0b2708bae613b4ae7"


def verify():
    baseline_source = (DIRECTORY / "pagination.py").read_bytes()
    tests = (DIRECTORY / "test_pagination.py").read_bytes()
    if sha(baseline_source) != SOURCE_DIGEST or sha(tests) != TEST_DIGEST:
        raise ValueError("Pagination fixture digest mismatch")
    reference = baseline_source.replace(b"start = page * size", b"start = (page - 1) * size")
    if reference == baseline_source:
        raise ValueError("Pagination reference did not modify the source")
    with TemporaryDirectory(prefix="nexus-pagination-") as folder:
        root = Path(folder)
        baseline = run_case(root / "baseline", baseline_source, tests, module="pagination")
        fixed = run_case(root / "reference", reference, tests, module="pagination")
    verified = (
        baseline["tests"] == fixed["tests"] == 2
        and baseline["failures"] == ["test_pagination.PaginationTests.test_first_page_starts_at_first_row"]
        and not (baseline["errors"] or fixed["errors"] or fixed["failures"])
        and not (baseline["skipped"] or fixed["skipped"])
        and (baseline["exit_code"], fixed["exit_code"]) == (1, 0)
        and baseline["tests_sha256"] == fixed["tests_sha256"] == TEST_DIGEST
        and baseline["source_sha256"] == SOURCE_DIGEST
        and fixed["source_sha256"] == sha(reference)
    )
    return {"mode": "offline reference fixture; no Codex output", "verified": verified,
            "baseline": baseline, "reference_fix": fixed}
