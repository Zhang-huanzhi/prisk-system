"""Unified single-source RuleRegistry merging rule-registry.v2 metadata with PackManifest bindings."""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Iterable

from ....paths import rule_registry_path
from .contracts import (
    BREAKING_IMPACTS,
    DOMAIN_LABELS,
    DOMAIN_ORDER,
    PACK_ID_PATTERN,
    QUALITY_ATTRS,
    RULE_DOMAINS,
    RULE_ID_PATTERN,
    GatekeeperHook,
    PackCollectorSpec,
    PackManifest,
    RuleParamSpec,
    RuntimeRuleBinding,
    rule_domain,
)
from .pack_registry import PackRegistry


_ACTIVE_LIFECYCLES: frozenset[str] = frozenset({"implemented", "validated"})


@dataclass(frozen=True)
class RuleTriggerFeatureSpec:
    """Structured trigger feature definition sourced from rule-registry.json."""

    name: str
    source: str
    value_type: str
    operator: str
    threshold: Any = None
    required: bool = True

    def to_dict(self) -> dict[str, Any]:
        return {
            "name": self.name,
            "source": self.source,
            "value_type": self.value_type,
            "operator": self.operator,
            "threshold": self.threshold,
            "required": bool(self.required),
        }


@dataclass(frozen=True)
class RuleRationaleSpec:
    """Structured problem background and engineering rationale for a rule."""

    observed_problem: str
    why_worth_detecting: str
    expected_consequence: str
    coverage_gap: str
    value: str

    def to_dict(self) -> dict[str, str]:
        return {
            "observed_problem": self.observed_problem,
            "why_worth_detecting": self.why_worth_detecting,
            "expected_consequence": self.expected_consequence,
            "coverage_gap": self.coverage_gap,
            "value": self.value,
        }


@dataclass(frozen=True)
class RuleDefinitionSpec:
    """Structured detection specification and closed-set boundaries for a rule."""

    target: str
    trigger: str
    trigger_features: tuple[RuleTriggerFeatureSpec, ...]
    non_trigger: str
    inputs: tuple[str, ...]
    finding: str
    evidence_location: tuple[str, ...]
    context_slice: str
    impact_type: str

    def to_dict(self) -> dict[str, Any]:
        return {
            "target": self.target,
            "trigger": self.trigger,
            "trigger_features": [feature.to_dict() for feature in self.trigger_features],
            "non_trigger": self.non_trigger,
            "inputs": list(self.inputs),
            "finding": self.finding,
            "evidence_location": list(self.evidence_location),
            "context_slice": self.context_slice,
            "impact_type": self.impact_type,
        }


@dataclass(frozen=True)
class RuleBasisSpec:
    """Authoritative literature, security standard, or documentation references."""

    kind: str
    references: tuple[str, ...]

    def to_dict(self) -> dict[str, Any]:
        return {
            "kind": self.kind,
            "references": list(self.references),
        }


@dataclass(frozen=True)
class RuleLimitationsSpec:
    """Categorized false-positive, false-negative, and manual-review boundaries."""

    false_positive: str
    false_negative: str
    dynamic_language: str
    does_not_decide: str
    manual_review: str

    def to_dict(self) -> dict[str, str]:
        return {
            "false_positive": self.false_positive,
            "false_negative": self.false_negative,
            "dynamic_language": self.dynamic_language,
            "does_not_decide": self.does_not_decide,
            "manual_review": self.manual_review,
        }


@dataclass(frozen=True)
class RuleValidationObligationSpec:
    """Empirical and benchmark validation provenance recorded for a rule."""

    level: str
    method: str
    dataset: str
    oracle: str
    metrics: tuple[str, ...]
    acceptance_criteria: str
    unresolved_questions: tuple[str, ...]

    def to_dict(self) -> dict[str, Any]:
        return {
            "level": self.level,
            "method": self.method,
            "dataset": self.dataset,
            "oracle": self.oracle,
            "metrics": list(self.metrics),
            "acceptance_criteria": self.acceptance_criteria,
            "unresolved_questions": list(self.unresolved_questions),
        }


def _build_preset_membership(
    rule_id: str,
    presets: dict[str, dict[str, Any]] | None,
) -> dict[str, dict[str, Any]]:
    if not presets:
        return {}
    membership: dict[str, dict[str, Any]] = {}
    for preset_id, preset_cfg in presets.items():
        enabled = rule_id in (preset_cfg.get("enabled_rules") or ())
        weights = preset_cfg.get("rule_weights") or {}
        membership[preset_id] = {
            "enabled": enabled,
            "weight": int(weights.get(rule_id, 0)) if enabled else 0,
        }
    return membership


@dataclass(frozen=True)
class RuleSpec:
    """Canonical unified specification for one active runtime rule."""

    rule_id: str
    name: str
    domain: str
    rule_family: str
    lifecycle: str
    severity: str
    evidence_type: str
    evidence_types: tuple[str, ...]
    risk_nature: str | None
    dependency_level: str | None
    gatekeeper: bool
    gatekeeper_condition: str | None
    applicable_scope: str
    trigger: str
    limitations: str
    references: tuple[str, ...]
    suggested_action: str
    enabled_by_default: bool
    params: tuple[RuleParamSpec, ...]
    quality_attr: str = ""
    breaking_impact: str = "none"
    language: str = "python"
    pack: str = ""
    requires: tuple[str, ...] = ()
    version: str = "v1"
    owner: str = "Prisk-System"
    applicability: tuple[str, ...] = ()
    target_layer: tuple[str, ...] = ()
    rationale: RuleRationaleSpec = RuleRationaleSpec("", "", "", "", "")
    definition: RuleDefinitionSpec = RuleDefinitionSpec("", "", (), "", (), "", (), "", "")
    basis: RuleBasisSpec = RuleBasisSpec("", ())
    limitations_detail: RuleLimitationsSpec = RuleLimitationsSpec("", "", "", "", "")
    validation_obligation: RuleValidationObligationSpec = RuleValidationObligationSpec(
        "implementation_only", "", "", "", (), "", ()
    )

    def to_catalog_entry(
        self,
        *,
        default_weight: int = 0,
        enabled_override: bool | None = None,
        presets: dict[str, dict[str, Any]] | None = None,
    ) -> dict[str, Any]:
        return {
            "rule_id": self.rule_id,
            "name": self.name,
            "version": self.version,
            "owner": self.owner,
            "domain": self.domain,
            "domain_label": DOMAIN_LABELS.get(self.domain, self.domain),
            "rule_family": self.rule_family,
            "quality_attr": self.quality_attr,
            "breaking_impact": self.breaking_impact,
            "language": self.language,
            "pack": self.pack,
            "requires": list(self.requires),
            "lifecycle": self.lifecycle,
            "severity": self.severity,
            "evidence_type": self.evidence_type,
            "evidence_types": list(self.evidence_types),
            "risk_nature": self.risk_nature,
            "dependency_level": self.dependency_level,
            "applicability": list(self.applicability),
            "target_layer": list(self.target_layer),
            "gatekeeper": self.gatekeeper,
            "gatekeeper_condition": self.gatekeeper_condition,
            "trigger": self.trigger,
            "applicable_scope": self.applicable_scope,
            "suggested_action": self.suggested_action,
            "limitations": self.limitations,
            "references": list(self.references),
            "rationale": self.rationale.to_dict(),
            "definition": self.definition.to_dict(),
            "basis": self.basis.to_dict(),
            "limitations_detail": self.limitations_detail.to_dict(),
            "validation_obligation": self.validation_obligation.to_dict(),
            "default_weight": int(default_weight),
            "enabled_by_default": self.enabled_by_default if enabled_override is None else bool(enabled_override),
            "preset_membership": _build_preset_membership(self.rule_id, presets),
            "params": [param.to_dict() for param in self.params],
        }


def _compose_limitations(raw_limitations: Any) -> str:
    if isinstance(raw_limitations, str):
        return raw_limitations.strip()
    if not isinstance(raw_limitations, dict):
        return ""
    ordered_keys = ("false_positive", "false_negative", "dynamic_language", "does_not_decide", "manual_review")
    parts: list[str] = []
    for key in ordered_keys:
        text = str(raw_limitations.get(key) or "").strip()
        if text and text not in parts:
            parts.append(text)
    return " ".join(parts)


class RuleRegistry:
    """Single source of truth joining rule-registry.v2 metadata with PackRegistry bindings."""

    def __init__(
        self,
        *,
        registry_path: Path | None = None,
        pack_registry: PackRegistry | None = None,
        bindings: list[RuntimeRuleBinding] | None = None,
        collector_specs: list[PackCollectorSpec] | None = None,
        gatekeeper_hooks: list[GatekeeperHook] | None = None,
    ) -> None:
        source_path = registry_path or rule_registry_path()
        raw = json.loads(source_path.read_text(encoding="utf-8-sig"))
        active_json: dict[str, dict[str, Any]] = {}
        for item in raw.get("rules", []):
            if not isinstance(item, dict):
                continue
            rid = str(item.get("rule_id") or "")
            if item.get("lifecycle") in _ACTIVE_LIFECYCLES:
                if rid in active_json:
                    raise ValueError(f"规则登记册存在重复活跃规则 ID: {rid}")
                active_json[rid] = item

        if pack_registry is None:
            if bindings is None:
                raise ValueError("RuleRegistry 需要传入 pack_registry 或 bindings")
            # Synthesize a temporary PackRegistry from explicit bindings when used directly in isolation.
            grouped: dict[str, list[RuntimeRuleBinding]] = {}
            for binding in bindings:
                pack_id = binding.pack or str((active_json.get(binding.rule_id, {}).get("classification") or {}).get("pack") or "")
                if not pack_id:
                    raise ValueError(f"规则绑定 {binding.rule_id} 缺少 pack 归属")
                grouped.setdefault(pack_id, []).append(binding)
            manifests = [
                PackManifest(
                    pack_id=pid,
                    display_name=pid,
                    description=f"Synthetic pack {pid}",
                    bindings=tuple(pack_bindings),
                    collectors=tuple(collector_specs or ()) if idx == 0 else (),
                    gatekeeper_hooks=tuple(
                        hook for hook in (gatekeeper_hooks or ()) if any(b.rule_id == hook.rule_id for b in pack_bindings)
                    ),
                )
                for idx, (pid, pack_bindings) in enumerate(sorted(grouped.items()))
            ]
            pack_registry = PackRegistry(manifests)

        binding_list = list(pack_registry.all_bindings())
        binding_map: dict[str, RuntimeRuleBinding] = {}
        for binding in binding_list:
            if binding.rule_id in binding_map:
                raise ValueError(f"运行时规则绑定存在重复 ID: {binding.rule_id}")
            if not RULE_ID_PATTERN.fullmatch(binding.rule_id):
                raise ValueError(f"规则 ID 必须是两段 snake_case: {binding.rule_id}")
            if rule_domain(binding.rule_id) not in RULE_DOMAINS:
                raise ValueError(f"规则 domain 不在允许集合中: {binding.rule_id}")
            binding_map[binding.rule_id] = binding

        missing_bindings = sorted(set(active_json) - set(binding_map))
        extra_bindings = sorted(set(binding_map) - set(active_json))
        if missing_bindings or extra_bindings:
            raise ValueError(
                f"RuleRegistry 双向一致性校验失败: missing_bindings={missing_bindings}, extra_bindings={extra_bindings}"
            )

        specs: list[RuleSpec] = []
        for binding in binding_list:
            reg = active_json[binding.rule_id]
            cls = reg.get("classification") or {}
            quality_attr = str(cls.get("quality_attr") or "")
            breaking_impact = str(cls.get("breaking_impact") or "")
            language = str(cls.get("language") or "")
            reg_pack = str(cls.get("pack") or "")
            raw_requires = cls.get("requires")

            if quality_attr not in QUALITY_ATTRS:
                raise ValueError(f"规则 {binding.rule_id} 的 quality_attr 非法: {quality_attr!r}")
            if breaking_impact not in BREAKING_IMPACTS:
                raise ValueError(f"规则 {binding.rule_id} 的 breaking_impact 非法: {breaking_impact!r}")
            if not language or not PACK_ID_PATTERN.fullmatch(language):
                raise ValueError(f"规则 {binding.rule_id} 的 language 非法: {language!r}")
            if not reg_pack or not PACK_ID_PATTERN.fullmatch(reg_pack):
                raise ValueError(f"规则 {binding.rule_id} 的 pack 非法: {reg_pack!r}")
            if not isinstance(raw_requires, list):
                raise ValueError(f"规则 {binding.rule_id} 的 requires 必须是列表")
            requires_tuple = tuple(str(item) for item in raw_requires)
            if binding.pack != reg_pack:
                raise ValueError(
                    f"规则 {binding.rule_id} 归属不一致: manifest.pack={binding.pack!r}, json.pack={reg_pack!r}"
                )
            manifest = pack_registry.manifest(binding.pack)
            assert manifest is not None
            if tuple(sorted(requires_tuple)) != tuple(sorted(manifest.requires)):
                raise ValueError(
                    f"规则 {binding.rule_id} 的 requires 不一致: "
                    f"manifest={manifest.requires}, json={requires_tuple}"
                )

            rationale_raw = reg.get("rationale") or {}
            defn = reg.get("definition") or {}
            basis = reg.get("basis") or {}
            limitations_raw = reg.get("limitations") or {}
            validation_raw = reg.get("validation_obligation") or {}
            raw_ev_types = cls.get("evidence_type")
            if isinstance(raw_ev_types, list) and raw_ev_types:
                ev_tuple = tuple(str(item) for item in raw_ev_types)
            elif isinstance(raw_ev_types, str) and raw_ev_types:
                ev_tuple = (raw_ev_types,)
            else:
                ev_tuple = ("code_slice",)

            trigger_features = tuple(
                RuleTriggerFeatureSpec(
                    name=str(feat.get("name") or ""),
                    source=str(feat.get("source") or ""),
                    value_type=str(feat.get("value_type") or ""),
                    operator=str(feat.get("operator") or ""),
                    threshold=feat.get("threshold"),
                    required=bool(feat.get("required", True)),
                )
                for feat in (defn.get("trigger_features") or [])
                if isinstance(feat, dict)
            )
            references_tuple = tuple(str(r) for r in (basis.get("references") or []))
            limitations_detail = (
                RuleLimitationsSpec(
                    false_positive=str(limitations_raw.get("false_positive") or ""),
                    false_negative=str(limitations_raw.get("false_negative") or ""),
                    dynamic_language=str(limitations_raw.get("dynamic_language") or ""),
                    does_not_decide=str(limitations_raw.get("does_not_decide") or ""),
                    manual_review=str(limitations_raw.get("manual_review") or ""),
                )
                if isinstance(limitations_raw, dict)
                else RuleLimitationsSpec("", "", "", "", "")
            )

            specs.append(
                RuleSpec(
                    rule_id=binding.rule_id,
                    name=str(reg.get("name") or binding.rule_id),
                    version=str(reg.get("version") or "v1"),
                    owner=str(reg.get("owner") or "Prisk-System"),
                    domain=rule_domain(binding.rule_id),
                    rule_family=str(reg.get("rule_family") or ""),
                    quality_attr=quality_attr,
                    breaking_impact=breaking_impact,
                    language=language,
                    pack=reg_pack,
                    requires=requires_tuple,
                    lifecycle=str(reg.get("lifecycle") or "validated"),
                    severity=str(cls.get("severity") or "medium").lower(),
                    evidence_type=ev_tuple[0],
                    evidence_types=ev_tuple,
                    risk_nature=cls.get("risk_nature"),
                    dependency_level=cls.get("dependency_level"),
                    applicability=tuple(str(item) for item in (cls.get("applicability") or [])),
                    target_layer=tuple(str(item) for item in (cls.get("target_layer") or [])),
                    gatekeeper=bool(cls.get("gatekeeper", False)),
                    gatekeeper_condition=cls.get("gatekeeper_condition"),
                    applicable_scope=str(defn.get("target") or ""),
                    trigger=str(defn.get("trigger") or ""),
                    limitations=_compose_limitations(limitations_raw),
                    references=references_tuple,
                    rationale=RuleRationaleSpec(
                        observed_problem=str(rationale_raw.get("observed_problem") or ""),
                        why_worth_detecting=str(rationale_raw.get("why_worth_detecting") or ""),
                        expected_consequence=str(rationale_raw.get("expected_consequence") or ""),
                        coverage_gap=str(rationale_raw.get("coverage_gap") or ""),
                        value=str(rationale_raw.get("value") or ""),
                    ),
                    definition=RuleDefinitionSpec(
                        target=str(defn.get("target") or ""),
                        trigger=str(defn.get("trigger") or ""),
                        trigger_features=trigger_features,
                        non_trigger=str(defn.get("non_trigger") or ""),
                        inputs=tuple(str(item) for item in (defn.get("inputs") or [])),
                        finding=str(defn.get("finding") or ""),
                        evidence_location=tuple(str(item) for item in (defn.get("evidence_location") or [])),
                        context_slice=str(defn.get("context_slice") or ""),
                        impact_type=str(defn.get("impact_type") or ""),
                    ),
                    basis=RuleBasisSpec(
                        kind=str(basis.get("kind") or ""),
                        references=references_tuple,
                    ),
                    limitations_detail=limitations_detail,
                    validation_obligation=RuleValidationObligationSpec(
                        level=str(validation_raw.get("level") or "implementation_only"),
                        method=str(validation_raw.get("method") or ""),
                        dataset=str(validation_raw.get("dataset") or ""),
                        oracle=str(validation_raw.get("oracle") or ""),
                        metrics=tuple(str(item) for item in (validation_raw.get("metrics") or [])),
                        acceptance_criteria=str(validation_raw.get("acceptance_criteria") or ""),
                        unresolved_questions=tuple(
                            str(item) for item in (validation_raw.get("unresolved_questions") or [])
                        ),
                    ),
                    suggested_action=binding.suggested_action,
                    enabled_by_default=binding.enabled_by_default,
                    params=binding.params,
                )
            )

        self._pack_registry: PackRegistry = pack_registry
        self._specs: tuple[RuleSpec, ...] = tuple(specs)
        self._by_id: dict[str, RuleSpec] = {spec.rule_id: spec for spec in self._specs}

        # Every GatekeeperHook must point to an active rule marked gatekeeper=True.
        for hook in pack_registry.all_gatekeeper_hooks():
            spec = self._by_id.get(hook.rule_id)
            if spec is None or not spec.gatekeeper:
                raise ValueError(
                    f"GatekeeperHook 指向的规则未在登记册标记为 gatekeeper=true: {hook.rule_id}"
                )

    def pack_registry(self) -> PackRegistry:
        return self._pack_registry

    def active_pack_ids(self) -> tuple[str, ...]:
        return self._pack_registry.pack_ids()

    def rule_ids_for_packs(self, pack_ids: Iterable[str]) -> tuple[str, ...]:
        closed = set(self._pack_registry.expand_requires(pack_ids))
        return tuple(spec.rule_id for spec in self._specs if spec.pack in closed)

    def collector_specs(self) -> tuple[PackCollectorSpec, ...]:
        return self._pack_registry.all_collectors()

    def gatekeeper_hooks(self, *, enabled_rules: Iterable[str] | None = None) -> tuple[GatekeeperHook, ...]:
        return self._pack_registry.all_gatekeeper_hooks(enabled_rules=enabled_rules)

    def specs(self) -> tuple[RuleSpec, ...]:
        return self._specs

    def spec(self, rule_id: str) -> RuleSpec | None:
        return self._by_id.get(rule_id)

    def rule_ids(self) -> list[str]:
        return [spec.rule_id for spec in self._specs]

    def rule_id_set(self) -> frozenset[str]:
        return frozenset(self._by_id)

    def default_enabled_ids(self) -> list[str]:
        return [spec.rule_id for spec in self._specs if spec.enabled_by_default]

    def default_disabled_ids(self) -> frozenset[str]:
        return frozenset(spec.rule_id for spec in self._specs if not spec.enabled_by_default)

    def gatekeeper_specs(self) -> dict[str, RuleSpec]:
        return {spec.rule_id: spec for spec in self._specs if spec.gatekeeper}

    def param_schemas(self) -> dict[str, dict[str, tuple[type, int, int]]]:
        schemas: dict[str, dict[str, tuple[type, int, int]]] = {}
        for spec in self._specs:
            if spec.params:
                schemas[spec.rule_id] = {
                    param.name: (param.value_type, param.min_value, param.max_value)
                    for param in spec.params
                }
        return schemas

    def default_rule_thresholds(self) -> dict[str, dict[str, int]]:
        defaults: dict[str, dict[str, int]] = {}
        for spec in self._specs:
            if spec.params:
                defaults[spec.rule_id] = {param.name: param.default_value for param in spec.params}
        return defaults

    def rule_name(self, rule_id: str) -> str:
        spec = self._by_id.get(rule_id)
        return spec.name if spec is not None else rule_id

    def to_rule_entry(
        self,
        rule_id: str,
        *,
        default_weights: dict[str, int] | None = None,
        default_enabled: set[str] | None = None,
        presets: dict[str, dict[str, Any]] | None = None,
    ) -> dict[str, Any] | None:
        spec = self._by_id.get(rule_id)
        if spec is None:
            return None
        weights = default_weights or {}
        return spec.to_catalog_entry(
            default_weight=int(weights.get(spec.rule_id, 0)),
            enabled_override=(spec.rule_id in default_enabled) if default_enabled is not None else None,
            presets=presets,
        )

    def to_catalog(
        self,
        *,
        default_weights: dict[str, int] | None = None,
        default_enabled: set[str] | None = None,
        presets: dict[str, dict[str, Any]] | None = None,
    ) -> list[dict[str, Any]]:
        weights = default_weights or {}
        return [
            spec.to_catalog_entry(
                default_weight=int(weights.get(spec.rule_id, 0)),
                enabled_override=(spec.rule_id in default_enabled) if default_enabled is not None else None,
                presets=presets,
            )
            for spec in self._specs
        ]


__all__ = [
    "DOMAIN_LABELS",
    "DOMAIN_ORDER",
    "RULE_DOMAINS",
    "RuleBasisSpec",
    "RuleDefinitionSpec",
    "RuleLimitationsSpec",
    "RuleParamSpec",
    "RuleRationaleSpec",
    "RuleRegistry",
    "RuleSpec",
    "RuleTriggerFeatureSpec",
    "RuleValidationObligationSpec",
    "RuntimeRuleBinding",
    "rule_domain",
]
