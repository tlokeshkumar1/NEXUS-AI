import os
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch

from fastapi.testclient import TestClient

from app import create_app


class OfflineDemoApiTests(TestCase):
    def test_demo_requires_opt_in_operator_and_loopback(self):
        auth = {"Authorization": "Bearer safe-fixture-token"}
        route = "/api/demo/csv-validation"
        with TemporaryDirectory() as directory, patch.dict(os.environ, {"NEXUS_ENABLE_OFFLINE_DEMO": "0"}):
            app = create_app(Path(directory) / "demo.sqlite3", "safe-fixture-token")
            with TestClient(app, client=("127.0.0.1", 55000)) as client:
                self.assertFalse(client.get("/api/demo", headers=auth).json()["enabled"])
                self.assertEqual(client.post(route, headers=auth).status_code, 404)
                with patch.dict(os.environ, {"NEXUS_ENABLE_OFFLINE_DEMO": "1"}):
                    self.assertEqual(client.post(route).status_code, 401)
                    self.assertTrue(client.get("/api/demo", headers=auth).json()["enabled"])
                    result = client.post(route, headers=auth).json()
                    self.assertTrue(result["verified"])
                    self.assertIn("no Codex output", result["mode"])
                    self.assertEqual(len(result["baseline"]["failures"]), 1)
                    self.assertEqual(result["reference_fix"]["failures"], [])
                    with TestClient(app, client=("192.0.2.1", 55000)) as remote:
                        self.assertEqual(remote.post(route, headers=auth).status_code, 403)
