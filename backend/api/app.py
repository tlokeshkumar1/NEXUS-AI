"""NEXUS AI local API foundation."""
import os
import secrets
import sqlite3
from contextlib import asynccontextmanager, closing
from pathlib import Path
import subprocess

from demo_validation import verify as verify_csv_demo

from fastapi import Depends, FastAPI, Header, HTTPException, Query, Request
from fastapi.responses import StreamingResponse

from offline_candidates import (VALIDATION_LOCK, CandidateDecision, Scenario, create_candidate,
                                decide_candidate, delivery_packet, get_candidate, init_candidates)
from repository_review import (ReviewDraft, get_repository_review_history,
                               init_repository_reviews, review_repository_candidate)
from repositories import allowed_repositories, inventory
from work_items import RequestDraft, init_requests, list_requests, save_request
from workflows import PlanDecision, create_plan, decide_plan, export_plan_evidence, get_plan, init_workflows, plan_event_stream


def create_app(db_path: Path | None = None, token: str | None = None) -> FastAPI:
    path = db_path or Path(os.getenv("NEXUS_DB_PATH", Path(__file__).with_name("nexus.sqlite3")))
    authority = token if token is not None else os.getenv("NEXUS_LOCAL_TOKEN", "")

    @asynccontextmanager
    async def lifespan(app):
        path.parent.mkdir(parents=True, exist_ok=True)
        with closing(sqlite3.connect(path)) as db, db:
            db.execute("CREATE TABLE IF NOT EXISTS schema_metadata (version INTEGER PRIMARY KEY)")
            init_requests(db)
            init_workflows(db)
            init_candidates(db)
            init_repository_reviews(db)
            db.execute("INSERT OR IGNORE INTO schema_metadata(version) VALUES (6)")
        yield

    api = FastAPI(title="NEXUS AI", version="0.1.0", lifespan=lifespan)

    def demo_enabled() -> bool:
        return os.getenv("NEXUS_ENABLE_OFFLINE_DEMO") == "1"

    @api.get("/api/health")
    def health():
        try:
            with closing(sqlite3.connect(f"{path.resolve().as_uri()}?mode=ro", uri=True)) as db:
                version = db.execute("SELECT MAX(version) FROM schema_metadata").fetchone()[0]
        except sqlite3.Error as exc:
            raise HTTPException(503, "Storage unavailable") from exc
        return {"status": "healthy", "mode": "local", "schema_version": version}

    def require_operator(request: Request):
        if not authority:
            raise HTTPException(503, "Local operator authentication is not configured")
        presented = request.headers.get("authorization", "").encode()
        expected = f"Bearer {authority}".encode()
        if not secrets.compare_digest(presented, expected):
            raise HTTPException(401, "Authentication required", headers={"WWW-Authenticate": "Bearer"})
        return {"role": "operator", "mode": "local"}

    @api.get("/api/session")
    def session(operator: dict = Depends(require_operator)):
        return operator

    @api.get("/api/repositories")
    def repositories(_operator: dict = Depends(require_operator)):
        return {"aliases": sorted(allowed_repositories())}

    @api.get("/api/repositories/{alias}")
    def repository(alias: str, branch: str | None = Query(default=None, max_length=200),
                   _operator: dict = Depends(require_operator)):
        return inventory(alias, branch)

    @api.post("/api/requests", status_code=201)
    def new_request(draft: RequestDraft, _operator: dict = Depends(require_operator)):
        if draft.repository not in allowed_repositories():
            raise HTTPException(404, "Repository not found")
        return save_request(path, draft)

    @api.get("/api/requests")
    def requests(limit: int = Query(50, ge=1, le=100), offset: int = Query(0, ge=0, le=10_000),
                 _operator: dict = Depends(require_operator)):
        return {"items": list_requests(path, limit, offset)}

    @api.post("/api/requests/{request_id}/plan", status_code=201)
    def plan_request(request_id: str, branch: str | None = Query(default=None, max_length=200),
                     _operator: dict = Depends(require_operator)):
        return create_plan(path, request_id, branch)

    @api.get("/api/plans/{plan_id}")
    def plan(plan_id: str, _operator: dict = Depends(require_operator)):
        return get_plan(path, plan_id)

    @api.get("/api/plans/{plan_id}/events")
    def events(plan_id: str, last_event_id: int = Header(default=0, ge=0),
               _operator: dict = Depends(require_operator)):
        return StreamingResponse(iter(plan_event_stream(path, plan_id, last_event_id)),
                                 media_type="text/event-stream",
                                 headers={"Cache-Control": "no-store"})

    @api.post("/api/plans/{plan_id}/decision")
    def review_plan(plan_id: str, decision: PlanDecision, _operator: dict = Depends(require_operator)):
        return decide_plan(path, plan_id, decision)

    @api.post("/api/plans/{plan_id}/static-review")
    def static_review(plan_id: str, draft: ReviewDraft, _operator: dict = Depends(require_operator)):
        from fastapi.responses import JSONResponse

        return JSONResponse(review_repository_candidate(path, plan_id, draft.candidate_revision),
                            headers={"Cache-Control": "no-store"})

    @api.get("/api/plans/{plan_id}/static-review")
    def static_review_history(plan_id: str, _operator: dict = Depends(require_operator)):
        from fastapi.responses import JSONResponse

        return JSONResponse(get_repository_review_history(path, plan_id),
                            headers={"Cache-Control": "no-store"})

    @api.get("/api/plans/{plan_id}/evidence")
    def evidence(plan_id: str, _operator: dict = Depends(require_operator)):
        from fastapi.responses import JSONResponse

        return JSONResponse(export_plan_evidence(path, plan_id), headers={"Cache-Control": "no-store"})

    @api.get("/api/demo")
    def demo_status(_operator: dict = Depends(require_operator)):
        return {"enabled": demo_enabled()}

    @api.post("/api/demo/csv-validation")
    def run_demo(request: Request, _operator: dict = Depends(require_operator)):
        if not demo_enabled():
            raise HTTPException(404, "Offline demo is disabled")
        if not request.client or request.client.host not in {"127.0.0.1", "::1"}:
            raise HTTPException(403, "Offline demo is only available locally")
        if not VALIDATION_LOCK.acquire(blocking=False):
            raise HTTPException(409, "Offline validation is already running")
        try:
            return verify_csv_demo()
        except (OSError, ValueError, subprocess.SubprocessError) as exc:
            raise HTTPException(503, "Bundled validation could not run") from exc
        finally:
            VALIDATION_LOCK.release()

    def require_local_demo(request: Request):
        if not demo_enabled():
            raise HTTPException(404, "Offline demo is disabled")
        if not request.client or request.client.host not in {"127.0.0.1", "::1"}:
            raise HTTPException(403, "Offline demo is only available locally")

    @api.post("/api/demo/candidates", status_code=201)
    def prepare_candidate(scenario: Scenario, request: Request, _operator: dict = Depends(require_operator)):
        require_local_demo(request)
        try:
            return create_candidate(path, scenario.scenario)
        except (OSError, ValueError, subprocess.SubprocessError) as exc:
            raise HTTPException(503, "Bundled validation could not run") from exc

    @api.get("/api/demo/candidates/{candidate_id}")
    def candidate(candidate_id: str, request: Request, _operator: dict = Depends(require_operator)):
        require_local_demo(request)
        return get_candidate(path, candidate_id)

    @api.post("/api/demo/candidates/{candidate_id}/decision")
    def candidate_decision(candidate_id: str, decision: CandidateDecision, request: Request,
                           _operator: dict = Depends(require_operator)):
        require_local_demo(request)
        return decide_candidate(path, candidate_id, decision)

    @api.get("/api/demo/candidates/{candidate_id}/handoff")
    def candidate_handoff(candidate_id: str, request: Request, _operator: dict = Depends(require_operator)):
        require_local_demo(request)
        return delivery_packet(path, candidate_id)

    return api


app = create_app()
