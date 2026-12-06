"""Durable, reviewable handoff for digest-pinned offline scenarios only."""
import difflib
import json
import sqlite3
from contextlib import closing
from datetime import datetime, timezone
from threading import Lock
from uuid import uuid4

from fastapi import HTTPException
from pydantic import BaseModel, ConfigDict, Field
from typing import Literal

from defensive_review import MAX_SOURCE_BYTES, review_python_change

import demo_validation as csv
import pagination_validation as pagination

SCENARIOS = {
    "csv": (csv.FIXTURE / "csv_export.py", b"delimiter=','", b"delimiter=';'", csv.verify,
            "The exporter selected comma instead of the required semicolon."),
    "pagination": (pagination.DIRECTORY / "pagination.py", b"start = page * size",
                   b"start = (page - 1) * size", pagination.verify,
                   "A one-based page number was used directly as a zero-based offset."),
}
VALIDATION_LOCK = Lock()


class Scenario(BaseModel):
    model_config = ConfigDict(extra="forbid")
    scenario: Literal["csv", "pagination"]


class CandidateDecision(BaseModel):
    model_config = ConfigDict(extra="forbid")
    sha256: str = Field(pattern=r"^[0-9a-f]{64}$")
    choice: Literal["approve", "reject"]


def now():
    return datetime.now(timezone.utc).isoformat()


def encode(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=True)


def init_candidates(db):
    db.execute("""CREATE TABLE IF NOT EXISTS demo_candidates (
        id TEXT PRIMARY KEY, manifest TEXT NOT NULL, digest TEXT NOT NULL,
        created_at TEXT NOT NULL, decision TEXT, decided_at TEXT
    )""")


def _get(db, candidate_id):
    row = db.execute("""SELECT manifest,digest,created_at,decision,decided_at
        FROM demo_candidates WHERE id=?""", (candidate_id,)).fetchone()
    if row is None:
        raise HTTPException(404, "Candidate not found")
    if csv.sha(row[0].encode()) != row[1]:
        raise HTTPException(503, "Candidate evidence did not match its digest")
    return {"id": candidate_id, "manifest": json.loads(row[0]), "sha256": row[1],
            "created_at": row[2], "decision": row[3], "decided_at": row[4]}


def get_candidate(path, candidate_id):
    with closing(sqlite3.connect(path)) as db:
        return _get(db, candidate_id)


def create_candidate(path, name):
    source_path, old, new, verify, finding = SCENARIOS[name]
    if not VALIDATION_LOCK.acquire(blocking=False):
        raise HTTPException(409, "Offline validation is already running")
    try:
        with source_path.open("rb") as fixture:
            source = fixture.read(MAX_SOURCE_BYTES + 1)
        fixed = source.replace(old, new, 1)
        review = review_python_change(source, fixed)
        if review["status"] != "passed":
            raise HTTPException(409, {"message": "Candidate failed defensive review", **review})
        result = verify()
    finally:
        VALIDATION_LOCK.release()
    if not result["verified"]:
        raise HTTPException(409, "The expected baseline and fixed test results were not both observed")
    matched = (source.count(old) == 1 and source != fixed
               and csv.sha(source) == result["baseline"]["source_sha256"]
               and csv.sha(fixed) == result["reference_fix"]["source_sha256"])
    if not matched:
        raise HTTPException(409, "The one-line fixture change did not match the validated files")
    filename = source_path.name
    patch = "".join(difflib.unified_diff(source.decode().splitlines(keepends=True),
        fixed.decode().splitlines(keepends=True), fromfile=f"a/{filename}", tofile=f"b/{filename}"))
    manifest = encode({"format": "nexus.offline-candidate.v2", "scenario": name,
        "finding": finding, "patch": patch, "validation": result, "defensive_review": review,
        "review": "Only the known one-line source change is allowed; tests are unchanged. "
                  "The Python diff passed a limited syntax-based policy check, not a general security audit.",
        "provenance": "Bundled reference candidate. No Codex model or external repository was used."})
    candidate_id = str(uuid4())
    digest = csv.sha(manifest.encode())
    with closing(sqlite3.connect(path)) as db, db:
        db.execute("INSERT INTO demo_candidates VALUES (?,?,?,?,NULL,NULL)",
                   (candidate_id, manifest, digest, now()))
        return _get(db, candidate_id)


def _require_current_review(candidate):
    review = candidate["manifest"].get("defensive_review") or {}
    if review.get("policy") != "python-syntax-delta.v1" or review.get("status") != "passed" or review.get("findings") != []:
        raise HTTPException(409, "Revalidate the candidate with the current defensive review")


def decide_candidate(path, candidate_id, decision):
    with closing(sqlite3.connect(path)) as db, db:
        db.execute("BEGIN IMMEDIATE")
        candidate = _get(db, candidate_id)
        if candidate["sha256"] != decision.sha256:
            raise HTTPException(409, "Decision does not match this exact candidate")
        if decision.choice == "approve":
            _require_current_review(candidate)
        if candidate["decision"] not in {None, decision.choice}:
            raise HTTPException(409, "A decision was already recorded")
        if candidate["decision"] is None:
            db.execute("UPDATE demo_candidates SET decision=?, decided_at=? WHERE id=?",
                       (decision.choice, now(), candidate_id))
        return _get(db, candidate_id)


def delivery_packet(path, candidate_id):
    candidate = get_candidate(path, candidate_id)
    if candidate["decision"] != "approve":
        raise HTTPException(409, "Approve this candidate before preparing delivery")
    _require_current_review(candidate)
    return {"format": "nexus.manual-handoff.v1", "candidate": candidate,
            "actor": "local-operator", "delivery": "prepared_only",
            "scope": "Bundled demo patch for human use. No push, PR, or merge occurred."}
