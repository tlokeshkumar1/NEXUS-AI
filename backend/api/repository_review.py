"""Read-only defensive review of an explicit, local Git candidate revision."""
import hashlib
import json
import re
import sqlite3
from contextlib import closing
from datetime import datetime, timezone
from threading import BoundedSemaphore

from fastapi import HTTPException
from pydantic import BaseModel, ConfigDict, Field

from defensive_review import MAX_SOURCE_BYTES, review_python_change
from repositories import _exact_root, allowed_repositories, git, git_bytes
from workflows import get_plan

OID = r"(?:[a-f0-9]{40}|[a-f0-9]{64})"
MAX_FILES = 12


class ReviewDraft(BaseModel):
    model_config = ConfigDict(extra="forbid")
    candidate_revision: str = Field(pattern=f"^{OID}$")


def _read_blob(root, oid):
    if int(git(root, "cat-file", "-s", oid)) > MAX_SOURCE_BYTES:
        return None
    return git_bytes(root, "cat-file", "blob", oid)


MAX_REVIEW_ATTEMPTS = 3
REVIEW_SLOTS = BoundedSemaphore(2)


def init_repository_reviews(db):
    db.execute("""CREATE TABLE IF NOT EXISTS repository_review_attempts (
        plan_id TEXT NOT NULL, revision TEXT NOT NULL, ordinal INTEGER NOT NULL,
        recorded_at TEXT NOT NULL, evidence TEXT NOT NULL,
        PRIMARY KEY(plan_id, revision), UNIQUE(plan_id, ordinal)
    )""")


def _approved_plan(path, plan_id):
    plan = get_plan(path, plan_id)
    if plan["status"] != "plan_approved":
        raise HTTPException(409, "Approve the engineering plan first")
    return plan


def _reviews(db, plan_id):
    rows = db.execute("""SELECT revision,ordinal,recorded_at,evidence FROM repository_review_attempts
        WHERE plan_id=? ORDER BY ordinal""", (plan_id,)).fetchall()
    return [{"candidate_revision": revision, "attempt": ordinal, "recorded_at": at,
             "status": json.loads(evidence)["manifest"]["status"], "sha256": json.loads(evidence)["sha256"]}
            for revision, ordinal, at, evidence in rows]


def get_repository_review_history(path, plan_id):
    _approved_plan(path, plan_id)
    with closing(sqlite3.connect(path)) as db:
        reviews = _reviews(db, plan_id)
    return {"attempts": reviews, "max_attempts": MAX_REVIEW_ATTEMPTS,
            "remaining": MAX_REVIEW_ATTEMPTS - len(reviews), "mode": "manual static review only"}


def _cached_review(db, plan_id, candidate):
    row = db.execute("""SELECT evidence FROM repository_review_attempts WHERE plan_id=? AND revision=?""",
                     (plan_id, candidate)).fetchone()
    return json.loads(row[0]) if row else None


def _ensure_attempt_available(db, plan_id):
    if db.execute("SELECT COUNT(*) FROM repository_review_attempts WHERE plan_id=?", (plan_id,)).fetchone()[0] >= MAX_REVIEW_ATTEMPTS:
        raise HTTPException(409, "Static review limit reached: one initial candidate and two revisions")


def review_repository_candidate(db_path, plan_id, candidate):
    plan = _approved_plan(db_path, plan_id)
    with closing(sqlite3.connect(db_path)) as db:
        cached = _cached_review(db, plan_id, candidate)
        if cached:
            return cached
        _ensure_attempt_available(db, plan_id)

    if not REVIEW_SLOTS.acquire(blocking=False):
        raise HTTPException(429, "Static review is busy")
    try:
        report = _inspect_candidate(plan, plan_id, candidate)
    finally:
        REVIEW_SLOTS.release()

    with closing(sqlite3.connect(db_path)) as db, db:
        db.execute("BEGIN IMMEDIATE")
        cached = _cached_review(db, plan_id, candidate)
        if cached:
            return cached
        _ensure_attempt_available(db, plan_id)
        if plan["report"]["repository"]["alias"] not in allowed_repositories():
            raise HTTPException(404, "Engineering plan not found")
        at = datetime.now(timezone.utc).isoformat()
        db.execute("""INSERT INTO repository_review_attempts (plan_id,revision,ordinal,recorded_at,evidence)
            SELECT ?,?,COUNT(*)+1,?,? FROM repository_review_attempts WHERE plan_id=?""",
            (plan_id, candidate, at, json.dumps(report), plan_id))
        db.execute("""INSERT INTO plan_events (plan_id,sequence,kind,at,message)
            SELECT ?,COALESCE(MAX(sequence),0)+1,?,?,? FROM plan_events WHERE plan_id=?""",
            (plan_id, "review.static_completed", at,
             "Static candidate review " + report["manifest"]["status"] + "; no tests or delivery.", plan_id))
    return report


def _inspect_candidate(plan, plan_id, candidate):
    repository = plan["report"]["repository"]["alias"]
    base = plan["revision"]
    if not re.fullmatch(OID, base):
        raise HTTPException(422, "Invalid pinned plan revision")
    root = _exact_root(repository)
    resolved = git(root, "rev-parse", "--verify", "--end-of-options", f"{candidate}^{{commit}}").strip()
    if resolved != candidate or base == candidate or git(root, "merge-base", base, candidate).strip() != base:
        raise HTTPException(409, "Candidate must descend from the pinned plan revision")
    raw = git_bytes(root, "diff-tree", "-r", "--raw", "-z", "--no-renames", "--no-abbrev", base, candidate)
    parts = raw.rstrip(b"\0").split(b"\0") if raw else []
    if len(parts) % 2:
        raise HTTPException(422, "Could not inspect the candidate tree")
    if not parts or len(parts) > 2 * MAX_FILES:
        raise HTTPException(422, "Candidate must change between 1 and 12 files")
    changes = []
    for i in range(0, len(parts), 2):
        before_mode, after_mode, before_oid, after_oid, action = parts[i].decode("ascii").lstrip(":").split()
        try:
            path = parts[i + 1].decode("utf-8")
        except UnicodeError as exc:
            raise HTTPException(422, "Candidate path is not UTF-8") from exc
        if not re.fullmatch(r"[a-zA-Z0-9_. /-]{1,240}", path):
            raise HTTPException(422, "Candidate includes an unsupported path")
        change = {"path": path, "before_object": before_oid, "after_object": after_oid}
        if (not path.endswith(".py") or any(part.startswith(".") for part in path.split("/"))
                or after_mode != "100644" or (before_mode, action) not in {("000000", "A"), ("100644", "M")}):
            change.update(status="blocked", findings=["unsupported_change"])
        else:
            before = b"" if action == "A" else _read_blob(root, before_oid)
            after = _read_blob(root, after_oid)
            if before is None or after is None:
                change.update(status="blocked", findings=["source_too_large"])
            else:
                report = review_python_change(before, after)
                change.update(status=report["status"], findings=report["findings"])
        changes.append(change)
    manifest = {
        "format": "nexus.repository-review.v1", "policy": "python-syntax-delta.v1",
        "plan_id": plan_id, "repository": repository, "base_revision": base,
        "candidate_revision": candidate, "files": changes,
        "status": "passed" if all(item["status"] == "passed" for item in changes) else "blocked",
        "validation": "not_run", "delivery": "not_authorized",
        "scope": "Static Python policy only. No source was executed and no pull request was created.",
    }
    digest = hashlib.sha256(json.dumps(manifest, sort_keys=True, separators=(",", ":")).encode()).hexdigest()
    return {"manifest": manifest, "sha256": digest}
