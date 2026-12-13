"""Unit tests for the purified 48-PR NetBox interactive sample bundle service."""

from __future__ import annotations

import unittest

from prisk.domain.scoring import (
    PRESET_BALANCED,
    PRESET_DAILY_REVIEW,
    PRESET_RELEASE_MIGRATION,
    PRESET_SECURITY_FOCUS,
)
from prisk.paths import netbox_samples_path
from prisk.services.sample_service import (
    SAMPLE_DATASET_SCHEMA_VERSION,
    SAMPLE_REPORT_SCHEMA_VERSION,
    SampleBundleData,
)


class SampleBundleServiceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.bundle_path = netbox_samples_path()
        assert cls.bundle_path.is_file(), f"Missing sample bundle: {cls.bundle_path}"
        cls.data = SampleBundleData(cls.bundle_path)

    def test_netbox_bundle_contains_48_real_prs_with_36_rule_catalog(self) -> None:
        dataset = self.data.dataset()
        self.assertEqual(dataset["schema_version"], SAMPLE_DATASET_SCHEMA_VERSION)
        self.assertEqual(dataset["default_preset"], PRESET_BALANCED)
        self.assertEqual(len(dataset["rules"]), 36)
        self.assertEqual(dataset["counts"]["records"], 48)
        self.assertEqual(dataset["counts"]["analyzable"], 48)
        self.assertEqual(dataset["counts"]["levels"], {"high": 6, "medium": 6, "low": 36})
        self.assertEqual(dataset["counts"]["gatekeeper_lift_prs"], 6)
        self.assertEqual(dataset["counts"]["cohorts"], {"netbox_random": 36, "netbox_targeted": 12})
        self.assertEqual(dataset["default_pr_number"], 9615)

        report = self.data.analyze(9615)
        self.assertEqual(report["schema_version"], SAMPLE_REPORT_SCHEMA_VERSION)
        self.assertEqual(report["rule_outcome_availability"], "recorded")
        self.assertEqual(len(report["rule_outcomes"]), 24)
        self.assertGreaterEqual(report["score"], 80)
        self.assertEqual(report["config_snapshot"]["preset"], PRESET_BALANCED)
        self.assertTrue(any(f["hunks"] for f in report["files"]))
        self.assertTrue(report["score_basis"]["gatekeeper_lift"])

    def test_tier2_preset_switch_and_toggling_rule_work_live(self) -> None:
        bal = self.data.analyze(9615)
        self.assertEqual(bal["snapshot_meta"]["rerun_tier"], "rescore_only")
        self.assertIn("code.global_mutable_state", {f["rule_id"] for f in bal["findings"]})

        rel = self.data.analyze(9615, {"preset": PRESET_RELEASE_MIGRATION})
        self.assertEqual(rel["snapshot_meta"]["rerun_tier"], "rescore_only")
        self.assertEqual(rel["config_snapshot"]["preset"], PRESET_RELEASE_MIGRATION)
        self.assertEqual(rel["config_snapshot"]["enabled_rule_count"], 16)
        self.assertNotEqual(rel["config_snapshot"]["config_digest"], bal["config_snapshot"]["config_digest"])
        self.assertNotIn("code.global_mutable_state", {f["rule_id"] for f in rel["findings"]})

        sec = self.data.analyze(9615, {"preset": PRESET_SECURITY_FOCUS})
        self.assertEqual(sec["config_snapshot"]["enabled_rule_count"], 18)
        self.assertNotEqual(sec["score"], bal["score"])

        without_gms_enabled = [
            rid for rid in bal["config_snapshot"]["enabled_rules"] if rid != "code.global_mutable_state"
        ]
        without_gms = self.data.analyze(
            9615,
            {
                "preset": PRESET_BALANCED,
                "enabled_rules": without_gms_enabled,
            },
        )
        self.assertEqual(len(without_gms["rule_outcomes"]), 23)
        self.assertNotIn("code.global_mutable_state", {f["rule_id"] for f in without_gms["findings"]})

    def test_tier1_threshold_rerun_updates_deep_control_flow(self) -> None:
        default_report = self.data.analyze(9615)
        self.assertEqual(default_report["snapshot_meta"]["rerun_tier"], "rescore_only")

        strict_report = self.data.analyze(
            9615,
            {
                "preset": PRESET_DAILY_REVIEW,
                "rule_thresholds": {"code.deep_control_flow": {"max_depth": 2}},
            },
        )
        self.assertEqual(strict_report["snapshot_meta"]["rerun_tier"], "rules_rerun")
        self.assertFalse(strict_report["snapshot_meta"]["rules_reused"])
        default_cf = [f for f in default_report["findings"] if f["rule_id"] == "code.deep_control_flow"]
        strict_cf = [f for f in strict_report["findings"] if f["rule_id"] == "code.deep_control_flow"]
        self.assertGreaterEqual(len(strict_cf), len(default_cf))


if __name__ == "__main__":
    unittest.main()
