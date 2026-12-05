import hashlib
import json
import os
import sqlite3
from contextlib import closing
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch

from fastapi.testclient import TestClient

from app import create_app


class EvidenceTests(TestCase):
    def test_export_is_private_stable_and_captures_recorded_decision(self):
        with TemporaryDirectory() as folder:
            path = Path(folder) / "db.sqlite3"
            auth = {"Authorization": "Bearer evidence-fixture-token"}
            with patch.dict(os.environ, {"NEXUS_REPOSITORIES": json.dumps({"demo": folder})}), TestClient(create_app(path, "evidence-fixture-token")) as client:
                with closing(sqlite3.connect(path)) as db, db:
                    report = json.dumps({"finding": "Not established", "steps": ["Review evidence"], "request_title": "private-fixture title", "repository": {"entries": ["private-fixture file"]}})
                    db.execute("INSERT INTO engineering_plans VALUES (?,?,?,?,?,?)", ("selected", "request", "demo", "a"*40, "awaiting_review", report))
                    db.execute("INSERT INTO plan_events VALUES (?,?,?,?,?)", ("selected", 1, "planning.completed", "2026-12-05T00:00:00Z", "Plan recorded"))
                route = "/api/plans/selected/evidence"
                self.assertEqual(client.get(route).status_code, 401)
                first = client.get(route, headers=auth)
                self.assertEqual(first.status_code, 200, first.text)
                self.assertEqual(first.headers["cache-control"], "no-store")
                self.assertNotIn("private-fixture", first.text)
                self.assertEqual(first.json(), client.get(route, headers=auth).json())
                self.assertIsNone(first.json()["manifest"]["decision"])
                decided = client.post("/api/plans/selected/decision", headers=auth, json={"revision": "a"*40, "choice": "approve"})
                self.assertEqual(decided.status_code, 200)
                second = client.get(route, headers=auth).json()
                self.assertNotEqual(second["sha256"], first.json()["sha256"])
                canonical = json.dumps(second["manifest"], ensure_ascii=True, sort_keys=True, separators=(",", ":")).encode("utf-8")
                self.assertEqual(second["sha256"], hashlib.sha256(canonical).hexdigest())
                self.assertEqual(second["manifest"]["events"][-1]["kind"], "governance.plan_approved")
                self.assertEqual(second["manifest"]["decision"]["choice"], "approve")
                with patch.dict(os.environ, {"NEXUS_REPOSITORIES": "{}"}):
                    self.assertEqual(client.get(route, headers=auth).status_code, 404)
