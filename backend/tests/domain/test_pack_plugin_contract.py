"""Plugin contract tests proving new packs work without modifying core engine files."""

from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path
from typing import Any

from prisk.domain.ports import SourceAccessError
from prisk.domain.rules import (
    DEFAULT_PACK_REGISTRY,
    DEFAULT_RULE_REGISTRY,
    CollectorBatchResult,
    PackCollectorSpec,
    PackManifest,
    PackRegistry,
    RuleRegistry,
    RuntimeRuleBinding,
    resolve_active_packs,
)
from prisk.domain.rules.core.engine import evaluate_rules as core_evaluate_rules
from prisk.domain.scoring.config import (
    CONFIG_SNAPSHOT_SCHEMA_VERSION,
    PRESET_BALANCED,
    PRESET_DAILY_REVIEW,
    PRESET_RELEASE_MIGRATION,
    PRESET_SECURITY_FOCUS,
    build_config_snapshot,
    legacy_v2_config_digest,
    select_preset_config,
)
from prisk.domain.scoring.gatekeeper import apply_gatekeeper_lift


class _DummyGatekeeperHook:
    rule_id = "api.dummy_redline"

    def detect(self, structure_or_report: dict[str, Any]) -> list[dict[str, str]]:
        hits: list[dict[str, str]] = []
        for file_item in structure_or_report.get("files") or []:
            path = str(file_item.get("path") or "")
            for node in file_item.get("nodes") or []:
                if "DUMMY_REDLINE" in str(node.get("source_segment") or ""):
                    hits.append({
                        "rule_id": self.rule_id,
                        "path": path,
                        "node_id": str(node.get("node_id") or ""),
                        "operation": "dummy_redline",
                    })
        return hits


def _dummy_registry_payload() -> dict[str, Any]:
    def _card(
        rule_id: str,
        *,
        pack: str,
        requires: list[str],
        quality_attr: str,
        breaking_impact: str,
        gatekeeper: bool,
    ) -> dict[str, Any]:
        return {
            "rule_id": rule_id,
            "name": rule_id,
            "version": "v1",
            "rule_family": "backend_contract",
            "lifecycle": "implemented",
            "owner": "test",
            "classification": {
                "risk_nature": "pr_intrinsic",
                "dependency_level": "framework",
                "applicability": ["dummy"],
                "target_layer": ["ast_syntax"],
                "evidence_type": ["code_slice"],
                "severity": "High",
                "gatekeeper": gatekeeper,
                "gatekeeper_condition": "dummy redline" if gatekeeper else None,
                "quality_attr": quality_attr,
                "breaking_impact": breaking_impact,
                "language": "python",
                "pack": pack,
                "requires": requires,
            },
            "rationale": {
                "observed_problem": "p",
                "why_worth_detecting": "w",
                "expected_consequence": "e",
                "coverage_gap": "g",
                "value": "v",
            },
            "definition": {
                "target": "t",
                "trigger": "tr",
                "trigger_features": [],
                "non_trigger": "n",
                "inputs": ["head"],
                "finding": "f",
                "evidence_location": ["line"],
                "context_slice": "s",
                "impact_type": "pr_intrinsic_risk",
            },
            "basis": {"kind": "synthetic", "references": []},
            "limitations": {
                "false_positive": "none",
                "false_negative": "none",
                "dynamic_language": "none",
                "does_not_decide": "none",
                "manual_review": "none",
            },
            "validation_obligation": {
                "level": "implementation_only",
                "method": "unit_test",
                "dataset": "synthetic",
                "oracle": "manual",
                "metrics": [],
                "acceptance_criteria": "pass",
                "unresolved_questions": [],
            },
        }

    return {
        "schema_version": "rule-registry.v2",
        "rules": [
            _card(
                "code.dummy_base_check",
                pack="dummy_base",
                requires=[],
                quality_attr="reliability",
                breaking_impact="none",
                gatekeeper=False,
            ),
            _card(
                "api.dummy_redline",
                pack="dummy_pack",
                requires=["dummy_base"],
                quality_attr="security",
                breaking_impact="breaking",
                gatekeeper=True,
            ),
        ],
    }


def _collect_dummy_base(
    structure_record: dict[str, Any],
    enabled: set[str],
    *,
    rule_thresholds: dict[str, dict[str, Any]] | None = None,
) -> CollectorBatchResult:
    _ = rule_thresholds
    rid = "code.dummy_base_check"
    if rid not in enabled:
        return CollectorBatchResult(findings=[], gaps=[], traces={})
    files = structure_record.get("files") or []
    return CollectorBatchResult(
        findings=[],
        gaps=[],
        traces={rid: {"examined": len(files), "gaps": []}},
    )


def _collect_dummy_pack(
    structure_record: dict[str, Any],
    enabled: set[str],
    *,
    rule_thresholds: dict[str, dict[str, Any]] | None = None,
) -> CollectorBatchResult:
    _ = rule_thresholds
    rid = "api.dummy_redline"
    if rid not in enabled:
        return CollectorBatchResult(findings=[], gaps=[], traces={})
    findings: list[dict[str, Any]] = []
    examined = 0
    for file_item in structure_record.get("files") or []:
        path = str(file_item.get("path") or "")
        for node in file_item.get("nodes") or []:
            examined += 1
            if "DUMMY_REDLINE" in str(node.get("source_segment") or ""):
                findings.append({
                    "rule_id": rid,
                    "severity": "high",
                    "confidence": "structural",
                    "message": "dummy redline hit",
                    "impact_type": "pr_intrinsic_risk",
                    "evidence": [{"path": path, "node_id": node.get("node_id"), "lines": node.get("changed_lines") or []}],
                    "suggested_action": "review",
                })
    return CollectorBatchResult(
        findings=findings,
        gaps=[],
        traces={rid: {"examined": examined, "gaps": []}},
    )


class PackPluginContractTests(unittest.TestCase):
    def _build_dummy_registries(self, tmp_dir: str) -> tuple[PackRegistry, RuleRegistry]:
        reg_file = Path(tmp_dir) / "rule-registry.json"
        reg_file.write_text(json.dumps(_dummy_registry_payload()), encoding="utf-8")
        base_manifest = PackManifest(
            pack_id="dummy_base",
            display_name="Dummy Base",
            description="Synthetic dependency pack",
            bindings=(RuntimeRuleBinding(rule_id="code.dummy_base_check", suggested_action="ok"),),
            collectors=(PackCollectorSpec(name="dummy_base", collector=_collect_dummy_base),),
        )
        child_manifest = PackManifest(
            pack_id="dummy_pack",
            display_name="Dummy Pack",
            description="Synthetic plugin pack",
            requires=("dummy_base",),
            pypi_packages=("dummy-pkg",),
            import_markers=("dummy_pkg",),
            bindings=(RuntimeRuleBinding(rule_id="api.dummy_redline", suggested_action="fix"),),
            collectors=(PackCollectorSpec(name="dummy_pack", collector=_collect_dummy_pack),),
            gatekeeper_hooks=(_DummyGatekeeperHook(),),
        )
        pack_reg = PackRegistry([child_manifest, base_manifest])
        rule_reg = RuleRegistry(registry_path=reg_file, pack_registry=pack_reg)
        return pack_reg, rule_reg

    def test_requires_closure_and_topological_order(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            pack_reg, rule_reg = self._build_dummy_registries(tmp)
            self.assertEqual(pack_reg.pack_ids(), ("dummy_base", "dummy_pack"))
            self.assertEqual(pack_reg.expand_requires(["dummy_pack"]), ("dummy_base", "dummy_pack"))
            self.assertEqual(
                rule_reg.rule_ids_for_packs(["dummy_pack"]),
                ("code.dummy_base_check", "api.dummy_redline"),
            )
            self.assertEqual(rule_reg.spec("api.dummy_redline").pack, "dummy_pack")
            self.assertEqual(rule_reg.spec("api.dummy_redline").requires, ("dummy_base",))

    def test_cycle_and_missing_dependency_rejected(self) -> None:
        a = PackManifest(pack_id="pack_a", display_name="A", description="", requires=("pack_b",))
        b = PackManifest(pack_id="pack_b", display_name="B", description="", requires=("pack_a",))
        with self.assertRaises(ValueError):
            PackRegistry([a, b])
        orphan = PackManifest(pack_id="orphan", display_name="O", description="", requires=("missing",))
        with self.assertRaises(ValueError):
            PackRegistry([orphan])

    def test_pack_metadata_mismatch_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            payload = _dummy_registry_payload()
            payload["rules"][1]["classification"]["pack"] = "wrong_pack"
            reg_file = Path(tmp) / "rule-registry.json"
            reg_file.write_text(json.dumps(payload), encoding="utf-8")
            base_manifest = PackManifest(
                pack_id="dummy_base",
                display_name="Base",
                description="",
                bindings=(RuntimeRuleBinding(rule_id="code.dummy_base_check", suggested_action="ok"),),
            )
            child_manifest = PackManifest(
                pack_id="dummy_pack",
                display_name="Child",
                description="",
                requires=("dummy_base",),
                bindings=(RuntimeRuleBinding(rule_id="api.dummy_redline", suggested_action="fix"),),
            )
            with self.assertRaises(ValueError):
                RuleRegistry(registry_path=reg_file, pack_registry=PackRegistry([base_manifest, child_manifest]))

    def test_engine_three_state_outcomes_and_isolated_rules(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            _, rule_reg = self._build_dummy_registries(tmp)
            hit_record = {
                "status": "ok",
                "files": [{
                    "path": "app.py",
                    "parse_status": {"head": "ok"},
                    "nodes": [{"node_id": "h:1", "changed_lines": [1], "source_segment": "DUMMY_REDLINE = 1"}],
                }],
            }
            hit_res = core_evaluate_rules(hit_record, registry=rule_reg)
            outcomes = {item["rule_id"]: item["state"] for item in hit_res["rule_outcomes"]}
            self.assertEqual(outcomes, {"code.dummy_base_check": "NotFound", "api.dummy_redline": "Hit"})

            empty_record = {"status": "ok", "files": []}
            empty_res = core_evaluate_rules(empty_record, registry=rule_reg)
            empty_outcomes = {item["rule_id"]: item["state"] for item in empty_res["rule_outcomes"]}
            self.assertEqual(empty_outcomes, {"code.dummy_base_check": "Unanalyzed", "api.dummy_redline": "Unanalyzed"})
            # Default built-in rules never leak into an isolated plugin registry run.
            self.assertEqual(set(empty_outcomes), {"code.dummy_base_check", "api.dummy_redline"})

    def test_gatekeeper_hook_lifts_when_enabled_and_skips_when_disabled(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            _, rule_reg = self._build_dummy_registries(tmp)
            structure = {
                "files": [{
                    "path": "app.py",
                    "nodes": [{"node_id": "h:1", "changed_lines": [1], "source_segment": "DUMMY_REDLINE = 1"}],
                }],
            }
            level_on, basis_on = apply_gatekeeper_lift(
                risk_level="low",
                findings=[],
                structure_record=structure,
                enabled_rules={"api.dummy_redline"},
                rule_registry=rule_reg,
            )
            self.assertEqual(level_on, "high")
            self.assertTrue(basis_on["gatekeeper_lift"])
            self.assertEqual(basis_on["gatekeeper_structural_rule_ids"], ["api.dummy_redline"])

            level_off, basis_off = apply_gatekeeper_lift(
                risk_level="low",
                findings=[],
                structure_record=structure,
                enabled_rules={"code.dummy_base_check"},
                rule_registry=rule_reg,
            )
            self.assertEqual(level_off, "low")
            self.assertFalse(basis_off["gatekeeper_lift"])

    def test_pyproject_auto_detection_and_preset_selector_with_dummy_pack(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            pack_reg, rule_reg = self._build_dummy_registries(tmp)

            def make_loader(mapping: dict[str, str]):
                def loader(sha: str, rel_path: str) -> str:
                    _ = sha
                    if rel_path in mapping:
                        return mapping[rel_path]
                    raise SourceAccessError(rel_path)

                return loader

            # Root and backend/ pyproject.toml both auto-activate dummy_pack and transitively dummy_base.
            for manifest_path in ("pyproject.toml", "backend/pyproject.toml"):
                res = resolve_active_packs(
                    pack_reg,
                    head_sha="h",
                    source_loader=make_loader({manifest_path: '[project]\ndependencies = ["dummy-pkg>=1.0"]\n'}),
                    file_lister=lambda sha, max_depth=2, p=manifest_path: [p] if p.count("/") <= max_depth else [],
                )
                self.assertEqual(res.source, "manifest")
                self.assertEqual(res.active_packs, ("dummy_base", "dummy_pack"))
                self.assertEqual(res.excluded_by_stack, ())

                sec = select_preset_config(
                    PRESET_SECURITY_FOCUS,
                    active_packs=res.active_packs,
                    rule_registry=rule_reg,
                )
                self.assertIn("api.dummy_redline", sec["enabled_rules"])
                self.assertNotIn("code.dummy_base_check", sec["enabled_rules"])

            # When dummy_pack is NOT activated, its rules enter excluded_by_stack (not rule_outcomes/Unanalyzed).
            res_off = resolve_active_packs(
                pack_reg,
                explicit_packs=[],
                head_sha="h",
            )
            self.assertEqual(res_off.active_packs, ())
            self.assertEqual(set(res_off.excluded_by_stack), {"code.dummy_base_check", "api.dummy_redline"})
            snap_off = build_config_snapshot(
                {"preset": PRESET_BALANCED},
                active_packs=res_off.active_packs,
                pack_resolution=res_off.to_dict(),
                rule_registry=rule_reg,
            )
            self.assertEqual(snap_off["enabled_rules"], [])
            self.assertEqual(snap_off["excluded_by_stack_count"], 2)
            out_off = core_evaluate_rules(
                {"status": "ok", "files": []},
                {"enabled_rules": snap_off["enabled_rules"]},
                registry=rule_reg,
            )
            self.assertEqual(out_off["rule_outcomes"], [])

    def test_drf_preset_digests_unchanged_with_default_and_isolated_dummy_pack(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            _, dummy_rule_reg = self._build_dummy_registries(tmp)
            self.assertEqual(
                DEFAULT_PACK_REGISTRY.pack_ids(),
                ("python", "workflow", "alembic", "django", "drf", "fastapi", "pydantic", "sqlalchemy"),
            )
            self.assertEqual(len(DEFAULT_RULE_REGISTRY.specs()), 57)
            expected_legacy = {
                PRESET_BALANCED: "fbac90834798a647",
                PRESET_SECURITY_FOCUS: "1b07a11a578cd126",
                PRESET_RELEASE_MIGRATION: "7fa145da8c573a60",
                PRESET_DAILY_REVIEW: "91adc855f7f30d9e",
            }
            for preset_id, legacy_digest in expected_legacy.items():
                snap = build_config_snapshot(
                    {"preset": preset_id},
                    active_packs=("python", "workflow", "django", "drf"),
                )
                self.assertEqual(snap["schema_version"], CONFIG_SNAPSHOT_SCHEMA_VERSION)
                self.assertEqual(snap["legacy_v2_digest"], legacy_digest, preset_id)
                self.assertEqual(legacy_v2_config_digest(snap), legacy_digest, preset_id)

            # Adding an unactivated pack to a combined registry must NOT drift v3 config_digest either.
            combined_pack_reg = PackRegistry([
                *DEFAULT_PACK_REGISTRY.manifests(),
                *dummy_rule_reg.pack_registry().manifests(),
            ])
            combined_reg_path = Path(tmp) / "combined-registry.json"
            base_raw = json.loads(
                (Path(__file__).resolve().parents[3] / "backend" / "data" / "rules" / "rule-registry.json").read_text(
                    encoding="utf-8-sig"
                )
            )
            combined_raw = {
                "schema_version": "rule-registry.v2",
                "rules": [*base_raw["rules"], *_dummy_registry_payload()["rules"]],
            }
            combined_reg_path.write_text(json.dumps(combined_raw), encoding="utf-8")
            combined_rule_reg = RuleRegistry(registry_path=combined_reg_path, pack_registry=combined_pack_reg)

            for preset_id, legacy_digest in expected_legacy.items():
                base_snap = build_config_snapshot(
                    {"preset": preset_id},
                    active_packs=("python", "workflow", "django", "drf"),
                )
                ext_snap = build_config_snapshot(
                    {"preset": preset_id},
                    active_packs=("python", "workflow", "django", "drf"),
                    rule_registry=combined_rule_reg,
                )
                self.assertEqual(ext_snap["config_digest"], base_snap["config_digest"], preset_id)
                self.assertEqual(ext_snap["legacy_v2_digest"], legacy_digest, preset_id)


if __name__ == "__main__":
    unittest.main()
