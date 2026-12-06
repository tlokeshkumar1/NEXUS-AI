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


class PlanGovernanceTests(TestCase):
    def test_decision_is_authenticated_revision_bound_audited_and_idempotent(self):
        with TemporaryDirectory() as folder:
            path = Path(folder) / "local.sqlite3"
            revision = "a" * 40
            auth = {"Authorization": "Bearer fixture-token"}
            with patch.dict(os.environ, {"NEXUS_REPOSITORIES": json.dumps({"demo": folder})}), TestClient(create_app(path, "fixture-token")) as client:
                with closing(sqlite3.connect(path)) as db, db:
                    for plan_id in ("selected", "second"):
                        db.execute("INSERT INTO engineering_plans VALUES (?,?,?,?,?,?)",
                                   (plan_id, plan_id, "demo", revision, "awaiting_review", "{}"))
                decide = "/api/plans/selected/decision"
                data = {"revision": revision, "choice": "approve"}
                self.assertEqual(client.post(decide, json=data).status_code, 401)
                self.assertEqual(client.post(decide, headers=auth, json={**data, "revision": "b" * 40}).status_code, 409)
                approved = client.post(decide, headers=auth, json=data)
                self.assertEqual(approved.status_code, 200, approved.text)
                self.assertEqual(approved.json()["status"], "plan_approved")
                self.assertEqual(approved.json(), client.post(decide, headers=auth, json=data).json())
                self.assertEqual(client.post(decide, headers=auth, json={**data, "choice": "reject"}).status_code, 409)
                stream = client.get("/api/plans/selected/events", headers=auth).text
                self.assertEqual(stream.count("event: governance.plan_approved"), 1)
                rejection = client.post("/api/plans/second/decision", headers=auth, json={**data, "choice": "reject"})
                self.assertEqual(rejection.json()["status"], "plan_rejected")
                with patch.dict(os.environ, {"NEXUS_REPOSITORIES": "{}"}):
                    self.assertEqual(client.post(decide, headers=auth, json=data).status_code, 404)
