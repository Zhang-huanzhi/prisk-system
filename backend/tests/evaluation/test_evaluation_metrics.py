"""Domain tests for Task 031 formal evaluation isolation, tri-state aggregation, annotations, and presets."""

from __future__ import annotations

import json
import subprocess
import tempfile
import unittest
from pathlib import Path

from prisk.domain.diff import build_change_object, classify_path
from prisk.domain.scoring import CONFIG_SNAPSHOT_SCHEMA_VERSION, PRESET_BALANCED, PRESET_SECURITY_FOCUS
from prisk.evaluation.metrics import (
    ANNOTATION_SCHEMA_VERSION,
    CALIBRATION_REPORT_SCHEMA_VERSION,
    DISTRIBUTION_AUDIT_SCHEMA_VERSION,
    V2_VALIDATION_REPORT_SCHEMA_VERSION,
    V22_VALIDATION_REPORT_SCHEMA_VERSION,
    build_calibration_report,
    build_distribution_audit_report,
    build_exclusion_payload,
    build_v2_validation_report,
    build_v22_validation_report,
    compare_preset_runs,
    compute_distribution_stats,
    compute_mann_whitney_u,
    compute_spearman_rho,
    evaluate_annotations,
    extract_hit_slices,
    infer_cohort_label,
    load_config_payload,
    load_exclusion_numbers_from_sources,
    render_calibration_report_markdown,
    render_distribution_audit_markdown,
    render_empirical_report_markdown,
    render_hit_slices_markdown,
    render_v2_validation_markdown,
    render_v22_validation_markdown,
    score_rule_record,
    summarize_rule_outcomes,
    validate_annotation_records,
    verify_dataset_isolation,
)
from prisk.domain.rules import RULE_CATALOG, evaluate_rules
from prisk.domain.ast import extract_changed_structures, parse_python_source
from prisk.domain.diff.path_classifier import classify_collaboration_path
from prisk.evaluation.runner import (
    default_exclusion_list_path,
    default_pilot_manifest_path,
    default_survey_path,
    run_branch_report_batch,
)

DETECTION_SOURCE = """
def unsafe_handler(payload):
    try:
        payload.run()
    except:
        pass
"""

ZERO_HIT_SOURCE = """
def safe_helper(value):
    return len(value)
"""


def _git(repo_dir: Path, *args: str) -> str:
    completed = subprocess.run(
        ["git", "-C", str(repo_dir), *args],
        capture_output=True,
        text=True,
        encoding="utf-8",
        check=True,
    )
    return completed.stdout.strip()


def _parsed_file(source: str, path: str) -> dict:
    parsed = parse_python_source(source, path, "head")
    nodes = [
        {**node, "side": "head", "changed_lines": [node["start_line"]]}
        for node in parsed["nodes"]
        if node["kind"] != "module"
    ]
    return {
        "path": path,
        "role": classify_path(path, path_mode="generic"),
        "parse_status": {
            "base": "absent",
            "head": parsed["status"],
            "file": "ok" if parsed["status"] == "ok" else "degraded",
        },
        "nodes": nodes,
        "structural_changes": [],
        "errors": [parsed["error"]] if parsed["error"] else [],
        "status": "modified",
        "additions": 3,
        "deletions": 1,
        "binary": False,
    }


def _stage04_record(pr_number: int, files: list[dict], *, status: str = "ok", repo: str = "netbox-community/netbox") -> dict:
    return {
        "schema_version": "prisk.structure.v2",
        "status": status,
        "repo": repo,
        "pr_number": pr_number,
        "files": files,
        "summary": {},
    }


class EvaluationDomainTests(unittest.TestCase):
    def test_real_exclusion_sources_contain_136_distinct_prs_and_match_artifact(self) -> None:
        summary = load_exclusion_numbers_from_sources(
            survey_path=default_survey_path(),
            pilot_manifest_path=default_pilot_manifest_path(),
            exclusion_json_path=default_exclusion_list_path(),
        )
        self.assertEqual(summary["count"], 136)
        self.assertEqual(len(summary["excluded_pr_numbers"]), 136)
        self.assertIn(19, summary["excluded_pr_numbers"])
        self.assertIn(23513, summary["excluded_pr_numbers"])
        self.assertIn(23175, summary["excluded_pr_numbers"])
        self.assertIn(23631, summary["excluded_pr_numbers"])

        built = build_exclusion_payload(
            survey_path=default_survey_path(),
            pilot_manifest_path=default_pilot_manifest_path(),
        )
        self.assertEqual(built["cross_source_overlap"], {})

    def test_verify_dataset_isolation_rejects_overlap_duplicate_bad_sha_and_bad_track(self) -> None:
        exclusion = load_exclusion_numbers_from_sources(
            exclusion_json_path=default_exclusion_list_path(),
        )["excluded_by_repo"]
        sha_a = "a" * 40
        sha_b = "b" * 40

        bad_records = [
            {"repo": "netbox-community/netbox", "pr_number": 19, "base_sha": sha_a, "head_sha": sha_b, "track": "track_a_random"},
            {"repo": "netbox-community/netbox", "pr_number": 23175, "base_sha": sha_a, "head_sha": sha_b, "track": "track_a_random"},
            {"repo": "netbox-community/netbox", "pr_number": 30001, "base_sha": sha_a, "head_sha": sha_b, "track": "track_a_random"},
            {"repo": "netbox-community/netbox", "pr_number": 30001, "base_sha": "bad", "head_sha": sha_b, "track": "unknown_track"},
            {"repo": "saleor/saleor", "pr_number": 19, "base_sha": sha_a, "head_sha": sha_b, "track": "external_control"},
        ]
        result = verify_dataset_isolation(
            bad_records,
            exclusion_by_repo=exclusion,
            require_sha=True,
            require_track=True,
        )
        self.assertFalse(result["ok"])
        self.assertEqual([item["pr_number"] for item in result["overlap_prs"]], [19, 23175])
        self.assertEqual(result["duplicate_prs"], [{"repo": "netbox-community/netbox", "pr_number": 30001}])
        reasons = {item["reason"] for item in result["invalid_records"]}
        self.assertIn("missing_or_invalid_sha", reasons)
        self.assertIn("invalid_track:unknown_track", reasons)

        with self.assertRaises(ValueError):
            verify_dataset_isolation(bad_records, exclusion_by_repo=exclusion, raise_on_error=True)

        clean_records = [
            {"repo": "netbox-community/netbox", "pr_number": 30002, "base_sha": sha_a, "head_sha": sha_b, "track": "track_a_random"},
            {"repo": "saleor/saleor", "pr_number": 19, "base_sha": sha_a, "head_sha": sha_b, "track": "external_control"},
        ]
        ok_result = verify_dataset_isolation(
            clean_records,
            exclusion_by_repo=exclusion,
            require_sha=True,
            require_track=True,
            raise_on_error=True,
        )
        self.assertTrue(ok_result["ok"])
        self.assertEqual(ok_result["by_track"], {"external_control": 1, "track_a_random": 1})

    def test_summarize_rule_outcomes_and_gatekeeper_and_track_split(self) -> None:
        migration_src = "from django.db import migrations\nclass Migration(migrations.Migration):\n    operations = [migrations.DeleteModel(name='OldDevice')]\n"
        stage04_hit = _stage04_record(30010, [
            _parsed_file(DETECTION_SOURCE, "netbox/dcim/views.py"),
            _parsed_file(migration_src, "netbox/dcim/migrations/0009_cleanup.py"),
        ])
        stage04_zero = _stage04_record(30011, [_parsed_file(ZERO_HIT_SOURCE, "tests/test_helper.py")])
        stage04_bad = _stage04_record(30012, [_parsed_file("def broken(:\n", "netbox/dcim/bad.py")])
        stage04_excluded = _stage04_record(30013, [], status="excluded")

        r_hit = evaluate_rules(stage04_hit)
        r_hit["track"] = "track_b_targeted"
        r_zero = evaluate_rules(stage04_zero)
        r_zero["track"] = "track_a_random"
        r_bad = evaluate_rules(stage04_bad)
        r_bad["track"] = "track_a_random"
        r_excl = evaluate_rules(stage04_excluded)
        r_excl["track"] = "track_a_random"
        r_legacy = {
            "schema_version": "prisk.rules.v2",
            "status": "ok",
            "repo": "netbox-community/netbox",
            "pr_number": 30014,
            "track": "track_a_random",
            "summary": {"test_collaboration": False},
            "findings": [{"rule_id": "api.django_url_pattern_changed", "severity": "high", "evidence": []}],
        }

        summary = summarize_rule_outcomes(
            [r_hit, r_zero, r_bad, r_excl, r_legacy],
            structure_records=[stage04_hit, stage04_zero, stage04_bad, stage04_excluded],
        )
        self.assertEqual(summary["total_prs"], 5)
        self.assertEqual(summary["ok_prs"], 4)
        self.assertEqual(summary["non_ok_prs"], 1)
        self.assertEqual(summary["outcomes_available_prs"], 4)
        self.assertEqual(summary["outcomes_unavailable_prs"], 1)
        self.assertEqual(summary["zero_hit_ok_prs"], 1)
        self.assertEqual(summary["gatekeeper_lift_prs"], 1)
        self.assertEqual(len(summary["per_rule"]), len(RULE_CATALOG))

        by_id = {row["rule_id"]: row for row in summary["per_rule"]}
        self.assertEqual(by_id["code.bare_exception"]["registry_lifecycle"], "validated")
        self.assertEqual(by_id["code.global_mutable_state"]["registry_lifecycle"], "validated")
        self.assertEqual(by_id["code.bare_exception"]["hit_prs"], 1)
        self.assertEqual(by_id["data.django_destructive_migration"]["hit_prs"], 1)
        self.assertEqual(by_id["workflow.test_collaboration_gap"]["hit_prs"], 2)
        self.assertIn("syntax_error", summary["unanalyzed_reason_counts"])
        self.assertIn("prior_stage_unavailable", summary["unanalyzed_reason_counts"])
        self.assertEqual(sorted(summary["by_track"]), ["track_a_random", "track_b_targeted"])
        self.assertEqual(summary["by_track"]["track_b_targeted"]["gatekeeper_lift_prs"], 1)
        self.assertEqual(summary["by_track"]["track_a_random"]["gatekeeper_lift_prs"], 0)

    def test_evaluate_annotations_and_high_noise_detection(self) -> None:
        annotations = [
            {
                "schema_version": ANNOTATION_SCHEMA_VERSION,
                "repo": "netbox-community/netbox",
                "pr_number": 30101,
                "track": "track_a_random",
                "review_minutes": 6.0,
                "finding_judgments": [
                    {"rule_id": "code.global_mutable_state", "judgment": "false_looking_hit", "noise_pattern": "const_map"},
                    {"rule_id": "workflow.test_collaboration_gap", "judgment": "hit"},
                ],
            },
            {
                "schema_version": ANNOTATION_SCHEMA_VERSION,
                "repo": "netbox-community/netbox",
                "pr_number": 30102,
                "track": "track_a_random",
                "review_minutes": 8.0,
                "finding_judgments": [
                    {"rule_id": "code.global_mutable_state", "judgment": "false_looking_hit", "noise_pattern": "const_map"},
                    {"rule_id": "workflow.test_collaboration_gap", "judgment": "hit"},
                ],
            },
            {
                "schema_version": ANNOTATION_SCHEMA_VERSION,
                "repo": "netbox-community/netbox",
                "pr_number": 30103,
                "track": "track_b_targeted",
                "review_minutes": 10.0,
                "finding_judgments": [
                    {"rule_id": "code.global_mutable_state", "judgment": "false_looking_hit", "noise_pattern": "const_tuple"},
                    {"rule_id": "code.global_mutable_state", "judgment": "hit"},
                    {"rule_id": "workflow.test_collaboration_gap", "judgment": "hit"},
                    {"rule_id": "api.signature_changed", "judgment": "unanalyzed"},
                ],
            },
        ]
        report = evaluate_annotations(annotations)
        self.assertEqual(report["annotated_prs"], 3)
        self.assertEqual(report["review_minutes"], {"total": 24.0, "mean": 8.0, "median": 8.0, "min": 6.0, "max": 10.0})
        self.assertEqual(report["finding_totals"]["hit"], 4)
        self.assertEqual(report["finding_totals"]["false_looking_hit"], 3)
        self.assertAlmostEqual(report["finding_totals"]["empirical_precision"], round(4 / 7, 4))
        self.assertEqual([item["rule_id"] for item in report["high_noise_candidates"]], ["code.global_mutable_state"])
        self.assertEqual(sorted(report["by_track"]), ["track_a_random", "track_b_targeted"])

        with self.assertRaises(ValueError):
            validate_annotation_records([
                {**annotations[0], "finding_judgments": [{"rule_id": "x", "judgment": "invalid_state"}]},
            ])

    def test_compare_preset_runs_and_markdown_rendering(self) -> None:
        stage05 = [
            {
                "schema_version": "prisk.rules.v2",
                "status": "ok",
                "repo": "netbox-community/netbox",
                "pr_number": 30201,
                "summary": {"test_collaboration": True},
                "findings": [
                    {"rule_id": "code.bare_exception", "severity": "medium", "evidence": []},
                    {"rule_id": "auth.drf_permission_policy_downgrade", "severity": "high", "evidence": []},
                ],
                "rule_outcomes": [],
            },
            {
                "schema_version": "prisk.rules.v2",
                "status": "ok",
                "repo": "netbox-community/netbox",
                "pr_number": 30202,
                "summary": {"test_collaboration": False},
                "findings": [],
                "rule_outcomes": [],
            },
        ]
        legacy_score = score_rule_record(stage05[0], {"preset": PRESET_BALANCED})
        self.assertEqual(legacy_score["risk_level"], "high")
        self.assertTrue(legacy_score["gatekeeper_applied"])

        custom_cfg = {"preset": "balanced", "rule_weights": {"code.bare_exception": 5}}
        comparison = compare_preset_runs(
            stage05,
            [
                ("security_focus", {"preset": PRESET_SECURITY_FOCUS}),
                ("balanced", {"preset": "balanced"}),
                ("custom_api", custom_cfg),
            ],
        )
        self.assertEqual(len(comparison["runs"]), 3)
        for run in comparison["runs"]:
            self.assertEqual(run["config_snapshot"]["schema_version"], CONFIG_SNAPSHOT_SCHEMA_VERSION)
            self.assertEqual(len(run["config_digest"]), 16)
            self.assertEqual(run["gatekeeper_lift_prs"], 1)

        with tempfile.TemporaryDirectory() as tmp:
            cfg_path = Path(tmp) / "custom.json"
            cfg_path.write_text(json.dumps({"rule_weights": {"code.bare_exception": 5}}), encoding="utf-8")
            loaded = load_config_payload(preset="balanced", config_path=cfg_path)
            self.assertEqual(loaded, {"preset": "balanced", "rule_weights": {"code.bare_exception": 5}})

        outcomes = summarize_rule_outcomes(stage05)
        md = render_empirical_report_markdown({
            "outcomes": outcomes,
            "annotations": None,
            "preset_comparison": comparison,
        })
        self.assertIn("24 条研究规则三态命中与覆盖分布", md)
        self.assertIn("多配置预设对比", md)

    def test_generic_path_mode_enables_ast_extraction_for_non_netbox_repos(self) -> None:
        self.assertEqual(classify_path("saleor/order/views.py", path_mode="generic"), "business")
        self.assertEqual(classify_path("saleor/order/views.py", path_mode="netbox"), "other")
        self.assertEqual(classify_path("saleor/order/tests/test_views.py", path_mode="generic"), "test")

    def test_stage08_report_aggregation_cohorts_and_hit_slices(self) -> None:
        self.assertEqual(infer_cohort_label("netbox-community/netbox", "track_a_random"), "netbox_random")
        self.assertEqual(infer_cohort_label("netbox-community/netbox", "track_b_targeted"), "netbox_targeted")
        self.assertEqual(infer_cohort_label("saleor/saleor", "external_control"), "saleor_non_drf")
        self.assertEqual(infer_cohort_label("DefectDojo/django-DefectDojo", "external_control"), "defectdojo_drf")

        reports = [
            {
                "schema_version": "prisk.branch-report.v2",
                "status": "ok",
                "repo": "DefectDojo/django-DefectDojo",
                "pr_number": 9101,
                "track": "external_control",
                "cohort": "defectdojo_drf",
                "title": "Relax endpoint permission",
                "url": "https://github.com/DefectDojo/django-DefectDojo/pull/9101",
                "score_basis": {"gatekeeper_lift": True},
                "summary": {"test_collaboration_gap": True},
                "findings": [
                    {
                        "rule_id": "api.signature_changed",
                        "severity": "medium",
                        "message": "historical baseline noise",
                        "evidence": [{"path": "dojo/api_v2/views.py", "lines": [10], "source_segment": "def f(): pass"}],
                    },
                    {
                        "rule_id": "auth.drf_permission_policy_downgrade",
                        "severity": "high",
                        "message": "permission downgraded to AllowAny",
                        "evidence": [{"path": "dojo/api_v2/views.py", "lines": [22], "source_segment": "permission_classes = [AllowAny]"}],
                    },
                ],
                "rule_outcomes": [
                    {"rule_id": "auth.drf_permission_policy_downgrade", "state": "Hit", "reasons": []},
                    {"rule_id": "api.signature_changed", "state": "Hit", "reasons": []},
                ],
            },
            {
                "schema_version": "prisk.branch-report.v2",
                "status": "ok",
                "repo": "saleor/saleor",
                "pr_number": 9102,
                "track": "external_control",
                "cohort": "saleor_non_drf",
                "title": "GraphQL resolver tweak",
                "url": "https://github.com/saleor/saleor/pull/9102",
                "score_basis": {"gatekeeper_lift": False},
                "summary": {"test_collaboration_gap": False},
                "findings": [],
                "rule_outcomes": [
                    {
                        "rule_id": "auth.drf_permission_policy_downgrade",
                        "state": "Unanalyzed",
                        "reasons": [{"reason": "context_not_established", "objects": []}],
                    },
                ],
            },
        ]

        scored = score_rule_record(reports[0], {"preset": PRESET_BALANCED})
        self.assertTrue(scored["gatekeeper_applied"])
        self.assertEqual(scored["risk_level"], "high")
        self.assertGreater(scored["score"], 0)

        outcomes = summarize_rule_outcomes(reports)
        self.assertIn("defectdojo_drf", outcomes["by_cohort"])
        self.assertIn("saleor_non_drf", outcomes["by_cohort"])
        self.assertEqual(outcomes["gatekeeper_lift_prs"], 1)
        self.assertEqual(outcomes["research_summary"]["total_findings"], 1)
        self.assertEqual(outcomes["research_summary"]["rules_with_hits"], 1)

        slices = extract_hit_slices(reports, research_only=True)
        self.assertEqual(slices["total_hits"], 1)
        self.assertEqual(slices["rule_groups"][0]["rule_id"], "auth.drf_permission_policy_downgrade")
        slices_md = render_hit_slices_markdown(slices)
        self.assertIn("permission_classes = [AllowAny]", slices_md)
        self.assertNotIn("api.signature_changed", slices_md)

    def test_unittest_directory_recognition_and_calibration_report_ablation(self) -> None:
        self.assertEqual(classify_path("unittests/test_finding.py", path_mode="generic"), "test")
        self.assertEqual(classify_path("dojo/unittests/test_api.py", path_mode="generic"), "test")
        self.assertEqual(classify_path("pkg/unittest/helper.py", path_mode="generic"), "test")
        self.assertEqual(classify_collaboration_path("unittests/test_finding.py"), "test")
        self.assertEqual(classify_collaboration_path("dojo/unittests/tools/test_scan.py"), "test")

        records = [
            {
                "schema_version": "prisk.branch-report.v2",
                "status": "ok",
                "repo": "netbox-community/netbox",
                "pr_number": 9201,
                "track": "track_b_targeted",
                "cohort": "netbox_targeted",
                "title": "Drop legacy column",
                "score_basis": {"gatekeeper_lift": True},
                "summary": {"test_collaboration_gap": True},
                "findings": [
                    {"rule_id": "data.django_destructive_migration", "severity": "high", "evidence": []},
                    {"rule_id": "code.global_mutable_state", "severity": "medium", "evidence": []},
                    {"rule_id": "code.bare_exception", "severity": "medium", "evidence": []},
                ],
                "rule_outcomes": [],
            },
            {
                "schema_version": "prisk.branch-report.v2",
                "status": "ok",
                "repo": "netbox-community/netbox",
                "pr_number": 9202,
                "track": "track_a_random",
                "cohort": "netbox_random",
                "title": "Minor form layout tweak",
                "score_basis": {"gatekeeper_lift": False},
                "summary": {"test_collaboration_gap": False},
                "findings": [
                    {"rule_id": "code.global_mutable_state", "severity": "medium", "evidence": []},
                    {"rule_id": "code.global_mutable_state", "severity": "medium", "evidence": []},
                ],
                "rule_outcomes": [],
            },
        ]

        gk_on = score_rule_record(records[0], {"preset": "balanced"}, apply_gatekeeper=True)
        gk_off = score_rule_record(records[0], {"preset": "balanced"}, apply_gatekeeper=False)
        self.assertTrue(gk_on["gatekeeper_applied"])
        self.assertEqual(gk_on["risk_level"], "high")
        self.assertFalse(gk_off["gatekeeper_applied"])
        self.assertEqual(gk_off["risk_level"], "medium")  # 5 + 1 = 6 -> medium without Gatekeeper

        report = build_calibration_report(records)
        self.assertEqual(report["schema_version"], CALIBRATION_REPORT_SCHEMA_VERSION)
        self.assertEqual(report["noise_governance"]["research_24_findings"], 5)
        self.assertEqual(report["noise_governance"]["calibrated_23_findings"], 2)
        self.assertEqual(report["noise_governance"]["high_noise_removed"], 3)
        self.assertEqual(report["gatekeeper_ablation"]["net_upgraded_prs"], 1)
        self.assertEqual(report["gatekeeper_ablation"]["lifted_prs"][0]["pr_number"], 9201)

        md = render_calibration_report_markdown(report)
        self.assertIn("高噪治理与告警收敛效果", md)
        self.assertIn("Gatekeeper 一票抬升单刀消融", md)
        self.assertIn("code.global_mutable_state", md)

    def test_distribution_audit_stats_mann_whitney_spearman_and_out_of_sample(self) -> None:
        # Right-skewed score distribution
        stats = compute_distribution_stats([0, 0, 0, 0, 1, 1, 2, 6, 15, 31])
        self.assertEqual(stats["n"], 10)
        self.assertAlmostEqual(stats["zero_rate"], 0.4)
        self.assertGreater(stats["skewness"], 1.5)
        self.assertEqual(stats["bins"], {"0": 4, "1-5": 3, "6-15": 2, "16-30": 0, "31+": 1})

        # Mann-Whitney U & Cliff's Delta clearly separate higher group from lower group
        mw = compute_mann_whitney_u([15, 20, 31, 13, 7], [0, 0, 1, 1, 0, 4, 0, 1])
        self.assertEqual(mw["cliffs_delta"], 1.0)
        self.assertEqual(mw["effect_magnitude"], "large")
        self.assertLess(mw["p_value"], 0.01)

        # Spearman rank correlation
        self.assertEqual(compute_spearman_rho([1, 2, 3, 4, 5], [10, 20, 30, 40, 50]), 1.0)
        self.assertEqual(compute_spearman_rho([1, 2, 3, 4, 5], [50, 40, 30, 20, 10]), -1.0)

        def _rec(pr: int, cohort: str, batch: str, rules: list[str], collab: bool = False) -> dict:
            return {
                "schema_version": "prisk.branch-report.v2",
                "status": "ok",
                "repo": "netbox-community/netbox",
                "pr_number": pr,
                "cohort": cohort,
                "batch": batch,
                "summary": {"test_collaboration_gap": collab},
                "findings": [{"rule_id": r, "severity": "high", "evidence": []} for r in rules],
                "rule_outcomes": [{"rule_id": r, "state": "Hit", "reasons": []} for r in rules],
            }

        records = [
            _rec(1, "netbox_targeted", "batch1", ["data.django_destructive_migration", "data.django_raw_sql_execution"]),
            _rec(2, "netbox_targeted", "batch1", ["data.django_destructive_migration"]),
            _rec(3, "netbox_random", "batch1", [], collab=True),
            _rec(4, "netbox_random", "batch1", []),
            _rec(5, "netbox_random", "batch1", []),
            _rec(6, "netbox_targeted", "batch2", ["data.django_destructive_migration", "code.hardcoded_secret"]),
            _rec(7, "netbox_targeted", "batch2", ["data.django_raw_sql_execution", "api.django_url_pattern_changed"]),
            _rec(8, "netbox_random", "batch2", [], collab=True),
            _rec(9, "netbox_random", "batch2", []),
            _rec(10, "netbox_random", "batch2", []),
        ]
        audit = build_distribution_audit_report(records, perturbation_trials=5, perturbation_seed=42)
        self.assertEqual(audit["schema_version"], DISTRIBUTION_AUDIT_SCHEMA_VERSION)
        self.assertEqual(audit["ok_prs"], 10)
        self.assertIn("equal_weights_23", audit["schemes"])
        self.assertIn("severity_tiered_23", audit["schemes"])
        self.assertEqual(audit["out_of_sample"]["batch1"]["ok_prs"], 5)
        self.assertEqual(audit["out_of_sample"]["batch2"]["ok_prs"], 5)
        self.assertIn("code.hardcoded_secret", audit["rule_coverage"]["newly_triggered_in_batch2"])
        self.assertGreaterEqual(audit["perturbation_sensitivity"]["mean_spearman_raw"], 0.9)
        md = render_distribution_audit_markdown(audit)
        self.assertIn("右偏长尾", md)
        self.assertIn("样本外泛化检验", md)
        self.assertIn("权重方法论消融", md)

    def test_v2_validation_report_ab_blindspot_and_local_repo_batch(self) -> None:
        self.assertEqual(infer_cohort_label("inventree/InvenTree", "track_a_random"), "inventree_random")
        self.assertEqual(infer_cohort_label("inventree/InvenTree", "track_b_targeted"), "inventree_targeted")
        self.assertEqual(infer_cohort_label("DefectDojo/django-DefectDojo", "track_a_random"), "defectdojo_random")
        self.assertEqual(infer_cohort_label("DefectDojo/django-DefectDojo", "track_b_targeted"), "defectdojo_targeted")

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            work = root / "work"
            work.mkdir()
            subprocess.run(["git", "init", str(work)], check=True, capture_output=True)
            subprocess.run(["git", "-C", str(work), "config", "user.name", "Test"], check=True)
            subprocess.run(["git", "-C", str(work), "config", "user.email", "test@example.com"], check=True)

            (work / "core").mkdir()
            (work / "core" / "__init__.py").write_text("", encoding="utf-8")
            (work / "core" / "views.py").write_text(
                "from rest_framework.viewsets import ModelViewSet\n"
                "class CustomBaseViewSet(ModelViewSet):\n"
                "    pass\n",
                encoding="utf-8",
            )
            (work / "app").mkdir()
            (work / "app" / "__init__.py").write_text("", encoding="utf-8")
            (work / "app" / "api.py").write_text(
                "from rest_framework.permissions import IsAuthenticated\n"
                "from core.views import CustomBaseViewSet\n"
                "class DeviceViewSet(CustomBaseViewSet):\n"
                "    permission_classes = [IsAuthenticated]\n"
                "    pagination_class = object\n",
                encoding="utf-8",
            )
            subprocess.run(["git", "-C", str(work), "add", "-A"], check=True)
            subprocess.run(["git", "-C", str(work), "commit", "-m", "base"], check=True, capture_output=True)
            base_sha = subprocess.run(["git", "-C", str(work), "rev-parse", "HEAD"], check=True, capture_output=True, text=True).stdout.strip()

            (work / "app" / "api.py").write_text(
                "from rest_framework.permissions import AllowAny\n"
                "from core.views import CustomBaseViewSet\n"
                "class DeviceViewSet(CustomBaseViewSet):\n"
                "    permission_classes = [AllowAny]\n"
                "    pagination_class = None\n",
                encoding="utf-8",
            )
            subprocess.run(["git", "-C", str(work), "add", "-A"], check=True)
            subprocess.run(["git", "-C", str(work), "commit", "-m", "head"], check=True, capture_output=True)
            head_sha = subprocess.run(["git", "-C", str(work), "rev-parse", "HEAD"], check=True, capture_output=True, text=True).stdout.strip()

            # Passing work/.git directly exercises bare-style git dir resolution without network/pack subprocesses.
            bare = work / ".git"

            ds_path = root / "dataset.jsonl"
            ds_path.write_text(
                json.dumps({
                    "repo": "inventree/InvenTree",
                    "pr_number": 9001,
                    "track": "track_b_targeted",
                    "cohort": "inventree_targeted",
                    "title": "Relax device permission",
                    "base_sha": base_sha,
                    "head_sha": head_sha,
                    "merge_commit_sha": head_sha,
                }) + "\n",
                encoding="utf-8",
            )

            out_sf = root / "sf.jsonl"
            out_v2 = root / "v2.jsonl"
            res_sf = run_branch_report_batch(
                [ds_path],
                output_path=out_sf,
                local_repos={"inventree/InvenTree": bare},
                disable_cross_file_resolution=True,
                resume=False,
            )
            res_v2 = run_branch_report_batch(
                [ds_path],
                output_path=out_v2,
                local_repos={"inventree/InvenTree": bare},
                disable_cross_file_resolution=False,
                resume=False,
            )
            self.assertEqual(res_sf["ok_prs"], 1)
            self.assertEqual(res_v2["ok_prs"], 1)

            sf_rows = [json.loads(line) for line in out_sf.read_text(encoding="utf-8").splitlines() if line.strip()]
            v2_rows = [json.loads(line) for line in out_v2.read_text(encoding="utf-8").splitlines() if line.strip()]
            v2_report = build_v2_validation_report(v2_rows, single_file_reports=sf_rows)
            self.assertEqual(v2_report["schema_version"], V2_VALIDATION_REPORT_SCHEMA_VERSION)
            ab = v2_report["framework_resolution"]["ab_vs_single_file"]["overall"]
            self.assertGreater(ab["unlisted_classes_before"], ab["unlisted_classes_after"])
            self.assertGreater(ab["mfc_outcomes_drop"], 0)
            self.assertGreaterEqual(ab["mfc_converted_to_hit"], 1)
            self.assertEqual(len(v2_report["preset_distinction"]["pairwise"]), 6)

            md = render_v2_validation_markdown(v2_report)
            self.assertIn("零配置跨文件基类解析与盲区压降", md)
            self.assertIn("四套 DRF 场景预设区分度检验", md)

    def test_v22_validation_report_multipack_zero_misactivation_and_conservation(self) -> None:
        self.assertEqual(infer_cohort_label("Netflix/dispatch", "track_a_random"), "dispatch_random")
        self.assertEqual(infer_cohort_label("Netflix/dispatch", "track_b_targeted"), "dispatch_targeted")
        self.assertEqual(infer_cohort_label("polarsource/polar", "track_a_random"), "polar_random")
        self.assertEqual(infer_cohort_label("polarsource/polar", "track_b_targeted"), "polar_targeted")

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            work = root / "polar_work"
            work.mkdir()
            subprocess.run(["git", "init", str(work)], check=True, capture_output=True)
            subprocess.run(["git", "-C", str(work), "config", "user.name", "Test"], check=True)
            subprocess.run(["git", "-C", str(work), "config", "user.email", "test@example.com"], check=True)

            (work / "server").mkdir()
            (work / "server" / "pyproject.toml").write_text(
                '[project]\nname = "polar"\ndependencies = [\n'
                '  "fastapi>=0.115",\n'
                '  "pydantic>=2.7",\n'
                '  "sqlalchemy>=2.0",\n'
                '  "alembic>=1.13",\n'
                '  "dramatiq>=1.17",\n'
                ']\n',
                encoding="utf-8",
            )
            (work / "server" / "alembic" / "versions").mkdir(parents=True)
            (work / "server" / "routes.py").write_text(
                "from fastapi import APIRouter, Depends\n"
                "router = APIRouter()\n"
                "def get_current_user():\n"
                "    return object()\n"
                "@router.get('/items')\n"
                "async def list_items(user=Depends(get_current_user)):\n"
                "    return []\n",
                encoding="utf-8",
            )
            subprocess.run(["git", "-C", str(work), "add", "-A"], check=True)
            subprocess.run(["git", "-C", str(work), "commit", "-m", "base"], check=True, capture_output=True)
            base_sha = _git(work, "rev-parse", "HEAD")

            (work / "server" / "routes.py").write_text(
                "from fastapi import APIRouter\n"
                "router = APIRouter()\n"
                "@router.get('/items')\n"
                "async def list_items():\n"
                "    return []\n",
                encoding="utf-8",
            )
            (work / "server" / "alembic" / "versions" / "0001_drop.py").write_text(
                "from alembic import op\n"
                "def upgrade():\n"
                "    op.drop_column('orders', 'legacy_code')\n"
                "def downgrade():\n"
                "    pass\n",
                encoding="utf-8",
            )
            subprocess.run(["git", "-C", str(work), "add", "-A"], check=True)
            subprocess.run(["git", "-C", str(work), "commit", "-m", "head"], check=True, capture_output=True)
            head_sha = _git(work, "rev-parse", "HEAD")

            ds_path = root / "polar.jsonl"
            ds_path.write_text(
                json.dumps({
                    "repo": "polarsource/polar",
                    "pr_number": 7001,
                    "track": "track_b_targeted",
                    "cohort": "polar_targeted",
                    "title": "Drop legacy column and remove route auth",
                    "base_sha": base_sha,
                    "head_sha": head_sha,
                    "merge_commit_sha": head_sha,
                }) + "\n",
                encoding="utf-8",
            )

            out_v22 = root / "v22.jsonl"
            res = run_branch_report_batch(
                [ds_path],
                output_path=out_v22,
                local_repos={"polarsource/polar": work / ".git"},
                resume=False,
            )
            self.assertEqual(res["ok_prs"], 1)
            rows = [json.loads(line) for line in out_v22.read_text(encoding="utf-8").splitlines() if line.strip()]

            # Pack-scoped rescoring under security_focus must respect active_packs (no DRF rules)
            sec_scored = score_rule_record(rows[0], {"preset": PRESET_SECURITY_FOCUS})
            self.assertEqual(
                sorted(sec_scored["active_packs"]),
                ["alembic", "fastapi", "pydantic", "python", "sqlalchemy", "workflow"],
            )
            self.assertTrue(sec_scored["gatekeeper_applied"])
            self.assertIn("auth.fastapi_auth_dependency_removed", sec_scored["gatekeeper_rule_ids"])

            # Hit slices must use rule-registry.v2 orthogonal metadata rather than "None"
            slices = extract_hit_slices(rows, research_only=True)
            for grp in slices["rule_groups"]:
                self.assertNotEqual(grp["rule_family"], "None")
                self.assertTrue(grp["pack"])

            report = build_v22_validation_report(rows)
            self.assertEqual(report["schema_version"], V22_VALIDATION_REPORT_SCHEMA_VERSION)
            self.assertTrue(report["stack_detection"]["zero_misactivation"]["passed"])
            self.assertEqual(report["stack_detection"]["zero_misactivation"]["forbidden_rule_outcomes_count"], 0)
            self.assertTrue(report["stack_detection"]["four_layer_conservation"]["passed"])
            self.assertEqual(report["active_stack_rule_count"], 34)
            self.assertGreaterEqual(report["v22_new_triggered_count"], 2)
            self.assertEqual(len(report["preset_distinction"]["pairwise"]), 6)

            polar_sd = report["stack_detection"]["by_repo"]["polarsource/polar"]
            self.assertIn("server/pyproject.toml", polar_sd["manifest_files"])
            self.assertTrue(any(d["package"] == "dramatiq" for d in polar_sd["top_unsupported_deps"]))

            md = render_v22_validation_markdown(report)
            self.assertIn("零配置栈探测、零误启用与未覆盖依赖披露", md)
            self.assertIn("21 条 FastAPI 生态新规则专项体检", md)
            self.assertEqual(infer_cohort_label("mealie-recipes/mealie", "track_a_random"), "mealie_random")
            self.assertEqual(infer_cohort_label("mealie-recipes/mealie", "track_b_targeted"), "mealie_targeted")


if __name__ == "__main__":
    unittest.main()
