"""Unit and HTTP integration tests for the v1.4 NetBox interactive sample bundle."""

from __future__ import annotations

import json
import threading
import unittest
from http.client import HTTPConnection
from http.server import ThreadingHTTPServer

from prisk.adapters.http_server import create_handler
from prisk.domain.config import (
    PRESET_BALANCED,
    PRESET_DAILY_REVIEW,
    PRESET_FRAMEWORK_UPGRADE,
    PRESET_LEGACY_BASELINE,
    PRESET_SECURITY_FOCUS,
)
from prisk.paths import netbox_samples_path
from prisk.services.sample_service import SampleBundleData


class SampleBundleServiceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.bundle_path = netbox_samples_path()
        assert cls.bundle_path.is_file(), f"Missing sample bundle: {cls.bundle_path}"
        cls.data = SampleBundleData(cls.bundle_path)

    def test_netbox_bundle_contains_48_real_prs_with_calibrated_scores_and_hunks(self) -> None:
        dataset = self.data.dataset()
        self.assertEqual(dataset["sample_source"], "netbox-v1.4")
        self.assertEqual(dataset["default_preset"], PRESET_BALANCED)
        self.assertEqual(dataset["counts"]["records"], 48)
        self.assertEqual(dataset["counts"]["analyzable"], 48)
        self.assertEqual(dataset["counts"]["levels"], {"high": 6, "medium": 3, "low": 39})
        self.assertEqual(dataset["counts"]["gatekeeper_lift_prs"], 6)
        self.assertEqual(dataset["counts"]["cohorts"], {"netbox_random": 36, "netbox_targeted": 12})
        self.assertEqual(dataset["default_pr_number"], 9615)

        # PRs are ordered High -> Medium -> Low, then score desc
        first = dataset["prs"][0]
        self.assertEqual(first["pr_number"], 9615)
        self.assertEqual(first["risk_level"], "high")
        self.assertTrue(first["gatekeeper_lift"])
        self.assertGreaterEqual(first["score"], 25)

        # Detailed report includes real diff hunks, three-state outcomes, and calibrated snapshot
        report = self.data.analyze(9615)
        self.assertEqual(report["schema_version"], "stage07.report.v2")
        self.assertEqual(report["rule_outcome_availability"], "recorded")
        self.assertEqual(len(report["rule_outcomes"]), 23)
        self.assertEqual(report["config_snapshot"]["preset"], PRESET_BALANCED)
        self.assertTrue(any(f["hunks"] for f in report["files"]), "Expected non-empty diff hunks for PR #9615")
        self.assertTrue(report["score_basis"]["gatekeeper_lift"])

    def test_tier2_preset_switch_and_enabling_governed_rule_work_live(self) -> None:
        bal = self.data.analyze(9615)
        self.assertEqual(bal["snapshot_meta"]["rerun_tier"], "stage07_rescore_only")
        self.assertNotIn(
            "code.global_mutable_state",
            {f["rule_id"] for f in bal["findings"]},
        )

        # Switching to framework_upgrade changes config_digest and rescores instantly
        fw = self.data.analyze(9615, {"preset": PRESET_FRAMEWORK_UPGRADE})
        self.assertEqual(fw["snapshot_meta"]["rerun_tier"], "stage07_rescore_only")
        self.assertEqual(fw["config_snapshot"]["preset"], PRESET_FRAMEWORK_UPGRADE)
        self.assertNotEqual(fw["config_snapshot"]["config_digest"], bal["config_snapshot"]["config_digest"])

        # Switching to legacy_baseline enables all 29 rules including the 5 historical baseline rules
        leg = self.data.analyze(9615, {"preset": PRESET_LEGACY_BASELINE})
        self.assertEqual(len(leg["rule_outcomes"]), 29)
        self.assertEqual(leg["config_snapshot"]["preset"], PRESET_LEGACY_BASELINE)

        # Manually enabling governed high-noise rule code.global_mutable_state surfaces its hits
        custom_enabled = list(bal["config_snapshot"]["enabled_rules"]) + ["code.global_mutable_state"]
        with_gms = self.data.analyze(9615, {
            "preset": PRESET_BALANCED,
            "enabled_rules": custom_enabled,
            "rule_weights": {"code.global_mutable_state": 2},
        })
        self.assertIn(
            "code.global_mutable_state",
            {f["rule_id"] for f in with_gms["findings"]},
        )

    def test_tier1_threshold_rerun_updates_deep_control_flow(self) -> None:
        # Lowering max_depth from 4 to 2 triggers Tier 1 rules rerun on embedded threshold_stage04
        default_report = self.data.analyze(9615)
        self.assertEqual(default_report["snapshot_meta"]["rerun_tier"], "stage07_rescore_only")

        strict_report = self.data.analyze(9615, {
            "preset": PRESET_DAILY_REVIEW,
            "rule_thresholds": {"code.deep_control_flow": {"max_depth": 2}},
        })
        self.assertEqual(strict_report["snapshot_meta"]["rerun_tier"], "stage05_rules_rerun")
        self.assertFalse(strict_report["snapshot_meta"]["rules_reused"])
        default_cf = [f for f in default_report["findings"] if f["rule_id"] == "code.deep_control_flow"]
        strict_cf = [f for f in strict_report["findings"] if f["rule_id"] == "code.deep_control_flow"]
        self.assertGreaterEqual(len(strict_cf), len(default_cf))


class SampleBundleHttpTests(unittest.TestCase):
    def setUp(self) -> None:
        self.data = SampleBundleData(netbox_samples_path())
        self.server = ThreadingHTTPServer(("127.0.0.1", 0), create_handler(self.data))
        self.thread = threading.Thread(target=self.server.serve_forever, daemon=True)
        self.thread.start()
        self.conn = HTTPConnection("127.0.0.1", self.server.server_port)

    def tearDown(self) -> None:
        self.conn.close()
        self.server.shutdown()
        self.server.server_close()
        self.thread.join(timeout=2)

    def _req(self, method: str, path: str, body: dict | None = None) -> tuple[int, dict]:
        payload = json.dumps(body).encode("utf-8") if body is not None else None
        headers = {"Content-Type": "application/json"} if payload is not None else {}
        self.conn.request(method, path, body=payload, headers=headers)
        resp = self.conn.getresponse()
        return resp.status, json.loads(resp.read())

    def test_dataset_preset_query_and_pr_endpoints(self) -> None:
        status, ds = self._req("GET", "/api/dataset")
        self.assertEqual(status, 200)
        self.assertEqual(ds["counts"]["analyzable"], 48)
        self.assertEqual(ds["default_preset"], PRESET_BALANCED)

        status, ds_sec = self._req("GET", f"/api/dataset?preset={PRESET_SECURITY_FOCUS}")
        self.assertEqual(status, 200)
        self.assertEqual(ds_sec["default_preset"], PRESET_SECURITY_FOCUS)
        self.assertEqual(ds_sec["counts"]["analyzable"], 48)

        status, bad = self._req("GET", "/api/dataset?preset=not_a_preset")
        self.assertEqual(status, 400)
        self.assertIn("error", bad)

        status, pr = self._req("GET", "/api/pr/9615")
        self.assertEqual(status, 200)
        self.assertEqual(pr["pr_number"], 9615)
        self.assertTrue(any(f["hunks"] for f in pr["files"]))

        status, missing = self._req("GET", "/api/pr/999999")
        self.assertEqual(status, 404)
        self.assertIn("error", missing)

        status, rescored = self._req("POST", "/api/analyze", {
            "pr_number": 9615,
            "config": {"preset": PRESET_FRAMEWORK_UPGRADE},
        })
        self.assertEqual(status, 200)
        self.assertEqual(rescored["config_snapshot"]["preset"], PRESET_FRAMEWORK_UPGRADE)


if __name__ == "__main__":
    unittest.main()
