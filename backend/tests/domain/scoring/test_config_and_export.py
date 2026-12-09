"""Unit tests for v2.0 scoring presets, config snapshots, scorer, and report export."""

from __future__ import annotations

import json
import re
import shutil
import unittest

from prisk.domain.scoring import (
    CONFIG_SNAPSHOT_SCHEMA_VERSION,
    DEFAULT_PRESET,
    PRESET_BALANCED,
    PRESET_DAILY_REVIEW,
    PRESET_FRAMEWORK_UPGRADE,
    PRESET_SECURITY_FOCUS,
    PRESETS,
    build_config_snapshot,
    list_presets,
    normalize_audit_config,
    render_json_report,
    render_markdown_report,
    score_rule_results,
)
from prisk.services.analysis_cache import clear_analysis_cache
from prisk.services.analysis_service import analyze_branches
from prisk.services.project_service import inspect_project
from tests.support import git, make_temp_dir


class ScoringConfigAndSnapshotTests(unittest.TestCase):
    def test_default_preset_is_balanced_with_23_of_24_rules(self) -> None:
        self.assertEqual(DEFAULT_PRESET, PRESET_BALANCED)
        self.assertEqual(len(PRESETS), 4)
        snap = build_config_snapshot(None)
        self.assertEqual(snap["schema_version"], CONFIG_SNAPSHOT_SCHEMA_VERSION)
        self.assertEqual(snap["preset"], PRESET_BALANCED)
        self.assertFalse(snap["customized"])
        self.assertRegex(snap["config_digest"], r"^[0-9a-f]{16}$")
        self.assertEqual(snap["enabled_rule_count"], 23)
        self.assertEqual(snap["disabled_rule_count"], 1)
        self.assertEqual(snap["disabled_rules"], ["code.global_mutable_state"])
        self.assertEqual(snap["thresholds"], {"medium": 6, "high": 16})

    def test_all_four_presets_have_distinct_deterministic_digests(self) -> None:
        digests: set[str] = set()
        for preset_name in (
            PRESET_BALANCED,
            PRESET_SECURITY_FOCUS,
            PRESET_FRAMEWORK_UPGRADE,
            PRESET_DAILY_REVIEW,
        ):
            s1 = build_config_snapshot({"preset": preset_name})
            s2 = build_config_snapshot({"preset": preset_name})
            self.assertEqual(s1["config_digest"], s2["config_digest"])
            self.assertFalse(s1["customized"])
            digests.add(s1["config_digest"])
        self.assertEqual(len(digests), 4)

    def test_list_presets_returns_4_presets_with_24_weights(self) -> None:
        items = list_presets()
        self.assertEqual(len(items), 4)
        for item in items:
            self.assertEqual(len(item["enabled_rules"]), 23)
            self.assertEqual(len(item["rule_weights"]), 24)
            self.assertIn("thresholds", item)
            self.assertIn("rule_thresholds", item)

    def test_validation_rejects_invalid_preset_weight_threshold_and_rule_params(self) -> None:
        with self.assertRaises(ValueError):
            normalize_audit_config({"preset": "legacy_baseline"})
        with self.assertRaises(ValueError):
            normalize_audit_config({"enabled_rules": ["api.signature_changed"]})
        with self.assertRaises(ValueError):
            normalize_audit_config({"rule_weights": {"code.bare_exception": 9}})
        with self.assertRaises(ValueError):
            normalize_audit_config({"thresholds": {"medium": 50, "high": 50}})
        with self.assertRaises(ValueError):
            normalize_audit_config({"rule_thresholds": {"code.deep_control_flow": {"max_depth": 99}}})

    def test_score_rule_results_and_gatekeeper_lift(self) -> None:
        cfg = normalize_audit_config({"preset": PRESET_BALANCED})
        score, level, basis = score_rule_results(
            findings=[{"rule_id": "data.django_destructive_migration"}],
            config=cfg,
        )
        self.assertGreater(score, 0)
        self.assertEqual(level, "high")
        self.assertTrue(basis["gatekeeper_lift"])
        self.assertIn("data.django_destructive_migration", basis["gatekeeper_finding_rule_ids"])


class ReportExportReproducibilityTests(unittest.TestCase):
    def setUp(self) -> None:
        clear_analysis_cache()
        self.repo = make_temp_dir("prisk-report-snap-")
        git(self.repo, "init", "-b", "main")
        git(self.repo, "config", "user.email", "test@example.com")
        git(self.repo, "config", "user.name", "Test")
        (self.repo / "app").mkdir()
        (self.repo / "app" / "views.py").write_text("def handle():\n    return 1\n", encoding="utf-8")
        git(self.repo, "add", ".")
        git(self.repo, "commit", "-m", "base")
        git(self.repo, "checkout", "-b", "feature/audit")
        (self.repo / "app" / "views.py").write_text(
            "def handle(limit=10):\n"
            "    try:\n"
            "        return limit\n"
            "    except Exception:\n"
            "        pass\n",
            encoding="utf-8",
        )
        git(self.repo, "commit", "-am", "feature change")
        git(self.repo, "checkout", "main")
        self.project = inspect_project(self.repo)

    def tearDown(self) -> None:
        clear_analysis_cache()
        shutil.rmtree(self.repo, ignore_errors=True)

    def test_markdown_and_json_export_embed_reproducible_snapshot(self) -> None:
        branch_cfg = {
            "preset": PRESET_DAILY_REVIEW,
            "rule_weights": {"code.swallowed_exception": 5},
            "thresholds": {"medium": 25, "high": 55},
            "rule_thresholds": {"code.deep_control_flow": {"max_depth": 3}},
        }
        report = analyze_branches(
            self.repo,
            "main",
            "feature/audit",
            project=self.project,
            config=branch_cfg,
        )
        snap = report["config_snapshot"]
        self.assertEqual(snap["schema_version"], CONFIG_SNAPSHOT_SCHEMA_VERSION)
        self.assertTrue(snap["customized"])

        md = render_markdown_report(report)
        self.assertIn("## 运行配置快照（可复现封存）", md)
        self.assertIn(snap["config_digest"], md)
        self.assertIn("23 / 24", md)
        match = re.search(r"```json\n(\{.*?\})\n```", md, re.DOTALL)
        self.assertIsNotNone(match)
        extracted_cfg = json.loads(match.group(1))
        repro = analyze_branches(
            self.repo,
            "main",
            "feature/audit",
            project=self.project,
            config=extracted_cfg,
        )
        self.assertEqual(repro["score"], report["score"])
        self.assertEqual(repro["config_snapshot"]["config_digest"], snap["config_digest"])

        exported_json = json.loads(render_json_report(report))
        self.assertEqual(exported_json["config_snapshot"]["config_digest"], snap["config_digest"])


if __name__ == "__main__":
    unittest.main()
