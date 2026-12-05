"""Persist operator-entered engineering requests without executing their contents."""
import sqlite3
from contextlib import closing
from datetime import datetime, timezone
from pathlib import Path
from typing import Literal
from uuid import uuid4

from pydantic import BaseModel, ConfigDict, Field

from repositories import allowed_repositories


class RequestDraft(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid")
    title: str = Field(min_length=3, max_length=140)
    details: str = Field(min_length=8, max_length=5000)
    repository: str = Field(pattern=r"^[a-z0-9_-]{1,40}$")
    kind: Literal["incident", "bug", "feature", "performance", "defensive-review"]
    priority: Literal["low", "normal", "high", "urgent"] = "normal"


def init_requests(db: sqlite3.Connection) -> None:
    db.execute("""
        CREATE TABLE IF NOT EXISTS engineering_requests (
            id TEXT PRIMARY KEY, title TEXT NOT NULL, details TEXT NOT NULL,
            repository TEXT NOT NULL, kind TEXT NOT NULL, priority TEXT NOT NULL,
            created_at TEXT NOT NULL
        )
    """)


def save_request(path: Path, draft: RequestDraft) -> dict:
    entry = {"id": str(uuid4()), **draft.model_dump(), "created_at": datetime.now(timezone.utc).isoformat()}
    with closing(sqlite3.connect(path)) as db, db:
        db.execute("""INSERT INTO engineering_requests
            (id,title,details,repository,kind,priority,created_at)
            VALUES (:id,:title,:details,:repository,:kind,:priority,:created_at)""", entry)
    return entry


def list_requests(path: Path, limit: int, offset: int) -> list[dict]:
    aliases = sorted(allowed_repositories())
    if not aliases:
        return []
    placeholders = ",".join("?" for _ in aliases)
    with closing(sqlite3.connect(path)) as db:
        db.row_factory = sqlite3.Row
        rows = db.execute(f"""SELECT * FROM engineering_requests WHERE repository IN ({placeholders})
            ORDER BY created_at DESC, id DESC LIMIT ? OFFSET ?""", (*aliases, limit, offset))
        return [dict(row) for row in rows]
