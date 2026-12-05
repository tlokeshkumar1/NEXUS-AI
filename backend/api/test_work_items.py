import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch

from fastapi.testclient import TestClient

from app import create_app


class EngineeringRequestTests(TestCase):
    def test_request_persists_and_removed_repository_hides_history(self):
        with TemporaryDirectory() as folder:
            path = Path(folder)
            headers = {"Authorization": "Bearer fixture-token"}
            data = dict(title="CSV delimiter is wrong", details="Semicolons are expected by the export consumer.", repository="fixture", kind="bug")
            with patch.dict(os.environ, {"NEXUS_REPOSITORIES": json.dumps({"fixture": folder})}):
                with TestClient(create_app(path / "db.sqlite3", "fixture-token")) as client:
                    self.assertEqual(client.post("/api/requests", json=data).status_code, 401)
                    self.assertEqual(client.post("/api/requests", headers=headers, json={**data, "repository": "missing"}).status_code, 404)
                    self.assertEqual(client.post("/api/requests", headers=headers, json={**data, "title": " "}).status_code, 422)
                    result = client.post("/api/requests", headers=headers, json=data)
                    self.assertEqual(result.status_code, 201, result.text)
                    stored = result.json()
                with TestClient(create_app(path / "db.sqlite3", "fixture-token")) as client:
                    self.assertEqual(client.get("/api/requests", headers=headers).json()["items"], [stored])
                    self.assertEqual(client.get("/api/requests?limit=5&offset=1", headers=headers).json()["items"], [])
                    with patch.dict(os.environ, {"NEXUS_REPOSITORIES": "{}"}):
                        self.assertEqual(client.get("/api/requests", headers=headers).json()["items"], [])
