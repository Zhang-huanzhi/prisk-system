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
    PRESET_RELEASE_MIGRATION,
    PRESET_SECURITY_FOCUS,
    PRESETS,
    SATURATION_ANCHOR,
    SCORING_MODEL,
    V2_1_BASELINE_PACKS,
    build_config_snapshot,
    compute_saturation_score,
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
    def test_default_preset_is_balanced_with_all_36_active_rules(self) -> None:
        self.assertEqual(DEFAULT_PRESET, PRESET_BALANCED)
        self.assertEqual(len(PRESETS), 4)
        drf_snap = build_config_snapshot(None, active_packs=V2_1_BASELINE_PACKS)
        self.assertEqual(drf_snap["schema_version"], CONFIG_SNAPSHOT_SCHEMA_VERSION)
        self.assertEqual(drf_snap["preset"], PRESET_BALANCED)
        self.assertFalse(drf_snap["customized"])
        self.assertRegex(drf_snap["config_digest"], r"^[0-9a-f]{16}$")
        self.assertEqual(drf_snap["enabled_rule_count"], 36)
        self.assertEqual(drf_snap["disabled_rule_count"], 0)
        self.assertEqual(drf_snap["disabled_rules"], [])
        self.assertEqual(drf_snap["thresholds"], {"medium": 30, "high": 65})

        full_snap = build_config_snapshot(None)
        self.assertEqual(full_snap["enabled_rule_count"], 57)
        self.assertEqual(full_snap["disabled_rule_count"], 0)

        fa_snap = build_config_snapshot(None, active_packs=("python", "workflow", "fastapi", "pydantic"))
        self.assertEqual(fa_snap["enabled_rule_count"], 25)
        self.assertEqual(fa_snap["excluded_by_stack_count"], 32)

        full_fa_snap = build_config_snapshot(
            None,
            active_packs=("python", "workflow", "fastapi", "pydantic", "sqlalchemy", "alembic"),
        )
        self.assertEqual(full_fa_snap["enabled_rule_count"], 34)
        self.assertEqual(full_fa_snap["excluded_by_stack_count"], 23)

    def test_all_four_presets_have_distinct_rule_subsets_and_digests(self) -> None:
        expected_counts = {
            PRESET_BALANCED: 36,
            PRESET_SECURITY_FOCUS: 18,
            PRESET_RELEASE_MIGRATION: 16,
            PRESET_DAILY_REVIEW: 20,
        }
        digests: set[str] = set()
        subsets: set[frozenset[str]] = set()
        for preset_name, expected_count in expected_counts.items():
            s1 = build_config_snapshot({"preset": preset_name}, active_packs=V2_1_BASELINE_PACKS)
            s2 = build_config_snapshot({"preset": preset_name}, active_packs=V2_1_BASELINE_PACKS)
            self.assertEqual(s1["config_digest"], s2["config_digest"])
            self.assertFalse(s1["customized"])
            self.assertEqual(s1["enabled_rule_count"], expected_count)
            self.assertEqual(s1["disabled_rule_count"], 36 - expected_count)
            for rid in s1["enabled_rules"]:
                self.assertGreater(s1["rule_weights"][rid], 0)
            for rid in s1["disabled_rules"]:
                self.assertEqual(s1["rule_weights"][rid], 0)
            digests.add(s1["config_digest"])
            subsets.add(frozenset(s1["enabled_rules"]))
        self.assertEqual(len(digests), 4)
        self.assertEqual(len(subsets), 4)

    def test_list_presets_returns_4_distinct_drf_presets(self) -> None:
        items = list_presets(active_packs=V2_1_BASELINE_PACKS)
        self.assertEqual(len(items), 4)
        by_name = {item["preset"]: item for item in items}
        self.assertEqual(
            set(by_name),
            {PRESET_BALANCED, PRESET_SECURITY_FOCUS, PRESET_RELEASE_MIGRATION, PRESET_DAILY_REVIEW},
        )
        for item in items:
            self.assertEqual(item["enabled_rule_count"], len(item["enabled_rules"]))
            self.assertEqual(len(item["rule_weights"]), 36)
            self.assertIn("thresholds", item)
            self.assertIn("rule_thresholds", item)

        full_items = list_presets()
        for item in full_items:
            self.assertEqual(len(item["rule_weights"]), 57)

    def test_validation_rejects_invalid_preset_weight_threshold_and_rule_params(self) -> None:
        with self.assertRaises(ValueError):
            normalize_audit_config({"preset": "legacy_baseline"})
        with self.assertRaises(ValueError):
            normalize_audit_config({"preset": "framework_upgrade"})
        with self.assertRaises(ValueError):
            normalize_audit_config({"enabled_rules": ["api.signature_changed"]})
        with self.assertRaises(ValueError):
            normalize_audit_config({"rule_weights": {"code.bare_exception": 9}})
        with self.assertRaises(ValueError):
            normalize_audit_config({"thresholds": {"medium": 50, "high": 50}})
        with self.assertRaises(ValueError):
            normalize_audit_config({"rule_thresholds": {"code.deep_control_flow": {"max_depth": 99}}})
        with self.assertRaises(ValueError) as ctx:
            normalize_audit_config(
                {"enabled_rules": ["auth.drf_permission_policy_downgrade"]},
                active_packs=("python", "workflow"),
            )
        self.assertIn("--pack drf", str(ctx.exception))
        with self.assertRaises(ValueError) as ctx2:
            normalize_audit_config(
                {"enable_rules": ["data.django_destructive_migration"]},
                active_packs=("python", "workflow"),
            )
        self.assertIn("--pack django", str(ctx2.exception))

    def test_saturation_score_scale_is_monotonic_distinct_and_denominator_invariant(self) -> None:
        self.assertEqual(compute_saturation_score(0, 120), 0)
        self.assertEqual(compute_saturation_score(5, 0), 0)
        points = [0, 1, 2, 3, 4, 5, 6, 8, 10, 12, 15, 20, 24]
        scores = [compute_saturation_score(p, 120) for p in points]
        # Strictly increasing across all representative risk point levels (no w=2 vs w=3 collapse)
        self.assertEqual(scores, sorted(set(scores)))
        self.assertEqual(compute_saturation_score(5, 120), 34)
        self.assertEqual(compute_saturation_score(24, 120), 86)

        # Invariant across preset subset sizes when rule weight is identical
        bal_cfg = normalize_audit_config({
            "preset": PRESET_BALANCED,
            "rule_weights": {"auth.drf_authentication_bypassed": 5},
        })
        sec_cfg = normalize_audit_config({"preset": PRESET_SECURITY_FOCUS})
        bal_score, _, bal_basis = score_rule_results(
            findings=[{"rule_id": "auth.drf_authentication_bypassed"}],
            config=bal_cfg,
        )
        sec_score, _, sec_basis = score_rule_results(
            findings=[{"rule_id": "auth.drf_authentication_bypassed"}],
            config=sec_cfg,
        )
        self.assertEqual(bal_score, sec_score)
        self.assertEqual(bal_score, 34)
        self.assertEqual(bal_basis["scoring_model"], SCORING_MODEL)
        self.assertEqual(bal_basis["saturation_anchor"], SATURATION_ANCHOR)
        self.assertGreater(bal_basis["maximum_points"], sec_basis["maximum_points"])

    def test_score_rule_results_and_gatekeeper_respects_enabled_rules(self) -> None:
        cfg = normalize_audit_config({"preset": PRESET_BALANCED})
        score, level, basis = score_rule_results(
            findings=[{"rule_id": "data.django_destructive_migration"}],
            config=cfg,
        )
        self.assertEqual(score, 34)
        self.assertEqual(level, "high")
        self.assertTrue(basis["gatekeeper_lift"])
        self.assertIn("data.django_destructive_migration", basis["gatekeeper_finding_rule_ids"])

        # Disabled gatekeeper rule must NOT be ghost-triggered by structural scan
        sec_cfg = normalize_audit_config({"preset": PRESET_SECURITY_FOCUS})
        self.assertNotIn("data.django_destructive_migration", sec_cfg["enabled_rules"])
        fake_structure = {
            "files": [
                {
                    "path": "app/migrations/0002_drop.py",
                    "nodes": [
                        {
                            "side": "head",
                            "kind": "call",
                            "node_id": "call:1",
                            "changed_lines": [10],
                            "details": {"direct_callee_name": "DeleteModel"},
                        }
                    ],
                }
            ]
        }
        sec_score, sec_level, sec_basis = score_rule_results(
            findings=[{"rule_id": "data.django_destructive_migration"}],
            config=sec_cfg,
            structure_record=fake_structure,
        )
        self.assertEqual(sec_score, 0)
        self.assertEqual(sec_level, "low")
        self.assertFalse(sec_basis["gatekeeper_lift"])
        self.assertEqual(sec_basis["gatekeeper_structural_rule_ids"], [])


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
            packs=("python", "workflow", "django", "drf"),
        )
        snap = report["config_snapshot"]
        self.assertEqual(snap["schema_version"], CONFIG_SNAPSHOT_SCHEMA_VERSION)
        self.assertTrue(snap["customized"])

        md = render_markdown_report(report)
        self.assertIn("## 运行配置快照（可复现封存）", md)
        self.assertIn(snap["config_digest"], md)
        self.assertIn("20 / 36", md)
        self.assertIn(SCORING_MODEL, md)
        match = re.search(r"```json\n(\{.*?\})\n```", md, re.DOTALL)
        self.assertIsNotNone(match)
        extracted_cfg = json.loads(match.group(1))
        repro = analyze_branches(
            self.repo,
            "main",
            "feature/audit",
            project=self.project,
            config=extracted_cfg,
            packs=("python", "workflow", "django", "drf"),
        )
        self.assertEqual(repro["score"], report["score"])
        self.assertEqual(repro["config_snapshot"]["config_digest"], snap["config_digest"])

        exported_json = json.loads(render_json_report(report))
        self.assertEqual(exported_json["config_snapshot"]["config_digest"], snap["config_digest"])


if __name__ == "__main__":
    unittest.main()
