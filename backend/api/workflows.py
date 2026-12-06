"""Persist the evidence and review state of a deterministic local plan."""
import hashlib
import json
import sqlite3
from contextlib import closing
from datetime import datetime, timezone
from pathlib import Path
from uuid import uuid4

from fastapi import HTTPException
from pydantic import BaseModel, ConfigDict, Field
from typing import Literal

from repositories import allowed_repositories, inspect_revision, inventory


RUNNERS = {
    "bug": ["Document expected versus observed behavior.", "Define a failing regression test for the confirmed behavior.", "Propose the smallest change for human review."],
    "incident": ["Confirm impact and collect redacted evidence.", "List hypotheses and record how each could be distinguished.", "Propose remediation and a rollback plan for review."],
    "feature": ["Confirm the required behavior and exclusions.", "Write measurable acceptance criteria.", "Identify affected interfaces before proposing a change."],
    "performance": ["Agree on a baseline metric and workload.", "Measure the baseline on an isolated fixture.", "Review changes against the same workload and acceptance threshold."],
    "defensive-review": ["Confirm the files in review scope.", "Review existing controls without running exploit tests.", "Record defensive remediation and missing evidence for review."],
}


class PlanDecision(BaseModel):
    model_config = ConfigDict(extra="forbid")
    revision: str = Field(pattern=r"^(?:[a-f0-9]{40}|[a-f0-9]{64})$")
    choice: Literal["approve", "reject"]


def init_workflows(db: sqlite3.Connection) -> None:
    db.execute("""CREATE TABLE IF NOT EXISTS engineering_plans (
        id TEXT PRIMARY KEY, request_id TEXT NOT NULL, repo TEXT NOT NULL,
        revision TEXT NOT NULL, status TEXT NOT NULL, report TEXT NOT NULL,
        UNIQUE(request_id, revision))""")
    db.execute("""CREATE TABLE IF NOT EXISTS plan_events (
        plan_id TEXT NOT NULL, sequence INTEGER NOT NULL, kind TEXT NOT NULL,
        at TEXT NOT NULL, message TEXT NOT NULL, PRIMARY KEY(plan_id, sequence))""")


    db.execute("""CREATE TABLE IF NOT EXISTS plan_decisions (
        plan_id TEXT PRIMARY KEY, revision TEXT NOT NULL, choice TEXT NOT NULL,
        decided_at TEXT NOT NULL, actor TEXT NOT NULL)""")


def create_plan(path: Path, request_id: str, branch: str | None) -> dict:
    with closing(sqlite3.connect(path)) as db:
        db.row_factory = sqlite3.Row
        row = db.execute("SELECT * FROM engineering_requests WHERE id=?", (request_id,)).fetchone()
    if not row or row["repository"] not in allowed_repositories():
        raise HTTPException(404, "Engineering request not found")
    report = inventory(row["repository"], branch)
    # Replays return previously recorded plans even if a later scan cannot run.
    with closing(sqlite3.connect(path)) as db:
        prior = db.execute("SELECT id FROM engineering_plans WHERE request_id=? AND revision=?",
                           (request_id, report["commit"])).fetchone()
    if prior:
        return get_plan(path, prior[0])
    investigation = inspect_revision(row["repository"], report["commit"], row["title"], row["details"])
    result = {"mode": "deterministic local plan", "finding": "Root cause is not established by repository inventory.",
              "repository": report, "investigation": investigation, "steps": RUNNERS[row["kind"]], "request_title": row["title"]}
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
                ("investigation.leads", "Recorded ranked source and test paths at the pinned revision; no source was executed."),
                ("planning.completed", "Saved a category-based plan for human review. No project code was executed."),
            ]
            db.executemany("INSERT INTO plan_events VALUES (?,?,?,?,?)",
                           [(plan_id, i, kind, now, message) for i, (kind, message) in enumerate(events, 1)])
    return get_plan(path, plan_id)


def get_plan(path: Path, plan_id: str) -> dict:
    with closing(sqlite3.connect(path)) as db:
        row = db.execute("""SELECT p.request_id,p.repo,p.revision,p.status,p.report,
            d.choice,d.decided_at,d.actor FROM engineering_plans p
            LEFT JOIN plan_decisions d ON d.plan_id=p.id WHERE p.id=?""", (plan_id,)).fetchone()
    if not row or row[1] not in allowed_repositories():
        raise HTTPException(404, "Engineering plan not found")
    return {"id": plan_id, "request_id": row[0], "revision": row[2], "status": row[3], "report": json.loads(row[4]),
            "decision": {"choice": row[5], "at": row[6], "actor": row[7]} if row[5] else None}


def plan_event_stream(path: Path, plan_id: str, after: int):
    get_plan(path, plan_id)
    with closing(sqlite3.connect(path)) as db:
        rows = db.execute("SELECT sequence,kind,at,message FROM plan_events WHERE plan_id=? AND sequence>? ORDER BY sequence",
                          (plan_id, after)).fetchall()
    return [f"id: {n}\nevent: {kind}\ndata: " + json.dumps({"event_id": f"{plan_id}:{n}",
            "workflow_id": plan_id, "sequence": n, "type": kind, "timestamp": at,
            "payload": {"message": message}, "at": at, "message": message}) + "\n\n"
            for n, kind, at, message in rows]


def decide_plan(path: Path, plan_id: str, choice: PlanDecision) -> dict:
    aliases = allowed_repositories()
    status = "plan_approved" if choice.choice == "approve" else "plan_rejected"
    with closing(sqlite3.connect(path)) as db, db:
        db.execute("BEGIN IMMEDIATE")
        row = db.execute("SELECT repo,revision,status FROM engineering_plans WHERE id=?", (plan_id,)).fetchone()
        if not row or row[0] not in aliases:
            raise HTTPException(404, "Engineering plan not found")
        if row[1] != choice.revision:
            raise HTTPException(409, "Decision does not match this plan revision")
        if row[2] != status:
            if row[2] != "awaiting_review":
                raise HTTPException(409, "A decision has already been recorded for this plan")
            now = datetime.now(timezone.utc).isoformat()
            actor = "local-operator"
            db.execute("INSERT INTO plan_decisions VALUES (?,?,?,?,?)",
                       (plan_id, choice.revision, choice.choice, now, actor))
            db.execute("UPDATE engineering_plans SET status=? WHERE id=?", (status, plan_id))
            db.execute("""INSERT INTO plan_events (plan_id,sequence,kind,at,message)
                SELECT ?, COALESCE(MAX(sequence),0)+1, ?, ?, ? FROM plan_events WHERE plan_id=?""",
                (plan_id, "governance." + status, now,
                 "Human plan decision recorded; no code execution or delivery occurred.", plan_id))
    return get_plan(path, plan_id)


def export_plan_evidence(path: Path, plan_id: str) -> dict:
    """Export one consistent, deliberately small snapshot of recorded evidence."""
    with closing(sqlite3.connect(path)) as db, db:
        db.execute("BEGIN")
        row = db.execute("""SELECT p.repo,p.revision,p.status,p.report,d.choice,d.decided_at,d.actor
            FROM engineering_plans p LEFT JOIN plan_decisions d ON d.plan_id=p.id
            WHERE p.id=?""", (plan_id,)).fetchone()
        if not row or row[0] not in allowed_repositories():
            raise HTTPException(404, "Engineering plan not found")
        events = db.execute("""SELECT sequence,kind,at,message FROM plan_events
            WHERE plan_id=? ORDER BY sequence""", (plan_id,)).fetchall()
        reviews = db.execute("""SELECT revision,ordinal,recorded_at,evidence FROM repository_review_attempts
            WHERE plan_id=? ORDER BY ordinal""", (plan_id,)).fetchall()
    report = json.loads(row[3])
    manifest = {
        "format": "nexus.plan-evidence.v1",
        "plan_id": plan_id, "repository": row[0], "revision": row[1], "status": row[2],
        "mode": report.get("mode"), "finding": report.get("finding"),
        "steps": report.get("steps", []),
        "decision": {"choice": row[4], "at": row[5], "actor": row[6]} if row[4] else None,
        "events": [{"sequence": n, "kind": kind, "at": at, "message": message} for n, kind, at, message in events],
        "static_reviews": [{"candidate_revision": rev, "attempt": n, "recorded_at": at,
                            "status": (review := json.loads(evidence))["manifest"]["status"],
                            "sha256": review["sha256"]} for rev, n, at, evidence in reviews],
        "scope": "Plan and static review evidence only: no code edit, model execution, test result, or delivery is attested.",
    }
    encoded = json.dumps(manifest, sort_keys=True, separators=(",", ":"), ensure_ascii=True).encode("utf-8")
    return {"manifest": manifest, "sha256": hashlib.sha256(encoded).hexdigest()}
