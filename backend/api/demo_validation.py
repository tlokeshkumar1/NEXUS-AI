"""Run the checked-in synthetic CSV fixture; never accepts user code or commands."""

import hashlib
import json
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory


FIXTURE = Path(__file__).resolve().parents[2] / "test_files" / "fixtures" / "csv_export"
RUNNER = """
import json, sys, unittest
sys.path.insert(0, '.')
suite = unittest.defaultTestLoader.discover('.', pattern=sys.argv[1])
result = unittest.TextTestRunner(verbosity=0).run(suite)
print(json.dumps({
    'tests': result.testsRun,
    'failures': sorted(case.id() for case, _ in result.failures),
    'errors': sorted(case.id() for case, _ in result.errors),
    'skipped': len(result.skipped),
}))
sys.exit(not result.wasSuccessful())
"""


def sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def run_case(folder: Path, source: bytes, tests: bytes, *, module="csv_export") -> dict:
    if module not in {"csv_export", "pagination"}:
        raise ValueError("Unknown bundled fixture")
    test_file = f"test_{module}.py"
    folder.mkdir()
    (folder / f"{module}.py").write_bytes(source)
    (folder / test_file).write_bytes(tests)
    result = subprocess.run(
        [sys.executable, "-I", "-B", "-c", RUNNER, test_file], cwd=folder,
        capture_output=True, text=True, encoding="utf-8", timeout=15,
    )
    records = json.loads(result.stdout)
    records["exit_code"] = result.returncode
    records["tests_sha256"] = sha((folder / test_file).read_bytes())
    records["source_sha256"] = sha((folder / f"{module}.py").read_bytes())
    return records


def verify() -> dict:
    broken = (FIXTURE / "csv_export.py").read_bytes()
    regression = (FIXTURE / "test_csv_export.py").read_bytes()
    if sha(broken) != "44527c30d2c557f8d5443550d9af87054e6e9f79acd30cc56eff3fd5d6195474" or sha(regression) != "ce5f124133c95d790071754be77664d38f2bd71e4a6d43beeb607d77fb945269":
        raise ValueError("Checked-in fixture bytes did not match the expected digest")
    original = b"delimiter=','"
    if broken.count(original) != 1:
        raise ValueError("Reference change no longer matches the known baseline")
    reference = broken.replace(original, b"delimiter=';'", 1)
    with TemporaryDirectory(prefix="nexus-csv-validation-") as directory:
        root = Path(directory)
        baseline = run_case(root / "baseline", broken, regression)
        candidate = run_case(root / "reference", reference, regression)
    passed = (
        baseline["tests"] == candidate["tests"] == 2
        and baseline["failures"] == ["test_csv_export.ExportTests.test_required_semicolon_delimiter"]
        and candidate["failures"] == []
        and not (baseline["errors"] or candidate["errors"] or baseline["skipped"] or candidate["skipped"])
        and (baseline["exit_code"], candidate["exit_code"]) == (1, 0)
        and baseline["tests_sha256"] == candidate["tests_sha256"] == sha(regression)
        and baseline["source_sha256"] == sha(broken)
        and candidate["source_sha256"] == sha(reference)
    )
    return {
        "mode": "offline reference fixture; no Codex output",
        "verified": passed,
        "baseline": baseline,
        "reference_fix": candidate,
    }
