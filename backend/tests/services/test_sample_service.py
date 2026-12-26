"""Unit tests for the curated 36-PR multi-repo DRF interactive sample bundle service."""

from __future__ import annotations

import unittest

from prisk.domain.scoring import (
    PRESET_BALANCED,
    PRESET_DAILY_REVIEW,
    PRESET_RELEASE_MIGRATION,
    PRESET_SECURITY_FOCUS,
)
from prisk.paths import default_samples_path, netbox_samples_path
from prisk.services.sample_service import (
    SAMPLE_DATASET_SCHEMA_VERSION,
    SAMPLE_REPORT_SCHEMA_VERSION,
    SampleBundleData,
)


class SampleBundleServiceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.bundle_path = default_samples_path()
        assert cls.bundle_path.is_file(), f"Missing sample bundle: {cls.bundle_path}"
        cls.data = SampleBundleData(cls.bundle_path)

    def test_drf_multi_repo_bundle_contains_36_real_prs_with_full_36_rules(self) -> None:
        self.assertEqual(netbox_samples_path(), default_samples_path())
        dataset = self.data.dataset()
        self.assertEqual(dataset["schema_version"], SAMPLE_DATASET_SCHEMA_VERSION)
        self.assertEqual(dataset["sample_source"], "drf-multi-repo-v2")
        self.assertEqual(dataset["default_preset"], PRESET_BALANCED)
        self.assertEqual(len(dataset["rules"]), 57)
        self.assertEqual(dataset["counts"]["records"], 36)
        self.assertEqual(dataset["counts"]["analyzable"], 36)
        self.assertEqual(dataset["counts"]["levels"], {"high": 9, "medium": 13, "low": 14})
        self.assertEqual(dataset["counts"]["gatekeeper_lift_prs"], 9)
        self.assertEqual(
            dataset["counts"]["repos"],
            {
                "DefectDojo/django-DefectDojo": 12,
                "inventree/InvenTree": 12,
                "netbox-community/netbox": 12,
            },
        )
        self.assertEqual(dataset["default_pr_number"], 4188)

        report = self.data.analyze(4188)
        self.assertEqual(report["schema_version"], SAMPLE_REPORT_SCHEMA_VERSION)
        self.assertEqual(report["rule_outcome_availability"], "recorded")
        self.assertEqual(len(report["rule_outcomes"]), 36)
        self.assertGreaterEqual(report["score"], 65)
        self.assertEqual(report["config_snapshot"]["preset"], PRESET_BALANCED)
        self.assertTrue(any(f["hunks"] for f in report["files"]))
        self.assertTrue(report["score_basis"]["gatekeeper_lift"])
        self.assertIsNotNone(report["summary"].get("framework_resolution"))
        pack_res = report["summary"].get("pack_resolution")
        self.assertIsNotNone(pack_res)
        self.assertEqual(pack_res["active_packs"], ["python", "workflow", "django", "drf"])
        self.assertEqual(pack_res["excluded_by_stack_count"], 21)
        self.assertEqual(pack_res["source"], "explicit")
        self.assertLessEqual(len(report["summary"].get("unanalyzed") or []), 5)
        self.assertFalse(
            any(
                g.get("reason") in {"unsupported_structure_details", "path_classification_unavailable"}
                for g in (report["summary"].get("unanalyzed") or [])
            )
        )

        # Verify zero-config cross-file resolution telemetry is embedded for NetBox #5992
        nb_report = self.data.analyze(5992)
        self.assertEqual(nb_report["repo"], "netbox-community/netbox")
        self.assertGreaterEqual(nb_report["summary"]["framework_resolution"]["auto_resolved"], 100)
        self.assertFalse(
            any(
                "tests/test_api.py" in str(g.get("path") or "")
                for g in (nb_report["summary"].get("unanalyzed") or [])
            )
        )

    def test_tier2_preset_switch_and_toggling_rule_work_live(self) -> None:
        bal = self.data.analyze(4188)
        self.assertEqual(bal["snapshot_meta"]["rerun_tier"], "rescore_only")
        self.assertIn("data.django_destructive_migration", {f["rule_id"] for f in bal["findings"]})

        rel = self.data.analyze(4188, {"preset": PRESET_RELEASE_MIGRATION})
        self.assertEqual(rel["snapshot_meta"]["rerun_tier"], "rescore_only")
        self.assertEqual(rel["config_snapshot"]["preset"], PRESET_RELEASE_MIGRATION)
        self.assertEqual(rel["config_snapshot"]["enabled_rule_count"], 16)
        self.assertNotEqual(rel["config_snapshot"]["config_digest"], bal["config_snapshot"]["config_digest"])
        self.assertNotIn("code.deep_control_flow", {f["rule_id"] for f in rel["findings"]})

        sec = self.data.analyze(4188, {"preset": PRESET_SECURITY_FOCUS})
        self.assertEqual(sec["config_snapshot"]["enabled_rule_count"], 18)
        self.assertNotEqual(sec["score"], bal["score"])
        self.assertFalse(sec["score_basis"]["gatekeeper_lift"])

        without_cf_enabled = [
            rid for rid in bal["config_snapshot"]["enabled_rules"] if rid != "code.deep_control_flow"
        ]
        without_cf = self.data.analyze(
            4188,
            {
                "preset": PRESET_BALANCED,
                "enabled_rules": without_cf_enabled,
            },
        )
        self.assertEqual(len(without_cf["rule_outcomes"]), 35)
        self.assertNotIn("code.deep_control_flow", {f["rule_id"] for f in without_cf["findings"]})

    def test_tier1_threshold_rerun_updates_deep_control_flow(self) -> None:
        default_report = self.data.analyze(4188)
        self.assertEqual(default_report["snapshot_meta"]["rerun_tier"], "rescore_only")

        strict_report = self.data.analyze(
            4188,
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
