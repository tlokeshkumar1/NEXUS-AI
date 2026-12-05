"""Persist the evidence and review state of a deterministic local plan."""
import json
import sqlite3
from contextlib import closing
from datetime import datetime, timezone
from pathlib import Path
from uuid import uuid4

from fastapi import HTTPException

from repositories import allowed_repositories, inventory


RUNNERS = {
    "bug": ["Document expected versus observed behavior.", "Define a failing regression test for the confirmed behavior.", "Propose the smallest change for human review."],
    "incident": ["Confirm impact and collect redacted evidence.", "List hypotheses and record how each could be distinguished.", "Propose remediation and a rollback plan for review."],
    "feature": ["Confirm the required behavior and exclusions.", "Write measurable acceptance criteria.", "Identify affected interfaces before proposing a change."],
    "performance": ["Agree on a baseline metric and workload.", "Measure the baseline on an isolated fixture.", "Review changes against the same workload and acceptance threshold."],
    "defensive-review": ["Confirm the files in review scope.", "Review existing controls without running exploit tests.", "Record defensive remediation and missing evidence for review."],
}


def init_workflows(db: sqlite3.Connection) -> None:
    db.execute("""CREATE TABLE IF NOT EXISTS engineering_plans (
        id TEXT PRIMARY KEY, request_id TEXT NOT NULL, repo TEXT NOT NULL,
        revision TEXT NOT NULL, status TEXT NOT NULL, report TEXT NOT NULL,
        UNIQUE(request_id, revision))""")
    db.execute("""CREATE TABLE IF NOT EXISTS plan_events (
        plan_id TEXT NOT NULL, sequence INTEGER NOT NULL, kind TEXT NOT NULL,
        at TEXT NOT NULL, message TEXT NOT NULL, PRIMARY KEY(plan_id, sequence))""")


def create_plan(path: Path, request_id: str, branch: str | None) -> dict:
    with closing(sqlite3.connect(path)) as db:
        db.row_factory = sqlite3.Row
        row = db.execute("SELECT * FROM engineering_requests WHERE id=?", (request_id,)).fetchone()
    if not row or row["repository"] not in allowed_repositories():
        raise HTTPException(404, "Engineering request not found")
    report = inventory(row["repository"], branch)
    result = {"mode": "deterministic local plan", "finding": "Root cause is not established by repository inventory.",
              "repository": report, "steps": RUNNERS[row["kind"]], "request_title": row["title"]}
    plan_id = str(uuid4())
    with closing(sqlite3.connect(path)) as db, db:
        db.execute("BEGIN IMMEDIATE")
        prior = db.execute("SELECT id FROM engineering_plans WHERE request_id=? AND revision=?",
                           (request_id, report["commit"])).fetchone()
        if prior:
            plan_id = prior[0]
        else:
            db.execute("INSERT INTO engineering_plans VALUES (?,?,?,?,?,?)",
                       (plan_id, request_id, row["repository"], report["commit"], "awaiting_review", json.dumps(result)))
            now = datetime.now(timezone.utc).isoformat()
            events = [
                ("supervisor.accepted", "Selected an authorized engineering request."),
                ("investigation.inventory", "Read repository metadata at the pinned Git commit; no root cause inferred."),
                ("planning.completed", "Saved a category-based plan for human review. No project code was executed."),
            ]
            db.executemany("INSERT INTO plan_events VALUES (?,?,?,?,?)",
                           [(plan_id, i, kind, now, message) for i, (kind, message) in enumerate(events, 1)])
    return get_plan(path, plan_id)


def get_plan(path: Path, plan_id: str) -> dict:
    with closing(sqlite3.connect(path)) as db:
        row = db.execute("SELECT request_id,repo,revision,status,report FROM engineering_plans WHERE id=?", (plan_id,)).fetchone()
    if not row or row[1] not in allowed_repositories():
        raise HTTPException(404, "Engineering plan not found")
    return {"id": plan_id, "request_id": row[0], "revision": row[2], "status": row[3], "report": json.loads(row[4])}


def plan_event_stream(path: Path, plan_id: str, after: int):
    get_plan(path, plan_id)
    with closing(sqlite3.connect(path)) as db:
        rows = db.execute("SELECT sequence,kind,at,message FROM plan_events WHERE plan_id=? AND sequence>? ORDER BY sequence",
                          (plan_id, after)).fetchall()
    return [f"id: {n}\nevent: {kind}\ndata: " + json.dumps({"at": at, "message": message}) + "\n\n"
            for n, kind, at, message in rows]
