"""Declarative PresetSelector runtime config, config.snapshot.v3, and v2.1 digest projection."""

from __future__ import annotations

import copy
import hashlib
import json
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Iterable

from ..rules import COLLABORATION_RULE_ID, DEFAULT_RULE_REGISTRY, RuleRegistry


CONFIG_SCHEMA_VERSION = "config.v2"
CONFIG_SNAPSHOT_SCHEMA_VERSION = "config.snapshot.v3"
LEGACY_CONFIG_SNAPSHOT_SCHEMA_VERSION = "config.snapshot.v2"

PRESET_BALANCED = "balanced"
PRESET_SECURITY_FOCUS = "security_focus"
PRESET_RELEASE_MIGRATION = "release_migration"
PRESET_DAILY_REVIEW = "daily_review"
DEFAULT_PRESET = PRESET_BALANCED

V2_1_BASELINE_PACKS: tuple[str, ...] = ("python", "workflow", "django", "drf")
V2_1_BASELINE_36_IDS: tuple[str, ...] = (
    "api.django_url_pattern_changed",
    "api.drf_pagination_disabled",
    "api.drf_public_parameter_added",
    "api.drf_public_parameter_removed",
    "api.drf_serializer_fields_all_exposed",
    "api.drf_viewset_action_changed",
    "auth.django_csrf_exempt_added",
    "auth.drf_authentication_bypassed",
    "auth.drf_permission_decorator_removed",
    "auth.drf_permission_policy_downgrade",
    "auth.drf_queryset_scope_tighten_bypassed",
    "auth.drf_serializer_readonly_relaxed",
    "auth.drf_throttle_bypassed",
    "code.assert_in_production",
    "code.bare_exception",
    "code.deep_control_flow",
    "code.dynamic_execution",
    "code.global_mutable_state",
    "code.hardcoded_secret",
    "code.http_request_without_timeout",
    "code.mutable_default_argument",
    "code.swallowed_exception",
    "code.tls_verification_disabled",
    "code.unmanaged_open",
    "code.unsafe_subprocess_or_deserialization",
    "config.django_sensitive_settings_changed",
    "config.drf_global_settings_weakened",
    "data.django_cascade_delete_introduced",
    "data.django_destructive_migration",
    "data.django_field_rename_without_db_column",
    "data.django_irreversible_migration",
    "data.django_non_null_constraint_tightened",
    "data.django_raw_sql_execution",
    "data.django_signal_receiver_leak",
    "data.django_unique_constraint_added",
    COLLABORATION_RULE_ID,
)
_V2_1_BASELINE_36_SET: frozenset[str] = frozenset(V2_1_BASELINE_36_IDS)
_V2_1_BASELINE_DEFAULT_THRESHOLDS: dict[str, dict[str, int]] = {
    "code.deep_control_flow": {"max_depth": 4},
    "code.hardcoded_secret": {"min_length": 8},
}

DEFAULT_WEIGHT_BY_SEVERITY: dict[str, int] = {
    "critical": 5,
    "high": 4,
    "medium": 3,
    "low": 2,
}

RULE_IDS: list[str] = DEFAULT_RULE_REGISTRY.rule_ids()
RULE_ID_SET: frozenset[str] = DEFAULT_RULE_REGISTRY.rule_id_set()
HIGH_NOISE_DEFAULT_DISABLED_IDS: frozenset[str] = DEFAULT_RULE_REGISTRY.default_disabled_ids()
CALIBRATED_ACTIVE_RULE_IDS: list[str] = DEFAULT_RULE_REGISTRY.default_enabled_ids()
RULE_PARAM_SCHEMAS: dict[str, dict[str, tuple[type, int, int]]] = DEFAULT_RULE_REGISTRY.param_schemas()


@dataclass(frozen=True)
class PresetSelector:
    """Declarative semantic selector operating strictly inside ``active_packs``."""

    preset: str
    name: str
    description: str
    match_all: bool = False
    match_domains: frozenset[str] = frozenset()
    match_quality_attrs: frozenset[str] = frozenset()
    match_breaking_impacts: frozenset[str] = frozenset()
    include_rules: frozenset[str] = frozenset()
    exclude_rules: frozenset[str] = frozenset()
    default_weight_by_severity: dict[str, int] = field(
        default_factory=lambda: dict(DEFAULT_WEIGHT_BY_SEVERITY)
    )
    rule_weights: dict[str, int] = field(default_factory=dict)
    thresholds: dict[str, int] = field(default_factory=lambda: {"medium": 30, "high": 65})
    rule_thresholds: dict[str, dict[str, int]] = field(default_factory=dict)


_BALANCED_WEIGHTS: dict[str, int] = {
    "api.drf_viewset_action_changed": 3,
    "api.drf_public_parameter_added": 2,
    "api.drf_public_parameter_removed": 3,
    "api.django_url_pattern_changed": 3,
    "api.drf_serializer_fields_all_exposed": 4,
    "api.drf_pagination_disabled": 3,
    "auth.django_csrf_exempt_added": 4,
    "auth.drf_permission_policy_downgrade": 5,
    "auth.drf_permission_decorator_removed": 4,
    "auth.drf_queryset_scope_tighten_bypassed": 4,
    "auth.drf_authentication_bypassed": 4,
    "auth.drf_throttle_bypassed": 3,
    "auth.drf_serializer_readonly_relaxed": 4,
    "data.django_raw_sql_execution": 4,
    "data.django_destructive_migration": 5,
    "data.django_non_null_constraint_tightened": 3,
    "data.django_signal_receiver_leak": 2,
    "data.django_field_rename_without_db_column": 3,
    "data.django_irreversible_migration": 3,
    "data.django_unique_constraint_added": 4,
    "data.django_cascade_delete_introduced": 4,
    "config.django_sensitive_settings_changed": 4,
    "config.drf_global_settings_weakened": 5,
    "code.swallowed_exception": 2,
    "code.bare_exception": 3,
    "code.dynamic_execution": 4,
    "code.unmanaged_open": 2,
    "code.deep_control_flow": 2,
    "code.hardcoded_secret": 4,
    "code.global_mutable_state": 2,
    "code.assert_in_production": 2,
    "code.mutable_default_argument": 2,
    "code.http_request_without_timeout": 4,
    "code.tls_verification_disabled": 4,
    "code.unsafe_subprocess_or_deserialization": 5,
    COLLABORATION_RULE_ID: 1,
}

_SECURITY_FOCUS_WEIGHTS: dict[str, int] = {
    "auth.django_csrf_exempt_added": 5,
    "auth.drf_permission_policy_downgrade": 5,
    "auth.drf_permission_decorator_removed": 5,
    "auth.drf_queryset_scope_tighten_bypassed": 5,
    "auth.drf_authentication_bypassed": 5,
    "auth.drf_throttle_bypassed": 4,
    "auth.drf_serializer_readonly_relaxed": 5,
    "config.django_sensitive_settings_changed": 5,
    "config.drf_global_settings_weakened": 5,
    "api.drf_serializer_fields_all_exposed": 5,
    "api.drf_pagination_disabled": 3,
    "data.django_raw_sql_execution": 5,
    "code.dynamic_execution": 5,
    "code.hardcoded_secret": 5,
    "code.tls_verification_disabled": 5,
    "code.unsafe_subprocess_or_deserialization": 5,
    "code.assert_in_production": 3,
    "code.http_request_without_timeout": 3,
}

_RELEASE_MIGRATION_WEIGHTS: dict[str, int] = {
    "data.django_destructive_migration": 5,
    "data.django_unique_constraint_added": 5,
    "data.django_cascade_delete_introduced": 5,
    "data.django_non_null_constraint_tightened": 4,
    "data.django_field_rename_without_db_column": 4,
    "data.django_irreversible_migration": 4,
    "data.django_raw_sql_execution": 3,
    "data.django_signal_receiver_leak": 3,
    "api.drf_public_parameter_removed": 5,
    "api.drf_viewset_action_changed": 4,
    "api.django_url_pattern_changed": 4,
    "api.drf_serializer_fields_all_exposed": 4,
    "api.drf_pagination_disabled": 4,
    "api.drf_public_parameter_added": 3,
    "config.drf_global_settings_weakened": 4,
    "config.django_sensitive_settings_changed": 3,
}

_DAILY_REVIEW_WEIGHTS: dict[str, int] = {
    "code.swallowed_exception": 4,
    "code.bare_exception": 4,
    "code.deep_control_flow": 4,
    "code.mutable_default_argument": 4,
    "code.http_request_without_timeout": 4,
    "code.unsafe_subprocess_or_deserialization": 4,
    "code.hardcoded_secret": 4,
    "code.unmanaged_open": 3,
    "code.global_mutable_state": 3,
    "code.assert_in_production": 3,
    "code.tls_verification_disabled": 3,
    "code.dynamic_execution": 3,
    COLLABORATION_RULE_ID: 3,
    "api.drf_serializer_fields_all_exposed": 3,
    "api.drf_pagination_disabled": 3,
    "auth.drf_permission_policy_downgrade": 4,
    "auth.drf_authentication_bypassed": 3,
    "auth.drf_serializer_readonly_relaxed": 3,
    "data.django_raw_sql_execution": 3,
    "data.django_signal_receiver_leak": 2,
}

PRESET_SELECTORS: dict[str, PresetSelector] = {
    PRESET_BALANCED: PresetSelector(
        preset=PRESET_BALANCED,
        name="均衡全量基线",
        description="启用当前激活规则包内的全部活跃规则，兼顾接口契约、鉴权防线、数据迁移与代码健康度，适合综合审查与默认 CI 门禁",
        match_all=True,
        rule_weights=_BALANCED_WEIGHTS,
        thresholds={"medium": 30, "high": 65},
        rule_thresholds={
            "code.deep_control_flow": {"max_depth": 4},
            "code.hardcoded_secret": {"min_length": 8},
        },
    ),
    PRESET_SECURITY_FOCUS: PresetSelector(
        preset=PRESET_SECURITY_FOCUS,
        name="安全与鉴权专项",
        description="筛选安全质量属性及认证/配置域规则（DRF 基线为 18 条），关闭迁移与常规代码风格噪音，收紧硬编码凭据长度阈值",
        match_domains=frozenset({"auth", "config"}),
        match_quality_attrs=frozenset({"security"}),
        include_rules=frozenset({
            "api.drf_pagination_disabled",
            "code.http_request_without_timeout",
        }),
        rule_weights=_SECURITY_FOCUS_WEIGHTS,
        thresholds={"medium": 25, "high": 55},
        rule_thresholds={
            "code.deep_control_flow": {"max_depth": 4},
            "code.hardcoded_secret": {"min_length": 6},
        },
    ),
    PRESET_RELEASE_MIGRATION: PresetSelector(
        preset=PRESET_RELEASE_MIGRATION,
        name="发布兼容与迁移护航",
        description="筛选数据/配置域与破坏性影响规则（DRF 基线为 16 条），关闭零散代码异味，聚焦上线破坏性变更",
        match_domains=frozenset({"data", "config"}),
        match_breaking_impacts=frozenset({"breaking"}),
        include_rules=frozenset({
            "api.drf_serializer_fields_all_exposed",
            "api.drf_pagination_disabled",
        }),
        rule_weights=_RELEASE_MIGRATION_WEIGHTS,
        thresholds={"medium": 30, "high": 60},
        rule_thresholds={
            "code.deep_control_flow": {"max_depth": 4},
            "code.hardcoded_secret": {"min_length": 8},
        },
    ),
    PRESET_DAILY_REVIEW: PresetSelector(
        preset=PRESET_DAILY_REVIEW,
        name="日常研发与代码健康",
        description="筛选代码结构与过程协同规则及既有高频研发陷阱（DRF 基线为 20 条），收紧控制流嵌套深度至 3",
        match_domains=frozenset({"code", "workflow"}),
        include_rules=frozenset({
            "api.drf_pagination_disabled",
            "api.drf_serializer_fields_all_exposed",
            "auth.drf_authentication_bypassed",
            "auth.drf_permission_policy_downgrade",
            "auth.drf_serializer_readonly_relaxed",
            "data.django_raw_sql_execution",
            "data.django_signal_receiver_leak",
        }),
        rule_weights=_DAILY_REVIEW_WEIGHTS,
        thresholds={"medium": 35, "high": 65},
        rule_thresholds={
            "code.deep_control_flow": {"max_depth": 3},
            "code.hardcoded_secret": {"min_length": 8},
        },
    ),
}


def _resolve_pool(
    rule_registry: RuleRegistry,
    active_packs: Iterable[str] | None,
) -> tuple[tuple[str, ...], list[Any]]:
    pack_registry = rule_registry.pack_registry()
    if active_packs is None:
        closed_packs = pack_registry.pack_ids()
    else:
        closed_packs = pack_registry.expand_requires([*pack_registry.always_on_packs(), *active_packs])
    closed_set = set(closed_packs)
    pool_specs = [spec for spec in rule_registry.specs() if spec.pack in closed_set]
    return closed_packs, pool_specs


def _default_rule_weight(selector: PresetSelector, spec: Any) -> int:
    if spec.rule_id in selector.rule_weights:
        return int(selector.rule_weights[spec.rule_id])
    sev = str(spec.severity or "medium").lower()
    fallback = selector.default_weight_by_severity.get(sev, DEFAULT_WEIGHT_BY_SEVERITY.get(sev, 3))
    return int(fallback)


def select_preset_config(
    preset_name: str,
    *,
    active_packs: Iterable[str] | None = None,
    rule_registry: RuleRegistry | None = None,
) -> dict[str, Any]:
    """Evaluate a declarative ``PresetSelector`` strictly within ``active_packs``."""
    if preset_name not in PRESET_SELECTORS:
        raise ValueError(f"未知预设: {preset_name}，可用预设: {sorted(PRESET_SELECTORS.keys())}")
    selector = PRESET_SELECTORS[preset_name]
    reg = rule_registry or DEFAULT_RULE_REGISTRY
    closed_packs, pool_specs = _resolve_pool(reg, active_packs)
    pool_ids = {spec.rule_id for spec in pool_specs}

    matched_ids: set[str] = set()
    for spec in pool_specs:
        if selector.match_all:
            matched_ids.add(spec.rule_id)
            continue
        if (
            spec.domain in selector.match_domains
            or spec.quality_attr in selector.match_quality_attrs
            or spec.breaking_impact in selector.match_breaking_impacts
        ):
            matched_ids.add(spec.rule_id)

    include_scoped = selector.include_rules & pool_ids
    exclude_scoped = selector.exclude_rules & pool_ids
    enabled_set = (matched_ids | include_scoped) - exclude_scoped
    enabled_rules = [spec.rule_id for spec in pool_specs if spec.rule_id in enabled_set]

    rule_weights = {
        spec.rule_id: (_default_rule_weight(selector, spec) if spec.rule_id in enabled_set else 0)
        for spec in pool_specs
    }

    default_thresholds = reg.default_rule_thresholds()
    rule_thresholds: dict[str, dict[str, int]] = {}
    for spec in pool_specs:
        if spec.rule_id not in default_thresholds:
            continue
        merged = dict(default_thresholds[spec.rule_id])
        if spec.rule_id in selector.rule_thresholds:
            merged.update(selector.rule_thresholds[spec.rule_id])
        rule_thresholds[spec.rule_id] = merged

    return {
        "preset": selector.preset,
        "name": selector.name,
        "description": selector.description,
        "active_packs": list(closed_packs),
        "enabled_rules": enabled_rules,
        "rule_weights": rule_weights,
        "thresholds": copy.deepcopy(selector.thresholds),
        "rule_thresholds": rule_thresholds,
    }


PRESETS: dict[str, dict[str, Any]] = {
    preset_id: select_preset_config(preset_id)
    for preset_id in PRESET_SELECTORS
}


def get_preset(
    preset_name: str,
    *,
    active_packs: Iterable[str] | None = None,
    rule_registry: RuleRegistry | None = None,
) -> dict[str, Any]:
    """Return a deep copy of a named preset evaluated for ``active_packs``."""
    return copy.deepcopy(
        select_preset_config(
            preset_name,
            active_packs=active_packs,
            rule_registry=rule_registry,
        )
    )


def list_presets(
    *,
    active_packs: Iterable[str] | None = None,
    rule_registry: RuleRegistry | None = None,
) -> list[dict[str, Any]]:
    """Return full metadata for all 4 declarative presets."""
    items: list[dict[str, Any]] = []
    for preset_id in PRESET_SELECTORS:
        cfg = select_preset_config(
            preset_id,
            active_packs=active_packs,
            rule_registry=rule_registry,
        )
        items.append({
            "preset": cfg["preset"],
            "name": cfg["name"],
            "description": cfg["description"],
            "enabled_rule_count": len(cfg["enabled_rules"]),
            "enabled_rules": list(cfg["enabled_rules"]),
            "rule_weights": copy.deepcopy(cfg["rule_weights"]),
            "thresholds": copy.deepcopy(cfg["thresholds"]),
            "rule_thresholds": copy.deepcopy(cfg["rule_thresholds"]),
        })
    return items


def load_config_payload(
    *,
    preset: str | None = None,
    config_path: Path | None = None,
) -> dict[str, Any] | None:
    """Merge an optional JSON config file with an optional CLI preset override."""
    payload: dict[str, Any] = {}
    if config_path is not None:
        loaded = json.loads(config_path.read_text(encoding="utf-8-sig"))
        if not isinstance(loaded, dict):
            raise ValueError("配置文件内容必须是 JSON 对象")
        payload.update(loaded)
    if preset is not None:
        payload["preset"] = preset
    return payload or None


def _validate_rule_thresholds(
    rule_thresholds: dict[str, Any],
    *,
    rule_id_set: frozenset[str],
    param_schemas: dict[str, dict[str, tuple[type, int, int]]],
    pool_ids: set[str],
) -> dict[str, dict[str, Any]]:
    validated: dict[str, dict[str, Any]] = {}
    for rule_id, params in rule_thresholds.items():
        if rule_id not in rule_id_set:
            raise ValueError(f"rule_thresholds 包含未知规则: {rule_id}")
        if not isinstance(params, dict):
            raise ValueError(f"规则 {rule_id} 的参数配置必须是字典")
        schema = param_schemas.get(rule_id, {})
        val_params: dict[str, Any] = {}
        for param_name, param_val in params.items():
            if param_name not in schema:
                raise ValueError(f"规则 {rule_id} 不支持参数: {param_name}")
            expected_type, min_v, max_v = schema[param_name]
            if not isinstance(param_val, expected_type) or isinstance(param_val, bool):
                raise ValueError(f"规则 {rule_id} 参数 {param_name} 类型必须为 {expected_type.__name__}")
            if not min_v <= param_val <= max_v:
                raise ValueError(f"规则 {rule_id} 参数 {param_name} 必须在 [{min_v}, {max_v}] 范围内，当前为 {param_val}")
            val_params[param_name] = param_val
        if rule_id in pool_ids:
            validated[rule_id] = val_params
    return validated


def _format_inactive_rule_error(rule_id: str, spec: Any, active_packs: Iterable[str], *, source: str) -> str:
    active_list = ", ".join(active_packs)
    return (
        f"{source} 启用了未激活规则包 {spec.pack!r} 的规则 {rule_id} "
        f"（当前 active_packs=[{active_list}]），请补充 --pack {spec.pack} 或在配置中启用该规则包"
    )


def _normalize_internal(
    config: dict[str, Any] | None,
    *,
    default_preset: str,
    active_packs: Iterable[str] | None,
    enable_rules: Iterable[str] | None,
    disable_rules: Iterable[str] | None,
    rule_registry: RuleRegistry | None,
) -> dict[str, Any]:
    reg = rule_registry or DEFAULT_RULE_REGISTRY
    known_ids = reg.rule_id_set()
    param_schemas = reg.param_schemas()

    supplied = config or {}
    preset_name = str(supplied.get("preset") or default_preset)
    base_preset = select_preset_config(
        preset_name,
        active_packs=active_packs,
        rule_registry=reg,
    )
    closed_packs = tuple(base_preset["active_packs"])
    pool_order = [spec.rule_id for spec in reg.specs() if spec.pack in set(closed_packs)]
    pool_ids = set(pool_order)

    # L2: Preset baseline inside active_packs
    preset_enabled_set = set(base_preset["enabled_rules"])

    # L3: Explicit enabled_rules from JSON config (reject unknown or inactive-pack rules)
    has_explicit_enabled = "enabled_rules" in supplied and supplied["enabled_rules"] is not None
    if has_explicit_enabled:
        raw_enabled = supplied["enabled_rules"]
        if not isinstance(raw_enabled, list):
            raise ValueError("enabled_rules 必须是列表")
        for rule_id in raw_enabled:
            if rule_id not in known_ids:
                raise ValueError(f"enabled_rules 包含未知规则: {rule_id}")
            if rule_id not in pool_ids:
                spec = reg.spec(rule_id)
                assert spec is not None
                raise ValueError(_format_inactive_rule_error(rule_id, spec, closed_packs, source="enabled_rules"))
        enabled_unique = list(dict.fromkeys(raw_enabled))
    else:
        enabled_unique = list(base_preset["enabled_rules"])

    # L4: Incremental rule enable/disable overrides (CLI --enable-rule / --disable-rule or API equivalents)
    combined_enable = list(enable_rules if enable_rules is not None else (supplied.get("enable_rules") or ()))
    combined_disable = list(disable_rules if disable_rules is not None else (supplied.get("disable_rules") or ()))
    if not isinstance(combined_enable, list) or not all(isinstance(r, str) for r in combined_enable):
        raise ValueError("enable_rules 必须是字符串列表")
    if not isinstance(combined_disable, list) or not all(isinstance(r, str) for r in combined_disable):
        raise ValueError("disable_rules 必须是字符串列表")

    for rule_id in combined_enable:
        if rule_id not in known_ids:
            raise ValueError(f"未知规则 ID: {rule_id}")
        if rule_id not in pool_ids:
            spec = reg.spec(rule_id)
            assert spec is not None
            raise ValueError(_format_inactive_rule_error(rule_id, spec, closed_packs, source="enable_rules"))
        if rule_id not in enabled_unique:
            enabled_unique.append(rule_id)

    for rule_id in combined_disable:
        if rule_id not in known_ids:
            raise ValueError(f"未知规则 ID: {rule_id}")
    disable_set = set(combined_disable)
    enabled_unique = [rule_id for rule_id in enabled_unique if rule_id not in disable_set]

    # L5: Weights (unknown rules rejected; known inactive-pack rules validated then ignored)
    supplied_weights = supplied.get("rule_weights") or {}
    if not isinstance(supplied_weights, dict):
        raise ValueError("rule_weights 必须是字典")
    weights: dict[str, int] = dict(base_preset["rule_weights"])
    for rule_id, weight in supplied_weights.items():
        if rule_id not in known_ids:
            raise ValueError(f"rule_weights 包含未知规则: {rule_id}")
        if not isinstance(weight, int) or isinstance(weight, bool) or not 0 <= weight <= 5:
            raise ValueError(f"规则权重必须是 0 到 5 的整数: {rule_id}={weight}")
        if rule_id in pool_ids:
            weights[rule_id] = weight

    # L5: Risk thresholds
    thresholds = {**base_preset["thresholds"], **(supplied.get("thresholds") or {})}
    medium = thresholds.get("medium")
    high = thresholds.get("high")
    if (
        not isinstance(medium, int)
        or isinstance(medium, bool)
        or not isinstance(high, int)
        or isinstance(high, bool)
        or not 0 <= medium < high <= 100
    ):
        raise ValueError("风险阈值需满足 0 ≤ medium < high ≤ 100")

    base_rule_thresholds = copy.deepcopy(base_preset.get("rule_thresholds", {}))
    supplied_rule_thresholds = supplied.get("rule_thresholds") or {}
    if not isinstance(supplied_rule_thresholds, dict):
        raise ValueError("rule_thresholds 必须是字典")
    merged_rule_thresholds = {**base_rule_thresholds}
    for r_id, p_dict in supplied_rule_thresholds.items():
        if not isinstance(p_dict, dict):
            raise ValueError(f"规则 {r_id} 的参数配置必须是字典")
        merged_rule_thresholds.setdefault(r_id, {}).update(p_dict)
    validated_rule_thresholds = _validate_rule_thresholds(
        merged_rule_thresholds,
        rule_id_set=known_ids,
        param_schemas=param_schemas,
        pool_ids=pool_ids,
    )

    # Breakdown of disabled rules strictly within active_packs
    enabled_set = set(enabled_unique)
    disabled_rules = [rule_id for rule_id in pool_order if rule_id not in enabled_set]
    excluded_by_preset = [
        rule_id for rule_id in disabled_rules if rule_id not in preset_enabled_set
    ]
    disabled_by_user = [
        rule_id for rule_id in disabled_rules if rule_id in preset_enabled_set
    ]

    return {
        "normalized": {
            "schema_version": CONFIG_SCHEMA_VERSION,
            "preset": preset_name,
            "active_packs": list(closed_packs),
            "enabled_rules": enabled_unique,
            "rule_weights": weights,
            "thresholds": {"medium": medium, "high": high},
            "rule_thresholds": validated_rule_thresholds,
        },
        "base_preset": base_preset,
        "pool_order": pool_order,
        "disabled_rules": disabled_rules,
        "excluded_by_preset": excluded_by_preset,
        "disabled_by_user": disabled_by_user,
    }


def normalize_audit_config(
    config: dict[str, Any] | None,
    default_preset: str = DEFAULT_PRESET,
    *,
    active_packs: Iterable[str] | None = None,
    enable_rules: Iterable[str] | None = None,
    disable_rules: Iterable[str] | None = None,
    rule_registry: RuleRegistry | None = None,
) -> dict[str, Any]:
    """Validate and normalize runtime audit configuration scoped to ``active_packs``."""
    return _normalize_internal(
        config,
        default_preset=default_preset,
        active_packs=active_packs,
        enable_rules=enable_rules,
        disable_rules=disable_rules,
        rule_registry=rule_registry,
    )["normalized"]


def legacy_v2_config_digest(snapshot: dict[str, Any]) -> str | None:
    """Project a v3 config snapshot back onto the frozen v2.1.0 36-rule digest space.

    Returns ``None`` when the snapshot enables any rule outside ``V2_1_BASELINE_36_IDS``
    or does not cover the 4-pack v2.1.0 DRF baseline.
    """
    enabled_rules = snapshot.get("enabled_rules") or []
    active_packs = set(snapshot.get("active_packs") or ())
    if not set(enabled_rules).issubset(_V2_1_BASELINE_36_SET):
        return None
    if active_packs and not set(V2_1_BASELINE_PACKS).issubset(active_packs):
        return None

    raw_weights = snapshot.get("rule_weights") or {}
    projected_weights = {
        rule_id: int(raw_weights.get(rule_id, 0))
        for rule_id in sorted(V2_1_BASELINE_36_IDS)
    }
    thresholds = snapshot.get("thresholds") or {"medium": 30, "high": 65}
    raw_rule_thresholds = snapshot.get("rule_thresholds") or {}
    projected_rule_thresholds: dict[str, dict[str, int]] = {}
    for rule_id, defaults in sorted(_V2_1_BASELINE_DEFAULT_THRESHOLDS.items()):
        merged = dict(defaults)
        if isinstance(raw_rule_thresholds.get(rule_id), dict):
            for key, val in raw_rule_thresholds[rule_id].items():
                merged[key] = int(val)
        projected_rule_thresholds[rule_id] = {k: merged[k] for k in sorted(merged)}

    canonical_payload = {
        "schema_version": LEGACY_CONFIG_SNAPSHOT_SCHEMA_VERSION,
        "enabled_rules": sorted(enabled_rules),
        "rule_weights": projected_weights,
        "thresholds": {
            "medium": int(thresholds["medium"]),
            "high": int(thresholds["high"]),
        },
        "rule_thresholds": projected_rule_thresholds,
    }
    canonical_bytes = json.dumps(canonical_payload, sort_keys=True, separators=(",", ":")).encode("utf-8")
    return hashlib.sha256(canonical_bytes).hexdigest()[:16]


def build_config_snapshot(
    config: dict[str, Any] | None,
    default_preset: str = DEFAULT_PRESET,
    *,
    active_packs: Iterable[str] | None = None,
    pack_resolution: dict[str, Any] | None = None,
    enable_rules: Iterable[str] | None = None,
    disable_rules: Iterable[str] | None = None,
    rule_registry: RuleRegistry | None = None,
) -> dict[str, Any]:
    """Build a forward-stable ``config.snapshot.v3`` with optional ``legacy_v2_digest``."""
    reg = rule_registry or DEFAULT_RULE_REGISTRY
    result = _normalize_internal(
        config,
        default_preset=default_preset,
        active_packs=active_packs,
        enable_rules=enable_rules,
        disable_rules=disable_rules,
        rule_registry=reg,
    )
    normalized = result["normalized"]
    base_preset = result["base_preset"]
    pool_order = result["pool_order"]
    disabled_rules = result["disabled_rules"]
    excluded_by_preset = result["excluded_by_preset"]
    disabled_by_user = result["disabled_by_user"]

    preset_name = normalized["preset"]
    closed_packs = list(normalized["active_packs"])
    closed_set = set(closed_packs)
    enabled_rules = list(normalized["enabled_rules"])
    enabled_set = set(enabled_rules)
    effective_rule_thresholds = normalized["rule_thresholds"]

    customized = (
        enabled_set != set(base_preset["enabled_rules"])
        or normalized["rule_weights"] != base_preset["rule_weights"]
        or normalized["thresholds"] != base_preset["thresholds"]
        or effective_rule_thresholds != base_preset.get("rule_thresholds", {})
    )

    canonical_payload = {
        "schema_version": CONFIG_SNAPSHOT_SCHEMA_VERSION,
        "active_packs": sorted(closed_packs),
        "enabled_rules": sorted(enabled_rules),
        "rule_weights": {k: int(normalized["rule_weights"][k]) for k in sorted(enabled_set)},
        "thresholds": {
            "medium": int(normalized["thresholds"]["medium"]),
            "high": int(normalized["thresholds"]["high"]),
        },
        "rule_thresholds": {
            r_id: {pk: effective_rule_thresholds[r_id][pk] for pk in sorted(effective_rule_thresholds[r_id])}
            for r_id in sorted(effective_rule_thresholds)
            if r_id in enabled_set
        },
    }
    canonical_bytes = json.dumps(canonical_payload, sort_keys=True, separators=(",", ":")).encode("utf-8")
    config_digest = hashlib.sha256(canonical_bytes).hexdigest()[:16]

    if pack_resolution is not None:
        resolution_source = str(pack_resolution.get("source") or "explicit")
        skipped_packs = list(pack_resolution.get("skipped_packs") or [])
        excluded_by_stack = list(pack_resolution.get("excluded_by_stack") or [])
        detected_unsupported_deps = list(pack_resolution.get("detected_unsupported_deps") or [])
    else:
        resolution_source = "explicit" if active_packs is not None else "default_all"
        skipped_packs = [pid for pid in reg.active_pack_ids() if pid not in closed_set]
        excluded_by_stack = [spec.rule_id for spec in reg.specs() if spec.pack not in closed_set]
        detected_unsupported_deps = []

    snapshot: dict[str, Any] = {
        "schema_version": CONFIG_SNAPSHOT_SCHEMA_VERSION,
        "preset": preset_name,
        "preset_name": base_preset["name"],
        "customized": customized,
        "config_digest": config_digest,
        "active_packs": closed_packs,
        "active_pack_rule_count": len(pool_order),
        "enabled_rule_count": len(enabled_rules),
        "disabled_rule_count": len(disabled_rules),
        "enabled_rules": enabled_rules,
        "disabled_rules": disabled_rules,
        "excluded_by_preset": excluded_by_preset,
        "disabled_by_user": disabled_by_user,
        "rule_weights": copy.deepcopy(normalized["rule_weights"]),
        "thresholds": copy.deepcopy(normalized["thresholds"]),
        "rule_thresholds": copy.deepcopy(effective_rule_thresholds),
        "pack_resolution_source": resolution_source,
        "skipped_packs": skipped_packs,
        "excluded_by_stack": excluded_by_stack,
        "excluded_by_stack_count": len(excluded_by_stack),
        "detected_unsupported_deps": detected_unsupported_deps,
    }
    snapshot["legacy_v2_digest"] = legacy_v2_config_digest(snapshot)
    return snapshot
