import json
import os
import subprocess
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch

from fastapi.testclient import TestClient

from app import create_app


class WorkflowTests(TestCase):
    def test_plan_pins_revision_records_events_and_is_idempotent(self):
        with TemporaryDirectory() as folder:
            root = Path(folder)
            subprocess.run(["git", "init", "-q", "-b", "main", str(root)], check=True)
            (root / "README.md").write_text("fixture", encoding="utf8")
            (root / "export.py").write_text("raise RuntimeError('Must never execute')", encoding="utf8")
            (root / "test_export.py").write_text("# test location", encoding="utf8")
            subprocess.run(["git", "-C", str(root), "add", "README.md", "export.py", "test_export.py"], check=True)
            subprocess.run(["git", "-C", str(root), "-c", "user.name=Nexus Test", "-c", "user.email=fixture@example.invalid", "-c", "commit.gpgsign=false", "commit", "-qm", "fixture"], check=True)
            (root / "export_untracked.py").touch()
            auth = {"Authorization": "Bearer test-local-token"}
            with patch.dict(os.environ, {"NEXUS_REPOSITORIES": json.dumps({"fixture": folder})}), TestClient(create_app(root / "test.sqlite3", "test-local-token")) as client:
                draft = {"title":"Export format is wrong","details":"Reproduce with a synthetic report","repository":"fixture","kind":"bug"}
                request = client.post("/api/requests", json=draft, headers=auth).json()
                path = f"/api/requests/{request['id']}/plan?branch=main"
                self.assertEqual(client.post(path).status_code,401)
                result = client.post(path,headers=auth)
                self.assertEqual(result.status_code,201,result.text)
                plan = result.json()
                self.assertEqual(client.post(path,headers=auth).json(),plan)
                self.assertEqual(plan["status"],"awaiting_review")
                self.assertEqual(plan["report"]["repository"]["commit"],plan["revision"])
                self.assertIn("not established", plan["report"]["finding"])
                leads = plan["report"]["investigation"]
                self.assertEqual(leads["revision"], plan["revision"])
                self.assertEqual([lead["path"] for lead in leads["source_leads"]], ["export.py"])
                self.assertEqual([lead["path"] for lead in leads["test_leads"]], ["test_export.py"])
                self.assertEqual(leads["source_paths_examined"], 2)
                events = "/api/plans/" + plan["id"] + "/events"
                self.assertEqual(client.get(events).status_code,401)
                result = client.get(events,headers={**auth,"Last-Event-ID":"2"})
                self.assertIn("text/event-stream",result.headers["content-type"])
                self.assertIn("planning.completed",result.text)
                self.assertNotIn("investigation.inventory",result.text)
                event_data = json.loads(result.text.split("data: ", 1)[1].split("\n", 1)[0])
                self.assertEqual(event_data["workflow_id"], plan["id"])
                self.assertEqual(event_data["event_id"], f"{plan['id']}:3")
                self.assertEqual(event_data["sequence"], 3)
                self.assertEqual(event_data["type"], "investigation.leads")
                self.assertIn("timestamp", event_data)
                with patch.dict(os.environ,{"NEXUS_REPOSITORIES":"{}"}):
                    self.assertEqual(client.get(events,headers=auth).status_code,404)
