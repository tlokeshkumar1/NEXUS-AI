from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase

from fastapi.testclient import TestClient

from app import create_app


class FoundationTests(TestCase):
    def test_health_and_schema_are_persistent(self):
        with TemporaryDirectory() as directory:
            path = Path(directory) / "test.sqlite3"
            for _ in range(2):
                with TestClient(create_app(path, "")) as api:
                    self.assertEqual(api.get("/api/health").json()["schema_version"], 3)
            self.assertTrue(path.is_file())

    def test_authorization_fails_closed(self):
        with TemporaryDirectory() as directory:
            path = Path(directory) / "test.sqlite3"
            with TestClient(create_app(path, "")) as api:
                self.assertEqual(api.get("/api/session").status_code, 503)
            with TestClient(create_app(path, "fixture-operator-token")) as api:
                self.assertEqual(api.get("/api/session").status_code, 401)
                self.assertEqual(api.get("/api/session", headers={"Authorization": "Bearer no"}).status_code, 401)
                result = api.get("/api/session", headers={"Authorization": "Bearer fixture-operator-token"})
                self.assertEqual(result.status_code, 200)
                self.assertEqual(result.json()["role"], "operator")
