import json
import os
import subprocess
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch

from fastapi.testclient import TestClient

from app import create_app


class RepositoryReviewTests(TestCase):
    def test_approved_plan_reviews_committed_python_without_running_it(self):
        root = Path(self.enterContext(TemporaryDirectory()))
        subprocess.run(["git", "init", "-q", "-b", "main", str(root)], check=True)

        def git(*args):
            return subprocess.check_output(["git", "-C", str(root), "-c", "user.name=Fixture",
                "-c", "user.email=test@example.invalid", "-c", "commit.gpgsign=false", *args],
                text=True).strip()

        source = root / "service.py"
        source.write_text("def result():\n    return 1\n", encoding="utf-8")
        git("add", "service.py")
        git("commit", "-qm", "base")
        base = git("rev-parse", "HEAD")
        auth = {"Authorization": "Bearer local-test-only"}
        with patch.dict(os.environ, {"NEXUS_REPOSITORIES": json.dumps({"fixture": str(root)})}), TestClient(
                create_app(root / "local.sqlite3", "local-test-only")) as api:
            req = api.post("/api/requests", headers=auth, json={
                "repository": "fixture", "kind": "bug", "title": "Service calculation result",
                "details": "Check a proposed Python change"}).json()
            plan = api.post("/api/requests/" + req["id"] + "/plan", headers=auth).json()
            endpoint = "/api/plans/" + plan["id"]
            url = endpoint + "/static-review"
            source.write_text("raise RuntimeError('never execute')\ndef result():\n    return 2\n", encoding="utf-8")
            git("add", "service.py")
            git("commit", "-qm", "benign candidate")
            candidate = git("rev-parse", "HEAD")
            body = {"candidate_revision": candidate}
            self.assertEqual(401, api.post(url, json=body).status_code)
            self.assertEqual(409, api.post(url, headers=auth, json=body).status_code)
            self.assertEqual(200, api.post(endpoint + "/decision", headers=auth,
                             json={"choice": "approve", "revision": base}).status_code)
            source.write_text("import socket\n", encoding="utf-8")  # ignored until committed
            run = api.post(url, headers=auth, json=body)
            self.assertEqual(200, run.status_code, run.text)
            self.assertNotIn("never execute", run.text)
            report = run.json()
            self.assertEqual(report, api.post(url, headers=auth, json=body).json())
            self.assertEqual(base, report["manifest"]["base_revision"])
            self.assertEqual("passed", report["manifest"]["status"])
            self.assertEqual("not_run", report["manifest"]["validation"])
            self.assertEqual("not_authorized", report["manifest"]["delivery"])
            self.assertEqual(409, api.post(url, headers=auth, json={"candidate_revision": base}).status_code)
            self.assertEqual(422, api.post(url, headers=auth, json={"candidate_revision": "HEAD"}).status_code)
            git("add", "service.py")
            git("commit", "-qm", "restricted import")
            blocked = api.post(url, headers=auth, json={"candidate_revision": git("rev-parse", "HEAD")}).json()
            self.assertEqual("blocked", blocked["manifest"]["status"])
            self.assertEqual(["restricted_import"], blocked["manifest"]["files"][0]["findings"])
            source.write_text("value = 3\n", encoding="utf-8")
            git("add", "service.py")
            git("commit", "-qm", "revised candidate")
            revised = {"candidate_revision": git("rev-parse", "HEAD")}
            self.assertEqual(200, api.post(url, headers=auth, json=revised).status_code)
            source.write_text("value = 4\n", encoding="utf-8")
            git("add", "service.py")
            git("commit", "-qm", "over the limit")
            extra = {"candidate_revision": git("rev-parse", "HEAD")}
            self.assertEqual(409, api.post(url, headers=auth, json=extra).status_code)
            self.assertEqual(report, api.post(url, headers=auth, json=body).json())
            with TestClient(create_app(root / "local.sqlite3", "local-test-only")) as reopened:
                history = reopened.get(url, headers=auth).json()
                self.assertEqual(0, history["remaining"])
                self.assertEqual([1, 2, 3], [a["attempt"] for a in history["attempts"]])
                self.assertEqual(["passed", "blocked", "passed"], [a["status"] for a in history["attempts"]])
                events = reopened.get(endpoint + "/events", headers=auth).text
                self.assertEqual(3, events.count("event: review.static_completed"))
                manifest = reopened.get(endpoint + "/evidence", headers=auth).json()["manifest"]
                self.assertEqual(history["attempts"], manifest["static_reviews"])
                self.assertNotIn("service.py", json.dumps(manifest))
            with patch.dict(os.environ, {"NEXUS_REPOSITORIES": "{}"}):
                self.assertEqual(404, api.post(url, headers=auth, json=body).status_code)
                self.assertEqual(404, api.get(url, headers=auth).status_code)
