# NEXUS AI build evidence

| Stage | Verification | Result |
|---|---|---|
| Phase 0 | Inspected designated folder and tool availability | Empty baseline; first local Git commit |
| Phase 1 | Python unittest: persistence and local operator authorization | 2 passed |
| Phase 1 | Uvicorn startup with temporary SQLite and localhost HTTP | 200 and healthy schema 1 |
| Phase 1 | npm install and Vite production build | Passed; Astryx directive and chunk-size warnings |
| Phase 1 | Headless browser at requested 1280 and 390 px windows | Built page rendered and displayed live localhost API status |

Tools used to implement and verify: ChatGPT Dot, Git, Python, FastAPI,
Uvicorn, npm, Vite, Astryx, and local Edge.
No runtime Codex execution, model calls, external repository writes, or
deployment are asserted. The coding assistant model ID was not exposed
to this session. This is a development record, not a competition sign-off.

## Additional checkpoints

- Phase 2: three backend tests and Vite build passed; read-only inspection of
  the actual NEXUS main tree returned the expected commit. No remote read.
- Phase 3: four backend tests and Vite build passed; local browser created a
  request through the UI and saw the API result. Temporary SQLite only.

- Phase 4 checkpoint: five backend tests, Vite build, a git-backed SSE replay
  regression, and browser request-to-review-plan flow passed locally. No Codex
  runtime or autonomous edits were used.

- Phase 5 checkpoint: Codex CLI 0.174.0-alpha.17 authenticated with ChatGPT,
  model gpt-6.2-sol. One invocation completed; the permitted edit was blocked
  by the managed sandbox and no diff was produced. The one-failure synthetic
  baseline is preserved separately from the passing 5-test backend suite.
  No raw runtime logs or session identifiers are included.

- Phase 9/12 checkpoints: seven backend tests and a Vite build passed. Real
  browser smoke checks at requested 1280 and 390 px windows created a local
  request and plan, recorded an approval, and requested and checked the JSON
  download through the UI. Tests cover stale plan revisions, conflicting choices,
  authorization, decision event idempotence, and digest recomputation.
