# Synthetic CSV regression fixture

This fixture intentionally reproduces a formatting bug. It is not part of the
normal passing test suite. From the project root on Windows, run:

```powershell
$python = (Resolve-Path .\backend\api\venv\Scripts\python.exe).Path
Push-Location .\test_files\fixtures\csv_export
try { & $python -B -m unittest -v } finally { Pop-Location }
```

Baseline: multiline quoting passes; the semicolon-delimiter assertion fails.
Use a disposable copy for a repair demonstration. Do not alter the regression
expectation or claim the fixture is fixed until a repaired copy passes both.

To verify the before-and-after comparison from the project root:

```powershell
.\backend\api\venv\Scripts\python.exe -m test_files.verify_csv_demo
```

The command compares temporary copies and prints JSON. The reference fix is
deterministic and offline, not a Codex response.
