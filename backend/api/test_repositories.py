import json
import os
import subprocess
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch

from fastapi.testclient import TestClient

from app import create_app


class RepositoryTests(TestCase):
    def test_reads_committed_tree_only_and_enforces_allowlist(self):
        with TemporaryDirectory() as folder:
            root = Path(folder)
            subprocess.run(["git", "init", "-q", "-b", "main", str(root)], check=True)
            (root / "package.json").write_text("{}", encoding="utf-8")
            subprocess.run(["git", "-C", str(root), "add", "package.json"], check=True)
            subprocess.run(["git", "-C", str(root), "-c", "user.name=Nexus Test", "-c", "user.email=fixture@example.invalid", "-c", "commit.gpgsign=false", "commit", "-qm", "fixture"], check=True)
            (root / "uncommitted.txt").touch()
            with patch.dict(os.environ, {"NEXUS_REPOSITORIES": json.dumps({"fixture": folder})}), TestClient(create_app(root / "test.sqlite3", "test-local-token")) as client:
                self.assertEqual(client.get("/api/repositories").status_code, 401)
                headers = {"Authorization": "Bearer test-local-token"}
                self.assertEqual(client.get("/api/repositories", headers=headers).json()["aliases"], ["fixture"])
                result = client.get("/api/repositories/fixture?branch=main", headers=headers)
                self.assertEqual(result.status_code, 200, result.text)
                self.assertEqual(result.json()["entries"], ["package.json"])
                self.assertEqual(result.json()["detected"], ["JavaScript / TypeScript"])
                self.assertEqual(client.get("/api/repositories/fixture?branch=--help", headers=headers).status_code, 404)
                self.assertEqual(client.get("/api/repositories/unknown", headers=headers).status_code, 404)
                self.assertIn("uncommitted.txt", [item.name for item in root.iterdir()])
