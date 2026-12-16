"""Unified single-source RuleRegistry merging rule-registry.json metadata with runtime detector bindings."""

from __future__ import annotations

import json
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Callable, Literal

from ...paths import rule_registry_path


RULE_DOMAINS: frozenset[str] = frozenset({"api", "auth", "data", "config", "code", "workflow"})
DOMAIN_ORDER: tuple[str, ...] = ("api", "auth", "data", "config", "code", "workflow")
DOMAIN_LABELS: dict[str, str] = {
    "api": "接口行为",
    "auth": "认证与权限",
    "data": "数据与持久化",
    "config": "应用配置",
    "code": "代码结构",
    "workflow": "过程协同",
}
_RULE_ID_PATTERN = re.compile(r"^[a-z][a-z0-9_]*\.[a-z][a-z0-9_]*$")
_ACTIVE_LIFECYCLES: frozenset[str] = frozenset({"implemented", "validated"})

EvaluationMode = Literal["ast_trace", "smell_trace", "workflow"]


def rule_domain(rule_id: str) -> str:
    """Return the domain prefix encoded in a two-part snake_case rule ID."""
    return rule_id.split(".", 1)[0]


@dataclass(frozen=True)
class RuleParamSpec:
    """Runtime-tunable threshold parameter schema for a rule."""

    name: str
    value_type: type
    min_value: int
    max_value: int
    default_value: int

    def to_dict(self) -> dict[str, Any]:
        return {
            "name": self.name,
            "type": self.value_type.__name__,
            "min": self.min_value,
            "max": self.max_value,
            "default": self.default_value,
        }


@dataclass(frozen=True)
class RuntimeRuleBinding:
    """Runtime execution contract bound to a rule ID (no duplicated research metadata)."""

    rule_id: str
    evaluation_mode: EvaluationMode
    collector_group: str
    suggested_action: str
    enabled_by_default: bool = True
    params: tuple[RuleParamSpec, ...] = ()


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
    evaluation_mode: EvaluationMode
    collector_group: str
    enabled_by_default: bool
    params: tuple[RuleParamSpec, ...]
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


@dataclass(frozen=True)
class CollectorGroup:
    """Domain-level rule collector callable registered with RuleRegistry."""

    name: str
    kind: Literal["ast_domain", "code_domain", "workflow_domain"]
    collector: Callable[..., Any]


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
    """Single source of truth joining rule-registry.json metadata with runtime detector bindings."""

    def __init__(
        self,
        *,
        registry_path: Path | None = None,
        bindings: list[RuntimeRuleBinding] | None = None,
        collector_groups: list[CollectorGroup] | None = None,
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

        binding_list = bindings or []
        binding_map: dict[str, RuntimeRuleBinding] = {}
        for binding in binding_list:
            if binding.rule_id in binding_map:
                raise ValueError(f"运行时规则绑定存在重复 ID: {binding.rule_id}")
            if not _RULE_ID_PATTERN.fullmatch(binding.rule_id):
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
                    evaluation_mode=binding.evaluation_mode,
                    collector_group=binding.collector_group,
                    enabled_by_default=binding.enabled_by_default,
                    params=binding.params,
                )
            )

        self._specs: tuple[RuleSpec, ...] = tuple(specs)
        self._by_id: dict[str, RuleSpec] = {spec.rule_id: spec for spec in self._specs}
        self._collector_groups: tuple[CollectorGroup, ...] | None = (
            tuple(collector_groups) if collector_groups is not None else None
        )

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

    def collector_groups(self) -> tuple[CollectorGroup, ...]:
        if self._collector_groups is None:
            self._collector_groups = _load_default_collector_groups()
        return self._collector_groups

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


_DEFAULT_BINDINGS: list[RuntimeRuleBinding] = [
    # --- api (6) ---
    RuntimeRuleBinding(
        rule_id="api.drf_viewset_action_changed",
        evaluation_mode="ast_trace",
        collector_group="api",
        suggested_action="复核 router 是否登记该类，以及动作集合变化是否有意。命中不表示 URL 已变。",
    ),
    RuntimeRuleBinding(
        rule_id="api.drf_public_parameter_added",
        evaluation_mode="ast_trace",
        collector_group="api",
        suggested_action="复核路由登记、partial 更新与发布说明。命中不表示线上客户端已失败。",
    ),
    RuntimeRuleBinding(
        rule_id="api.drf_public_parameter_removed",
        evaluation_mode="ast_trace",
        collector_group="api",
        suggested_action="复核发布说明与继承链。命中不表示客户端已失败。",
    ),
    RuntimeRuleBinding(
        rule_id="api.django_url_pattern_changed",
        evaluation_mode="ast_trace",
        collector_group="api",
        suggested_action="复核路由删除或路径/视图/名称变更是否影响外部 API 契约，确认是否需要重定向或发布说明。纯新增路由不触发本规则。",
    ),
    RuntimeRuleBinding(
        rule_id="api.drf_serializer_fields_all_exposed",
        evaluation_mode="ast_trace",
        collector_group="api",
        suggested_action="将 Meta.fields = '__all__' 或空 Meta.exclude 改为显式字段白名单，防止后续模型新增敏感字段被自动暴露或批量赋值。",
    ),
    RuntimeRuleBinding(
        rule_id="api.drf_pagination_disabled",
        evaluation_mode="ast_trace",
        collector_group="api",
        suggested_action="复核该列表视图结果集规模是否有硬性上限，建议保留全局分页或配置受控分页类以防大表全量拉取导致 OOM。",
    ),
    # --- auth (7) ---
    RuntimeRuleBinding(
        rule_id="auth.django_csrf_exempt_added",
        evaluation_mode="ast_trace",
        collector_group="auth",
        suggested_action="复核豁免是否有意、方法是否改状态，以及是否还有其他来源校验。命中不表示跨站请求已发生。",
    ),
    RuntimeRuleBinding(
        rule_id="auth.drf_permission_policy_downgrade",
        evaluation_mode="ast_trace",
        collector_group="auth",
        suggested_action="复核全局默认与继承来的权限，以及该视图或 @action 是否对外公开。命中不表示请求已匿名可写。",
    ),
    RuntimeRuleBinding(
        rule_id="auth.drf_permission_decorator_removed",
        evaluation_mode="ast_trace",
        collector_group="auth",
        suggested_action="复核装饰器是否改成类属性、全局默认权限，以及该视图是否挂在 URL 上。命中不表示请求已越权。",
    ),
    RuntimeRuleBinding(
        rule_id="auth.drf_queryset_scope_tighten_bypassed",
        evaluation_mode="ast_trace",
        collector_group="auth",
        suggested_action="复核父类实现、permission_classes，以及该视图是否挂在路由上。命中不表示行已对外可见。",
    ),
    RuntimeRuleBinding(
        rule_id="auth.drf_authentication_bypassed",
        evaluation_mode="ast_trace",
        collector_group="auth",
        suggested_action="复核清空 authentication_classes 是否有意（切勿仅因绕过 CSRF 而关闭认证），并确认接口的公开访问与权限边界。",
    ),
    RuntimeRuleBinding(
        rule_id="auth.drf_throttle_bypassed",
        evaluation_mode="ast_trace",
        collector_group="auth",
        suggested_action="复核清空 throttle_classes 是否有网关层限流兜底，防止公开或高成本接口被暴力探测或刷爆资源。",
    ),
    RuntimeRuleBinding(
        rule_id="auth.drf_serializer_readonly_relaxed",
        evaluation_mode="ast_trace",
        collector_group="auth",
        suggested_action="复核被撤销只读保护的字段是否允许客户端通过 POST/PUT/PATCH 直接写入，防止对象属性级越权（BOPLA/Mass Assignment）。",
    ),
    # --- data (8) ---
    RuntimeRuleBinding(
        rule_id="data.django_raw_sql_execution",
        evaluation_mode="ast_trace",
        collector_group="data",
        suggested_action="复核调用位于迁移、管理命令还是请求处理，以及参数是序列还是拼进字符串。命中不是注入已经发生。",
    ),
    RuntimeRuleBinding(
        rule_id="data.django_destructive_migration",
        evaluation_mode="ast_trace",
        collector_group="data",
        suggested_action="复核迁移依赖、数据备份与是否另有数据迁移。命中不表示生产库已丢数据。",
    ),
    RuntimeRuleBinding(
        rule_id="data.django_non_null_constraint_tightened",
        evaluation_mode="ast_trace",
        collector_group="data",
        suggested_action="复核 default= 是否覆盖已有行，以及后端差异。看见 default= 记 NotFound。命中不表示迁移已失败。",
    ),
    RuntimeRuleBinding(
        rule_id="data.django_signal_receiver_leak",
        evaluation_mode="ast_trace",
        collector_group="data",
        suggested_action="复核接收器是函数还是绑定方法，以及连接是否在 ready()。命中不表示已重复执行。",
    ),
    RuntimeRuleBinding(
        rule_id="data.django_field_rename_without_db_column",
        evaluation_mode="ast_trace",
        collector_group="data",
        suggested_action="复核生成的迁移是 RenameField 还是 RemoveField+AddField。命中不表示列数据已丢失。",
    ),
    RuntimeRuleBinding(
        rule_id="data.django_irreversible_migration",
        evaluation_mode="ast_trace",
        collector_group="data",
        suggested_action="为 RunPython 补充 reverse_code（如 RunPython.noop 或逆向回滚函数）或为 RunSQL 补充 reverse_sql，确保发布可回滚。",
    ),
    RuntimeRuleBinding(
        rule_id="data.django_unique_constraint_added",
        evaluation_mode="ast_trace",
        collector_group="data",
        suggested_action="上线前先核查生产表是否存在重复历史数据，并评估大表创建唯一索引的锁表窗口或并发建索引方案。",
    ),
    RuntimeRuleBinding(
        rule_id="data.django_cascade_delete_introduced",
        evaluation_mode="ast_trace",
        collector_group="data",
        suggested_action="确认将外键删除保护策略改为 CASCADE 是否有意，防止删除父记录时意外级联清除关联业务数据。",
    ),
    # --- config (2) ---
    RuntimeRuleBinding(
        rule_id="config.django_sensitive_settings_changed",
        evaluation_mode="ast_trace",
        collector_group="config",
        suggested_action="复核该文件是开发默认还是生产模块。收紧方向不生成 Finding。命中不表示密钥已泄露。",
    ),
    RuntimeRuleBinding(
        rule_id="config.drf_global_settings_weakened",
        evaluation_mode="ast_trace",
        collector_group="config",
        suggested_action="复核 REST_FRAMEWORK 全局默认权限/认证/限流/分页及 CORS_ALLOW_ALL_ORIGINS 放宽是否仅限本地开发环境，避免影响生产全站接口。",
    ),
    # --- code (12) ---
    RuntimeRuleBinding(
        rule_id="code.swallowed_exception",
        evaluation_mode="smell_trace",
        collector_group="code",
        suggested_action="复核该分支是否应记录、恢复或重新抛出，并确认忽略是否明确。",
    ),
    RuntimeRuleBinding(
        rule_id="code.bare_exception",
        evaluation_mode="smell_trace",
        collector_group="code",
        suggested_action="复核捕获范围、处理体和执行边界；裸 except 与 BaseException 会捕获 KeyboardInterrupt 和 SystemExit。",
    ),
    RuntimeRuleBinding(
        rule_id="code.dynamic_execution",
        evaluation_mode="smell_trace",
        collector_group="code",
        suggested_action="复核动态代码的来源和调用绑定。",
    ),
    RuntimeRuleBinding(
        rule_id="code.unmanaged_open",
        evaluation_mode="smell_trace",
        collector_group="code",
        suggested_action="复核该 open 是否应由 with 关闭，或是否已有明确的关闭路径。",
    ),
    RuntimeRuleBinding(
        rule_id="code.deep_control_flow",
        evaluation_mode="smell_trace",
        collector_group="code",
        suggested_action="复核该嵌套是否应拆分；默认深度阈值为 4，可在运行时配置 rule_thresholds.max_depth（范围 2..10）调整。",
        params=(RuleParamSpec(name="max_depth", value_type=int, min_value=2, max_value=10, default_value=4),),
    ),
    RuntimeRuleBinding(
        rule_id="code.hardcoded_secret",
        evaluation_mode="smell_trace",
        collector_group="code",
        suggested_action="复核该字面量是示例、测试夹具还是应移出仓库的秘密；命中不是秘密已确认。",
        params=(RuleParamSpec(name="min_length", value_type=int, min_value=4, max_value=32, default_value=8),),
    ),
    RuntimeRuleBinding(
        rule_id="code.global_mutable_state",
        evaluation_mode="smell_trace",
        collector_group="code",
        suggested_action="已自动过滤 Django/DRF 声明式类属性、Meta 与迁移容器；复核此共享可变绑定或 global 语句是否跨请求串扰。",
        enabled_by_default=True,
    ),
    RuntimeRuleBinding(
        rule_id="code.assert_in_production",
        evaluation_mode="ast_trace",
        collector_group="code",
        suggested_action="复核该 assert 是否承担业务或权限校验，生产环境优化模式（python -O）下会被跳过。命中不表示优化已开启。",
    ),
    RuntimeRuleBinding(
        rule_id="code.mutable_default_argument",
        evaluation_mode="ast_trace",
        collector_group="code",
        suggested_action="复核默认参数是否在函数调用间共享状态并引发串扰，建议使用 None 作为默认值并在函数体内初始化。命中不表示已发生串扰。",
    ),
    RuntimeRuleBinding(
        rule_id="code.http_request_without_timeout",
        evaluation_mode="ast_trace",
        collector_group="code",
        suggested_action="为外部 HTTP 请求显式配置合理的连接与读取超时（如 timeout=(3, 10)），防止上游阻塞耗尽后端 Worker。",
    ),
    RuntimeRuleBinding(
        rule_id="code.tls_verification_disabled",
        evaluation_mode="ast_trace",
        collector_group="code",
        suggested_action="移除 verify=False / CERT_NONE / check_hostname=False 等禁用证书校验配置；如需信任内网证书，请配置显式 CA 证书路径。",
    ),
    RuntimeRuleBinding(
        rule_id="code.unsafe_subprocess_or_deserialization",
        evaluation_mode="ast_trace",
        collector_group="code",
        suggested_action="避免 shell=True、os.system 与 pickle/不安全 yaml.load；改用参数列表 subprocess.run([...], shell=False) 及 JSON / yaml.safe_load。",
    ),
    # --- workflow (1) ---
    RuntimeRuleBinding(
        rule_id="workflow.test_collaboration_gap",
        evaluation_mode="workflow",
        collector_group="workflow",
        suggested_action="复核这些生产代码路径是否仍有相应测试计划。本规则不判断已有测试是否足够。",
    ),
]

def _load_default_collector_groups() -> tuple[CollectorGroup, ...]:
    from .api import collect_api_findings
    from .auth import collect_auth_findings
    from .code import collect_code_findings
    from .config import collect_config_findings
    from .data import collect_data_findings
    from .workflow import collect_workflow_findings

    return (
        CollectorGroup(name="code", kind="code_domain", collector=collect_code_findings),
        CollectorGroup(name="data", kind="ast_domain", collector=collect_data_findings),
        CollectorGroup(name="auth", kind="ast_domain", collector=collect_auth_findings),
        CollectorGroup(name="api", kind="ast_domain", collector=collect_api_findings),
        CollectorGroup(name="config", kind="ast_domain", collector=collect_config_findings),
        CollectorGroup(name="workflow", kind="workflow_domain", collector=collect_workflow_findings),
    )


DEFAULT_RULE_REGISTRY = RuleRegistry(bindings=_DEFAULT_BINDINGS)
