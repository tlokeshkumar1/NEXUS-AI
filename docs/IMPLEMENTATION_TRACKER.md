# NEXUS AI implementation tracker

## Current audit and continuation (2026-12-06)

The repository contains 55 tracked files and began this pass with a clean Git
working tree at `a7a9f2a`. The historical Phase 0 note below describes the
initial empty directory, not the current repository. The current application is
a local FastAPI/SQLite operator workspace with an allowlisted Git inventory,
request and plan persistence, replayable plan events, manual static candidate
review, and a synthetic offline demo. The React/Vite frontend uses installed
Astryx components. `README.md` documents startup and limits.

| ID | Requirement | Priority | Depends on | Status | Acceptance / evidence | Files | Blocker |
|---|---|---|---|---|---|---|---|
| P0-01 | Existing repository audit | P0 | none | OFFLINE_VERIFIED | Clean starting tree; 55 tracked files; baseline 18 unittest tests passed; Vite build passed locally | this tracker | Full security audit remains Phase 14 |
| P4-01 | Plan event identity and replay | P1 | local plans | OFFLINE_VERIFIED | `test_workflows.py` checks replay after sequence 2 and structured event identity; full suite passed | `backend/api/workflows.py`, `test_files/test_workflows.py` | Continuous live stream and job ownership unimplemented |
| P5-01 | Isolated live Codex edit | P0 | approved runner | BLOCKED | Earlier authenticated CLI returned no edit; no successful live patch evidence | none | Approved isolation-capable runner and live verification |
| P6-01 | General repository test execution | P0 | isolated runner | NOT_STARTED | Bundled fixture validation does not count | none | Safe execution environment |
| P9-01 | Final patch approval | P0 | validated patch | NOT_STARTED | Current approvals cover plan or offline fixture candidate | none | General validation and identity model |
| P10-01 | GitHub PR delivery | P1 | approved validated patch | NOT_STARTED | No live delivery claimed | none | Explicit authorization and integration |

Verified completion: 2 of these 6 scoped requirements (33%). This is a
checkpoint denominator, not a claim that the full product is 33% complete.
Other requirements in the master brief are unverified until individually mapped
and tested. No credentials were inspected or external actions performed here.

Next dependency-ready task: design and verify a disposable, restricted runner
before executing code from an arbitrary repository. Keep the existing manual
static-review path available. Current commands: `backend/api/venv/Scripts/python.exe
-m unittest discover -s test_files -t . -q` from the root, and `npm run build`
from `frontend`. There are no current test failures. No runner or credential
decision has been made.

## Phase 0 - Existing repository audit

OFFLINE_VERIFIED. The designated Windows folder contained no files, Git
metadata, application code, or tests. No prior implementation could be reused.
Git 2.37, Python 3.12, Node 22, and a Git author are available. Use npm.cmd in
PowerShell because this machine blocks the npm.ps1 wrapper. No external
credentials or integrations were accessed.

Decisions: FastAPI in backend/api and React/Vite in frontend. Use Astryx
components. Keep local development reproducible and independently testable.
Record local Git commits only, and leave any live verification clearly labeled.

## Pending phases

| Phase | Scope | Status |
|---|---|---|
| 1 | Local architecture and foundation | OFFLINE_VERIFIED |
| 2 | Repository intelligence | IN_PROGRESS |
| 3 | Local engineering requests | OFFLINE_VERIFIED |
| 4 | Orchestration and events | IN_PROGRESS |
| 5 | Codex execution evidence | IN_PROGRESS |
| 6 | Automated validation | IN_PROGRESS |
| 7 | Defensive review | NOT_STARTED |
| 8 | Repair iterations | NOT_STARTED |
| 9 | Human governance | IN_PROGRESS |
| 10 | GitHub delivery | NOT_STARTED |
| 11 | Enterprise UI | NOT_STARTED |
| 12 | Evidence and reporting | IN_PROGRESS |
| 13 | End-to-end demo | IN_PROGRESS |
| 14 | Reliability audit | NOT_STARTED |
| 15 | Competition readiness | IN_PROGRESS |

## Phase 1 checkpoint

Backend: 2 unit tests passed and a real Uvicorn HTTP health smoke check passed.
Frontend: Vite production build completed. A local browser rendered the built
page at requested windows of 1280 and 390 px and displayed real API health.
The build reports a chunk-size advisory; no performance budget is certified.
Local authentication is scoped to one operator, not a production identity provider.
No runtime Codex model or external integrations have been used.

## Phase 2 local checkpoint

Verified: operator-only allowlisted repository inventory, explicit branch
selection, immutable commit identifiers, top-level tree and framework markers. Three
backend tests passed; Vite built. No repo code runs and no working tree files are
read or modified by inventory. External GitHub connection, deeper source
inspection, and disposable checkout are not verified and are not counted complete.

## Phase 3 local checkpoint

Added operator-created, categorized engineering requests linked to configured
repositories, SQLite history, and the Astryx web form. Four backend tests passed;
production Vite build passed. A local browser submitted a real request, received
HTTP 201, and rendered the stored response. No model classification or live
integrations are asserted. Next: persistent plan and evidence timeline.

## Phase 4 local checkpoint

Five backend tests and Vite build passed. Browser created an engineering request
and rendered its persisted review plan. The local planner pins an immutable Git
commit, records real inventory and planning events, and supports SSE replay
with Last-Event-ID. Repeat planning of the same revision returns the same plan.
No root cause is asserted from inventory, no LLM is used and no patch is applied.
The full multi-agent orchestration and advanced source investigation remain open.

Next: decide the authorized runtime Codex authentication and isolated non-security
demo checkout for Phase 5. Neither CODEX_API_KEY nor OPENAI_API_KEY was present
in the inspecting process and a Codex CLI was not resolved on PATH. No credentials
were read or requested and no live calls were attempted.

## Phase 5 checkpoint: authenticated Codex call, edit blocked

One approved live CLI invocation authenticated with ChatGPT and returned a
response from gpt-6.2-sol. The managed sandbox rejected the child tool call;
Codex reported no edits, and the disposable fixture Git tree was unchanged.
The baseline intentionally failed one of two fixture tests. No repair, retest
of a repaired fixture, API-to-Codex integration, or automated delivery is verified.

The suite now lives under root test_files and passed 5/5 using the new backend/api/venv.
The intentionally failing fixture is isolated in test_files/fixtures/csv_export.

## Phase 9 local checkpoint

Authenticated operators can approve or reject a plan for its exact pinned
revision. Decisions are immutable, replays are idempotent, and a recorded
decision creates one event. This is plan-only approval; no runtime execution,
patch approval, remote delivery, or production role model has been verified.

## Phase 12 local checkpoint

An authorized user can export JSON evidence for the pinned plan, human
decision, and recorded events. The SHA-256 digest covers sorted, compact,
ASCII-escaped UTF-8 JSON for the manifest; it is not a signature. Source and
request text are not in this export. The current manifest does not claim model
execution, patch validation, or delivery. Review metadata before external sharing.

## Phase 6 local checkpoint

The synthetic CSV reference harness runs unchanged tests against a clean
broken baseline and a separate reference fix. It requires the exact expected
regression failure, no other failures, and a clean fixed run. It records file
SHA-256 digests and runs only shipped fixture code. Full suite: 8 passed.
This does not validate a live Codex patch or arbitrary external repositories.

## Phase 13 local demo checkpoint

The browser now runs the real bundled CSV baseline and reference checks via
FastAPI. The feature is opt-in and requires both local operator authentication
and a loopback request. Only digest-checked shipped fixture bytes execute.
Nine backend tests passed, Vite built, and local browser smoke rendered both
results using requested 1280 and 390 px windows. A live Codex edit and a
second independent demonstration scenario are not yet verified.

## Phase 15 reproducibility checkpoint

Saved the Windows-verified browser smoke in test_files/smoke_web_demo.py.
Its demo token and SQLite database are temporary. It stops its local API
and checks the built web application at requested 1280 and 390 px widths.
This is not final competition readiness: live Codex edits, GitHub delivery,
additional scenarios and complete security sign-off remain open.

## Phase 14 verification workflow checkpoint

Added Windows CI for the backend tests, lockfile-based frontend build, and
loopback browser smoke. The workflow uses read-only repository permissions,
does not persist checkout credentials, and performs no deployments. Backend
tests, the local Vite build, and both browser widths passed on Windows.
Hosted CI remains unverified until the workflow runs on GitHub.

## Phase 15 local release checkpoint

The local demo launcher serves the built frontend alongside FastAPI on
loopback and uses a fresh token and temporary SQLite database. The ZIP is
assembled from committed source and built frontend assets; no virtual
environment, database, or local configuration is bundled. Ten backend tests
passed, including the release app test. This is a runnable local release,
not a deployed URL or a live Codex repair.

## Phase 15 judge-facing demo checkpoint

The public demo presents the real recorded test counts, reference diff, failing
test, and shared test digest. Refresh or verify the evidence with
`scripts/build_judge_demo.py` or `scripts/build_judge_demo.py --check`.
The public page is static and has no operator API, access keys, or ability to
execute a visitor's code. This is not a live Codex implementation.

## Phase 7 defensive checkpoint

The packaged local demo now rejects unrecognized Host headers before serving
either static content or API routes. The regression exercises both an unexpected
host and the documented loopback URL. This is one defensive fix, not a complete
automated security review of patches.

## Phase 13 second offline scenario

A separate pagination fixture exposes an off-by-one page offset. The unchanged
synthetic tests report 1/2 passes at baseline and 2/2 with the reference fix.
Both cases use temporary copies of digest-pinned fixtures, not external projects
or Codex-generated patches. Both cases are included in the judge-facing evidence.

## Phases 6/7/9/10: local approval-to-handoff checkpoint

The loopback-only API can build either bundled reference candidate, verify
the reproduced baseline failure and unchanged passing tests, and record the
exact one-line diff and its SHA-256. Approval and rejection are immutable
and bound to that complete candidate manifest. Only an approved candidate
can produce a manual handoff packet. This differs from the separate plan
decision. No arbitrary repository code, live Codex patch, security sign-off,
GitHub push, or PR is claimed.

## Phases 2/4: pinned investigation checkpoint

New plans scan versioned source and test paths in the allowlisted repository
at the selected immutable commit. The request title and details rank a
bounded list of filename leads with Git object IDs, kept with the plan and
displayed in the local workspace. The investigation event is recorded only
after that scan. Uncommitted files, symlinks, submodules, hidden directories,
and common vendor/build directories are not included. This is path-level
evidence, not source analysis, a reproduced incident, or proof of root cause.
Existing plans remain immutable.

## Continuation: live execution and delivery remain open

The local Docker server responded as Windows/x86_64, listed no local images,
and WSL was not installed. The preceding authenticated Codex run did not
produce an isolated edit. No isolation controls were relaxed and nothing
was installed. Do not use the operator's original checkout as a fallback.

Next: select an approved isolation-capable runner. Before claiming Phase 5
or accepting general repository patches, verify a disposable run on a
non-security sample: immutable base commit, workspace-only access, clean
external checkout, actual Codex execution ID and modified-file diff.
Run pre/post tests with the same commands and dependencies, retaining
evidence of permissions, resource limits and cleanup. Keep patch approval
separate from plan approval. A real GitHub PR needs a verified candidate
and authorization for the exact repository and branch. The public GitHub
Pages evidence remains a static record, not the live application.

## Phase 11: offline candidate review screen

The Vite build and 13 backend tests passed. Headless Edge verified CSV
results and the pagination validate-review-approve-handoff flow at
requested widths of 1280 and 390 pixels. This does not verify the live
Codex runner, a full enterprise UI, or GitHub delivery.

## Phase 7: defensive review gate for offline candidates

The bundled Python candidate flow compares syntax-level indicators before
running its fixture regression. An invalid or oversized input, or newly
introduced restricted imports or dynamic-execution calls, blocks the
candidate. Findings are rule identifiers, not source excerpts. The policy
result is recorded in the manifest covered by the approval digest. Older
candidates without this review cannot be approved or handed off; rerun
validation to create a reviewed candidate. All 17 backend tests passed, along with the approval-to-handoff browser
smoke checks at 1280 and 390 px.
This is a narrow static guard, not a comprehensive security analysis or
a live reviewer for arbitrary repositories. Live Codex, isolated
validation for general repos, bounded repair, and GitHub delivery remain open.

## Phase 7: static review beyond bundled demos

An authenticated operator can review a full candidate SHA descending from
an approved plan's pinned base in an allowlisted Git repository. The endpoint
compares committed Git objects (not working files), bounds the number and
size of changes, and blocks unsupported file changes. It returns a
digest-bound report of paths, object hashes and rule results, not source.
The plan screen displays findings and explicitly marks tests as not run
and delivery as unauthorized. All 18 backend tests passed, including a
disposable Git repository with passing and blocked committed candidates.
This is static review only. It does not authorize testing or PR delivery.
The hosted Codex smoke run is paused; automatic repair and live PR delivery
still need separate end-to-end verification.

## Phase 8 checkpoint: bounded manual revisions

The approved-plan workflow now records one initial static review and up to
two distinct manual candidate revisions. Results and timestamps survive
restart. Replaying an exact candidate returns its stored result without
using a slot. The database serializes the final cap check and event write.
The plan screen and evidence export expose passing and blocked attempts.
All 18 backend tests, the production frontend build, and desktop/mobile
headless browser checks passed. This is manual revision review, not
automatic Codex repair. The latter still requires an authorized isolated
runner, live model evidence and actual post-change testing. PR delivery
remains a separate, approval-gated live integration.
