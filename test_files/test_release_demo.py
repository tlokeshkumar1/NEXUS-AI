"""Check the bundled frontend mount and authenticated demo on one origin."""
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch

from fastapi.testclient import TestClient

from run_demo import demo_app


class ReleaseDemoTests(TestCase):
    def test_serves_frontend_without_shadowing_api(self):
        with TemporaryDirectory() as folder:
            root = Path(folder)
            dist = root / "dist"
            dist.mkdir()
            (dist / "index.html").write_text("<title>NEXUS fixture</title>", encoding="utf-8")
            db = root / "temporary.sqlite3"
            with patch.dict("os.environ", {
                "NEXUS_ENABLE_OFFLINE_DEMO": "1",
                "NEXUS_REPOSITORIES": "{}",
            }), TestClient(demo_app(dist, db, "test-token"), base_url="http://127.0.0.1", client=("127.0.0.1", 1234)) as client:
                self.assertEqual(client.get("/", headers={"Host": "unexpected.invalid"}).status_code, 400)
                self.assertIn("NEXUS fixture", client.get("/").text)
                self.assertEqual(client.get("/api/health").json()["status"], "healthy")
                self.assertEqual(client.get("/api/repositories").status_code, 401)
                headers = {"Authorization": "Bearer test-token"}
                self.assertEqual(client.get("/api/repositories", headers=headers).json(), {"aliases": []})
                self.assertEqual(client.post("/api/demo/csv-validation", headers=headers).status_code, 200)
            self.assertTrue(db.is_file())
