"""Refresh public evidence from the exact shipped synthetic tests."""
import difflib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "backend" / "api"))
from demo_validation import FIXTURE, verify
from pagination_validation import DIRECTORY, verify as verify_pagination


def main():
    result = verify()
    if not result["verified"]:
        raise SystemExit("Reference validation failed; public evidence was not refreshed")
    before = (FIXTURE / "csv_export.py").read_text(encoding="utf-8")
    after = before.replace("delimiter=','", "delimiter=';'", 1)
    result["diff"] = "".join(difflib.unified_diff(
        before.splitlines(keepends=True), after.splitlines(keepends=True),
        fromfile="baseline/csv_export.py", tofile="reference/csv_export.py",
    ))
    second = verify_pagination()
    if not second["verified"]:
        raise SystemExit("Pagination reference validation failed")
    before = (DIRECTORY / "pagination.py").read_text(encoding="utf-8")
    after = before.replace("start = page * size", "start = (page - 1) * size", 1)
    second["diff"] = "".join(difflib.unified_diff(
        before.splitlines(keepends=True), after.splitlines(keepends=True),
        fromfile="baseline/pagination.py", tofile="reference/pagination.py",
    ))
    result["pagination"] = second
    output = json.dumps(result, indent=2, sort_keys=True) + "\n"
    target = ROOT / "docs" / "demo-evidence.json"
    if sys.argv[1:] == ["--check"]:
        if not target.exists() or target.read_text(encoding="utf-8") != output:
            raise SystemExit("Public evidence is stale")
    elif len(sys.argv) == 1:
        target.write_text(output, encoding="utf-8", newline="\n")
    else:
        raise SystemExit("Usage: build_judge_demo.py [--check]")


if __name__ == "__main__":
    main()
