import os
import sqlite3
from contextlib import closing
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch

from fastapi.testclient import TestClient

from app import create_app
from unittest.mock import Mock
from offline_candidates import SCENARIOS, encode
from demo_validation import sha


class OfflineCandidateTests(TestCase):
    def setUp(self):
        self.directory = self.enterContext(TemporaryDirectory())
        self.path = Path(self.directory) / "nexus.sqlite3"
        self.enterContext(patch.dict(os.environ, {"NEXUS_ENABLE_OFFLINE_DEMO": "1"}))
        self.auth = {"Authorization": "Bearer local-test-only"}
        self.base = "/api/demo/candidates"
        self.client = self.enterContext(TestClient(create_app(self.path, "local-test-only"),
                                                   client=("127.0.0.1", 1234)))

    def test_both_scenarios_require_exact_approval_then_prepare_local_handoff(self):
        for scenario in ("csv", "pagination"):
            with self.subTest(scenario=scenario):
                result = self.client.post(self.base, headers=self.auth, json={"scenario": scenario})
                self.assertEqual(201, result.status_code, result.text)
                candidate = result.json()
                manifest = candidate["manifest"]
                self.assertEqual(scenario, manifest["scenario"])
                self.assertIn("No Codex model", manifest["provenance"])
                self.assertTrue(manifest["validation"]["verified"])
                self.assertEqual("passed", manifest["defensive_review"]["status"])
                self.assertIn("@@", manifest["patch"])
                endpoint = self.base + "/" + candidate["id"]
                self.assertEqual(409, self.client.get(endpoint + "/handoff", headers=self.auth).status_code)
                decision = {"choice": "approve", "sha256": candidate["sha256"]}
                self.assertEqual(401, self.client.post(endpoint + "/decision", json=decision).status_code)
                self.assertEqual(409, self.client.post(endpoint + "/decision", headers=self.auth,
                                 json={**decision, "sha256": "0" * 64}).status_code)
                response = self.client.post(endpoint + "/decision", headers=self.auth, json=decision)
                self.assertEqual(200, response.status_code, response.text)
                again = self.client.post(endpoint + "/decision", headers=self.auth, json=decision)
                self.assertEqual(response.json(), again.json())
                self.assertEqual(409, self.client.post(endpoint + "/decision", headers=self.auth,
                                 json={**decision, "choice": "reject"}).status_code)
                with TestClient(create_app(self.path, "local-test-only"), client=("127.0.0.1", 1234)) as resumed:
                    result = resumed.get(endpoint + "/handoff", headers=self.auth)
                    self.assertEqual(200, result.status_code)
                    self.assertEqual("prepared_only", result.json()["delivery"])
                    self.assertEqual(candidate["sha256"], result.json()["candidate"]["sha256"])

    def test_reject_and_fail_closed(self):
        self.assertEqual(422, self.client.post(self.base, headers=self.auth,
                         json={"scenario": "csv", "command": "not allowed"}).status_code)
        with patch.dict(os.environ, {"NEXUS_ENABLE_OFFLINE_DEMO": "0"}):
            self.assertEqual(404, self.client.post(self.base, headers=self.auth, json={"scenario": "csv"}).status_code)
        with TestClient(create_app(self.path, "local-test-only"), client=("192.0.2.1", 1234)) as remote:
            self.assertEqual(403, remote.post(self.base, headers=self.auth, json={"scenario": "csv"}).status_code)
        candidate = self.client.post(self.base, headers=self.auth, json={"scenario": "csv"}).json()
        endpoint = self.base + "/" + candidate["id"]
        result = self.client.post(endpoint + "/decision", headers=self.auth,
                                  json={"sha256": candidate["sha256"], "choice": "reject"})
        self.assertEqual("reject", result.json()["decision"])
        self.assertEqual(409, self.client.get(endpoint + "/handoff", headers=self.auth).status_code)

    def test_blocked_candidate_does_not_run_validation(self):
        runner = Mock()
        filename, old, new, _, finding = SCENARIOS["csv"]
        with patch.dict(SCENARIOS, {"csv": (filename, old, new, runner, finding)}), patch(
                "offline_candidates.review_python_change",
                return_value={"status": "blocked", "findings": ["restricted_import"]}):
            denied = self.client.post(self.base, headers=self.auth, json={"scenario": "csv"})
        self.assertEqual(409, denied.status_code)
        runner.assert_not_called()

    def test_legacy_approval_does_not_authorize_handoff(self):
        manifest = encode({"format": "nexus.offline-candidate.v1"})
        with closing(sqlite3.connect(self.path)) as db, db:
            db.execute("INSERT INTO demo_candidates VALUES (?,?,?,?,?,?)",
                       ("legacy", manifest, sha(manifest.encode()), "now", "approve", "now"))
        self.assertEqual(409, self.client.get(self.base + "/legacy/handoff", headers=self.auth).status_code)
