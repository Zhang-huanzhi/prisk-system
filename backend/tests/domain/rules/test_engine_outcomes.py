"""Tests for the 24-rule catalog and three-state rule engine outcomes."""

from __future__ import annotations

import unittest

from prisk.domain.rules import (
    DOMAIN_LABELS,
    RULE_CATALOG,
    RULE_DOMAINS,
    RULE_ID_SET,
    RULE_SCHEMA_VERSION,
    enriched_rule_catalog,
    evaluate_rules,
    rule_domain,
    rule_name,
    validate_rule_catalog,
)


class RuleCatalogAndEngineTests(unittest.TestCase):
    def test_catalog_contains_exactly_57_active_research_rules(self) -> None:
        validate_rule_catalog()
        self.assertEqual(len(RULE_CATALOG), 57)
        self.assertEqual(len(RULE_ID_SET), 57)
        for rule in RULE_CATALOG:
            self.assertIn(rule_domain(rule["rule_id"]), RULE_DOMAINS)
            self.assertTrue(rule["name"])
            self.assertEqual(rule_name(rule["rule_id"]), rule["name"])
            self.assertIn(rule["domain"], DOMAIN_LABELS)

        enriched = enriched_rule_catalog()
        self.assertEqual(len(enriched), 57)
        gatekeepers = {r["rule_id"] for r in enriched if r["gatekeeper"]}
        self.assertEqual(
            gatekeepers,
            {
                "data.django_destructive_migration",
                "auth.drf_permission_policy_downgrade",
                "config.drf_global_settings_weakened",
                "auth.fastapi_auth_dependency_removed",
                "data.alembic_destructive_migration",
            },
        )

    def test_prior_stage_excluded_or_error_marks_enabled_rules_unanalyzed(self) -> None:
        for status in ("excluded", "error"):
            res = evaluate_rules({"status": status, "repo": "demo/repo", "pr_number": 1, "errors": []})
            self.assertEqual(res["schema_version"], RULE_SCHEMA_VERSION)
            self.assertEqual(res["status"], status)
            self.assertEqual(res["findings"], [])
            self.assertEqual(len(res["rule_outcomes"]), 57)
            for outcome in res["rule_outcomes"]:
                self.assertEqual(outcome["state"], "Unanalyzed")
                self.assertEqual(outcome["reasons"][0]["reason"], "prior_stage_unavailable")

    def test_empty_ok_stage04_never_fabricates_not_found_without_context(self) -> None:
        res = evaluate_rules({
            "schema_version": "prisk.structure.v2",
            "status": "ok",
            "repo": "demo/repo",
            "pr_number": 1,
            "files": [],
            "summary": {},
        })
        self.assertEqual(res["status"], "ok")
        self.assertEqual(res["findings"], [])
        self.assertEqual(len(res["rule_outcomes"]), 57)
        for outcome in res["rule_outcomes"]:
            self.assertEqual(outcome["state"], "Unanalyzed", outcome)

    def test_hit_outcome_matches_findings_exactly(self) -> None:
        record = {
            "schema_version": "prisk.structure.v2",
            "status": "ok",
            "repo": "demo/repo",
            "pr_number": 1,
            "files": [
                {
                    "path": "app/service.py",
                    "new_path": "app/service.py",
                    "status": "modified",
                    "role": "business",
                    "additions": 2,
                    "deletions": 0,
                    "binary": False,
                    "parse_status": {"head": "ok", "base": "ok", "file": "ok"},
                    "nodes": [
                        {
                            "side": "head",
                            "kind": "except_handler",
                            "node_id": "head:except_handler:f:1",
                            "qualified_name": "f",
                            "start_line": 4,
                            "end_line": 5,
                            "changed_lines": [4, 5],
                            "source_segment": "except ValueError:\n    pass",
                            "details": {
                                "exception_type": "ValueError",
                                "handler_type_names": ["ValueError"],
                                "handler_body_is_single_pass": True,
                                "ordinary_handler": True,
                            },
                        }
                    ],
                    "structural_changes": [],
                }
            ],
            "summary": {"files_changed": 1, "business_files": 1, "test_files": 0, "test_changed": False},
        }
        res = evaluate_rules(record)
        finding_ids = {f["rule_id"] for f in res["findings"]}
        outcome_map = {o["rule_id"]: o["state"] for o in res["rule_outcomes"]}
        self.assertIn("code.swallowed_exception", finding_ids)
        self.assertIn("workflow.test_collaboration_gap", finding_ids)
        for rid, state in outcome_map.items():
            if rid in finding_ids:
                self.assertEqual(state, "Hit")
            else:
                self.assertNotEqual(state, "Hit")


if __name__ == "__main__":
    unittest.main()
