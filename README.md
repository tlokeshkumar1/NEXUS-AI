# NEXUS AI

**Don't just generate code. Engineer the entire solution.**

An evidence-driven engineering workspace: understand an issue, plan a change,
review the patch and regression results, then make a human decision.

See [the implementation tracker](docs/IMPLEMENTATION_TRACKER.md) for verified status.

## Local setup

Use Python 3.12 and Node.js 22.12+. Run these in separate terminals from the repository root.

### FastAPI

```powershell
cd backend/api
python -m venv venv
.\venv\Scripts\Activate.ps1
pip install -r requirements.txt
uvicorn app:app --reload --port 8000
```

If PowerShell blocks activation, call `.\venv\Scripts\python.exe` directly with
`-m pip install -r requirements.txt` or `-m uvicorn app:app --reload --port 8000`.
On Linux/macOS use `source venv/bin/activate` to activate the environment.

### Vite

```powershell
cd frontend
npm.cmd install
npm.cmd run dev
```

Use `npm` on Linux/macOS or in shells with a working npm shim. Visit
[http://localhost:5173](http://localhost:5173). Vite proxies local API requests
to port 8000. Do not expose this development server to the internet.

### Tests

Install test dependencies from the repository root and run the suite in
`test_files/` with the backend virtual environment:

```powershell
.\backend\api\venv\Scripts\python.exe -m pip install -r backend/api/requirements-dev.txt
.\backend\api\venv\Scripts\python.exe -m unittest discover -s test_files -t . -v
```

On Linux/macOS, use `./backend/api/venv/bin/python` instead. From `frontend`,
run `npm run build`.
The optional `NEXUS_LOCAL_TOKEN` environment variable configures one local
operator for the session verification endpoint; no production identity provider
or external repository credentials are configured.

### Inspect a local repository

Before starting the API, configure an alias for each repository you control.
On PowerShell, for this project:

```powershell
$env:NEXUS_REPOSITORIES = (@{ nexus = 'D:\Projects\NEXUS AI' } | ConvertTo-Json -Compress)
$env:NEXUS_LOCAL_TOKEN = [guid]::NewGuid().ToString('N')
$env:NEXUS_LOCAL_TOKEN
```

Enter the displayed token in the local Repositories panel. It stays in
the page's memory and is not saved to browser storage. The API accepts aliases,
not arbitrary paths or remote URLs. Inventory reads the committed tree; it
doesn't run application code or include uncommitted files.

### Review a local Python candidate
For a configured repository, create a request, prepare and approve its plan,
then paste the full SHA of a candidate commit descended from the pinned plan
revision. **Run static patch review** checks Git objects without reading the
working tree or executing code. This bounded policy supports additions and
edits to ordinary Python source; unsupported changes are blocked. The result
does not attest to test results, authorize delivery, or create a pull request. Each approved plan permits an
initial candidate and two distinct manual revisions. Replays use the
recorded result, and **Load review history** shows passing and blocked attempts.

### Run the offline CSV demo in the browser

Before starting or restarting Uvicorn in the backend terminal, set:

```powershell
$env:NEXUS_ENABLE_OFFLINE_DEMO = '1'
$env:NEXUS_LOCAL_TOKEN = [guid]::NewGuid().ToString('N')
$env:NEXUS_LOCAL_TOKEN
```

Use the local Vite frontend, enter the token in **Local repositories** and
select **Load repositories**, then **Run offline CSV demo**. It works without
a configured repository. Only the bundled synthetic fixture runs in temporary
copies. The expected baseline result is 1/2 passing; the offline reference
fix is 2/2. This is not a recorded or simulated Codex execution. Leave the
feature disabled for non-demo use; do not expose the demo server publicly.

### Review and approve a demo patch
Use **Validate CSV candidate** or **Validate pagination candidate** to run the
bundled regression and view the exact diff. Approval is separate from plan
approval and binds to the displayed evidence hash. Then select **Prepare
local handoff**. This produces a review packet, not a GitHub pull request.

### Rerun the browser smoke check

After `npm.cmd run build` in `frontend`, run this from the project root:

```powershell
.\backend\api\venv\Scripts\python.exe -m test_files.smoke_web_demo
```

It launches a temporary loopback API and headless Chromium, checks the actual
CSV test results at two requested window widths, then stops. It doesn't use
your existing database or token. If Edge/Chromium isn't found, set
`NEXUS_BROWSER` to the full path of a Chromium browser executable.

### Continuous integration

The checked-in Windows workflow runs the backend suite, installs the frontend
from its npm lockfile, builds it, and runs the browser smoke check. It does not
require application secrets or publish artifacts. Local checks are not a hosted
GitHub Actions result.

## Run the packaged demo (no Node needed)

Extract the full demo ZIP and run these commands from its root with Python 3.12:

```powershell
python -m venv backend/api/venv
.\backend\api\venv\Scripts\python.exe -m pip install -r backend/api/requirements.txt
.\backend\api\venv\Scripts\python.exe backend/api/run_demo.py
```

On Linux/macOS substitute `./backend/api/venv/bin/python` for the Windows
interpreter. The first install needs access to Python packages. Open
http://127.0.0.1:8000, paste the printed local token in **Local repositories**,
then select **Load repositories** and **Run offline CSV demo**. The launcher
uses a temporary database and no configured repositories. This is a local,
synthetic reference demo, not a hosted deployment or a live Codex repair.
