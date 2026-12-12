"""Single-track runtime audit configuration, 4 calibrated presets, and deterministic config snapshots."""

from __future__ import annotations

import copy
import hashlib
import json
from pathlib import Path
from typing import Any

from ..rules.registry import DEFAULT_RULE_REGISTRY
from ..rules.workflow import COLLABORATION_RULE_ID


CONFIG_SCHEMA_VERSION = "config.v2"
CONFIG_SNAPSHOT_SCHEMA_VERSION = "config.snapshot.v2"

PRESET_BALANCED = "balanced"
PRESET_SECURITY_FOCUS = "security_focus"
PRESET_FRAMEWORK_UPGRADE = "framework_upgrade"
PRESET_DAILY_REVIEW = "daily_review"
DEFAULT_PRESET = PRESET_BALANCED

RULE_IDS: list[str] = DEFAULT_RULE_REGISTRY.rule_ids()
RULE_ID_SET: frozenset[str] = DEFAULT_RULE_REGISTRY.rule_id_set()
HIGH_NOISE_DEFAULT_DISABLED_IDS: frozenset[str] = DEFAULT_RULE_REGISTRY.default_disabled_ids()
CALIBRATED_ACTIVE_RULE_IDS: list[str] = DEFAULT_RULE_REGISTRY.default_enabled_ids()
RULE_PARAM_SCHEMAS: dict[str, dict[str, tuple[type, int, int]]] = DEFAULT_RULE_REGISTRY.param_schemas()

PRESETS: dict[str, dict[str, Any]] = {
    PRESET_BALANCED: {
        "preset": PRESET_BALANCED,
        "name": "均衡基线（校准）",
        "description": "启用全部 36 条活跃规则（含 DRF 纵深契约、Django 迁移与后端安全稳定性防线，已治理声明式属性噪音），兼顾安全性、框架契约与代码健康度",
        "enabled_rules": list(CALIBRATED_ACTIVE_RULE_IDS),
        "rule_weights": {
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
        },
        "thresholds": {"medium": 4, "high": 10},
        "rule_thresholds": DEFAULT_RULE_REGISTRY.default_rule_thresholds(),
    },
    PRESET_SECURITY_FOCUS: {
        "preset": PRESET_SECURITY_FOCUS,
        "name": "安全加固审查",
        "description": "聚焦权限/认证降级、RCE 与反序列化、TLS 校验禁用、全局安全配置放宽与凭据泄露等高危安全变更",
        "enabled_rules": list(CALIBRATED_ACTIVE_RULE_IDS),
        "rule_weights": {
            "api.drf_viewset_action_changed": 2,
            "api.drf_public_parameter_added": 1,
            "api.drf_public_parameter_removed": 1,
            "api.django_url_pattern_changed": 2,
            "api.drf_serializer_fields_all_exposed": 5,
            "api.drf_pagination_disabled": 3,
            "auth.django_csrf_exempt_added": 5,
            "auth.drf_permission_policy_downgrade": 5,
            "auth.drf_permission_decorator_removed": 5,
            "auth.drf_queryset_scope_tighten_bypassed": 5,
            "auth.drf_authentication_bypassed": 5,
            "auth.drf_throttle_bypassed": 4,
            "auth.drf_serializer_readonly_relaxed": 5,
            "data.django_raw_sql_execution": 5,
            "data.django_destructive_migration": 3,
            "data.django_non_null_constraint_tightened": 1,
            "data.django_signal_receiver_leak": 1,
            "data.django_field_rename_without_db_column": 1,
            "data.django_irreversible_migration": 2,
            "data.django_unique_constraint_added": 2,
            "data.django_cascade_delete_introduced": 3,
            "config.django_sensitive_settings_changed": 5,
            "config.drf_global_settings_weakened": 5,
            "code.swallowed_exception": 2,
            "code.bare_exception": 3,
            "code.dynamic_execution": 5,
            "code.unmanaged_open": 2,
            "code.deep_control_flow": 1,
            "code.hardcoded_secret": 5,
            "code.global_mutable_state": 1,
            "code.assert_in_production": 3,
            "code.mutable_default_argument": 1,
            "code.http_request_without_timeout": 3,
            "code.tls_verification_disabled": 5,
            "code.unsafe_subprocess_or_deserialization": 5,
            COLLABORATION_RULE_ID: 1,
        },
        "thresholds": {"medium": 4, "high": 10},
        "rule_thresholds": {
            "code.deep_control_flow": {"max_depth": 4},
            "code.hardcoded_secret": {"min_length": 6},
        },
    },
    PRESET_FRAMEWORK_UPGRADE: {
        "preset": PRESET_FRAMEWORK_UPGRADE,
        "name": "框架与迁移升级",
        "description": "聚焦破坏性/不可逆迁移、唯一约束锁表、外键级联删除、字段改名、URL 路由与 DRF 公开接口兼容性",
        "enabled_rules": list(CALIBRATED_ACTIVE_RULE_IDS),
        "rule_weights": {
            "api.drf_viewset_action_changed": 4,
            "api.drf_public_parameter_added": 4,
            "api.drf_public_parameter_removed": 5,
            "api.django_url_pattern_changed": 4,
            "api.drf_serializer_fields_all_exposed": 4,
            "api.drf_pagination_disabled": 4,
            "auth.django_csrf_exempt_added": 2,
            "auth.drf_permission_policy_downgrade": 3,
            "auth.drf_permission_decorator_removed": 2,
            "auth.drf_queryset_scope_tighten_bypassed": 2,
            "auth.drf_authentication_bypassed": 3,
            "auth.drf_throttle_bypassed": 2,
            "auth.drf_serializer_readonly_relaxed": 3,
            "data.django_raw_sql_execution": 3,
            "data.django_destructive_migration": 5,
            "data.django_non_null_constraint_tightened": 4,
            "data.django_signal_receiver_leak": 3,
            "data.django_field_rename_without_db_column": 4,
            "data.django_irreversible_migration": 4,
            "data.django_unique_constraint_added": 5,
            "data.django_cascade_delete_introduced": 5,
            "config.django_sensitive_settings_changed": 2,
            "config.drf_global_settings_weakened": 4,
            "code.swallowed_exception": 1,
            "code.bare_exception": 2,
            "code.dynamic_execution": 2,
            "code.unmanaged_open": 1,
            "code.deep_control_flow": 1,
            "code.hardcoded_secret": 2,
            "code.global_mutable_state": 1,
            "code.assert_in_production": 1,
            "code.mutable_default_argument": 1,
            "code.http_request_without_timeout": 3,
            "code.tls_verification_disabled": 2,
            "code.unsafe_subprocess_or_deserialization": 2,
            COLLABORATION_RULE_ID: 1,
        },
        "thresholds": {"medium": 4, "high": 10},
        "rule_thresholds": DEFAULT_RULE_REGISTRY.default_rule_thresholds(),
    },
    PRESET_DAILY_REVIEW: {
        "preset": PRESET_DAILY_REVIEW,
        "name": "日常代码合规",
        "description": "聚焦测试覆盖协同、外部请求超时、深层控制流、异常处理与全局/默认参数可变状态等日常代码健康度",
        "enabled_rules": list(CALIBRATED_ACTIVE_RULE_IDS),
        "rule_weights": {
            "api.drf_viewset_action_changed": 2,
            "api.drf_public_parameter_added": 1,
            "api.drf_public_parameter_removed": 2,
            "api.django_url_pattern_changed": 2,
            "api.drf_serializer_fields_all_exposed": 3,
            "api.drf_pagination_disabled": 3,
            "auth.django_csrf_exempt_added": 2,
            "auth.drf_permission_policy_downgrade": 2,
            "auth.drf_permission_decorator_removed": 2,
            "auth.drf_queryset_scope_tighten_bypassed": 2,
            "auth.drf_authentication_bypassed": 2,
            "auth.drf_throttle_bypassed": 2,
            "auth.drf_serializer_readonly_relaxed": 2,
            "data.django_raw_sql_execution": 2,
            "data.django_destructive_migration": 2,
            "data.django_non_null_constraint_tightened": 2,
            "data.django_signal_receiver_leak": 2,
            "data.django_field_rename_without_db_column": 2,
            "data.django_irreversible_migration": 3,
            "data.django_unique_constraint_added": 2,
            "data.django_cascade_delete_introduced": 2,
            "config.django_sensitive_settings_changed": 2,
            "config.drf_global_settings_weakened": 3,
            "code.swallowed_exception": 4,
            "code.bare_exception": 4,
            "code.dynamic_execution": 2,
            "code.unmanaged_open": 3,
            "code.deep_control_flow": 4,
            "code.hardcoded_secret": 2,
            "code.global_mutable_state": 3,
            "code.assert_in_production": 3,
            "code.mutable_default_argument": 4,
            "code.http_request_without_timeout": 4,
            "code.tls_verification_disabled": 3,
            "code.unsafe_subprocess_or_deserialization": 3,
            COLLABORATION_RULE_ID: 3,
        },
        "thresholds": {"medium": 5, "high": 12},
        "rule_thresholds": {
            "code.deep_control_flow": {"max_depth": 3},
            "code.hardcoded_secret": {"min_length": 8},
        },
    },
}


def get_preset(preset_name: str) -> dict[str, Any]:
    """Return a deep copy of a named preset."""
    if preset_name not in PRESETS:
        raise ValueError(f"未知预设: {preset_name}，可用预设: {sorted(PRESETS.keys())}")
    return copy.deepcopy(PRESETS[preset_name])


def list_presets() -> list[dict[str, Any]]:
    """Return full metadata for all 4 calibrated presets."""
    return [
        {
            "preset": item["preset"],
            "name": item["name"],
            "description": item["description"],
            "enabled_rule_count": len(item["enabled_rules"]),
            "enabled_rules": list(item["enabled_rules"]),
            "rule_weights": copy.deepcopy(item["rule_weights"]),
            "thresholds": copy.deepcopy(item["thresholds"]),
            "rule_thresholds": copy.deepcopy(item["rule_thresholds"]),
        }
        for item in PRESETS.values()
    ]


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


def _validate_rule_thresholds(rule_thresholds: dict[str, Any]) -> dict[str, dict[str, Any]]:
    validated: dict[str, dict[str, Any]] = {}
    for rule_id, params in rule_thresholds.items():
        if rule_id not in RULE_ID_SET:
            raise ValueError(f"rule_thresholds 包含未知规则: {rule_id}")
        if not isinstance(params, dict):
            raise ValueError(f"规则 {rule_id} 的参数配置必须是字典")
        schema = RULE_PARAM_SCHEMAS.get(rule_id, {})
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
        validated[rule_id] = val_params
    return validated


def normalize_audit_config(
    config: dict[str, Any] | None,
    default_preset: str = DEFAULT_PRESET,
) -> dict[str, Any]:
    """Validate and normalize single-track runtime audit configuration (defaults to ``balanced``)."""
    supplied = config or {}
    preset_name = str(supplied.get("preset") or default_preset)
    base_preset = get_preset(preset_name)

    enabled_rules = supplied.get("enabled_rules", base_preset["enabled_rules"])
    if not isinstance(enabled_rules, list):
        raise ValueError("enabled_rules 必须是列表")
    for rule_id in enabled_rules:
        if rule_id not in RULE_ID_SET:
            raise ValueError(f"enabled_rules 包含未知规则: {rule_id}")
    enabled_unique = list(dict.fromkeys(enabled_rules))

    supplied_weights = supplied.get("rule_weights") or {}
    weights = {**base_preset["rule_weights"], **supplied_weights}
    for rule_id, weight in weights.items():
        if rule_id not in RULE_ID_SET:
            raise ValueError(f"rule_weights 包含未知规则: {rule_id}")
        if not isinstance(weight, int) or isinstance(weight, bool) or not 0 <= weight <= 5:
            raise ValueError(f"规则权重必须是 0 到 5 的整数: {rule_id}={weight}")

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
    merged_rule_thresholds = {**base_rule_thresholds}
    for r_id, p_dict in supplied_rule_thresholds.items():
        if not isinstance(p_dict, dict):
            raise ValueError(f"规则 {r_id} 的参数配置必须是字典")
        merged_rule_thresholds.setdefault(r_id, {}).update(p_dict)
    validated_rule_thresholds = _validate_rule_thresholds(merged_rule_thresholds)

    return {
        "schema_version": CONFIG_SCHEMA_VERSION,
        "preset": preset_name,
        "enabled_rules": enabled_unique,
        "rule_weights": weights,
        "thresholds": {"medium": medium, "high": high},
        "rule_thresholds": validated_rule_thresholds,
    }


def build_config_snapshot(
    config: dict[str, Any] | None,
    default_preset: str = DEFAULT_PRESET,
) -> dict[str, Any]:
    """Build a self-contained reproducible config snapshot with deterministic SHA-256 digest."""
    supplied = config or {}
    normalized = normalize_audit_config(supplied, default_preset=default_preset)
    preset_name = normalized["preset"]
    base_preset = get_preset(preset_name)
    effective_rule_thresholds = normalized["rule_thresholds"]

    enabled_rules = list(normalized["enabled_rules"])
    enabled_set = set(enabled_rules)
    disabled_rules = [rule_id for rule_id in RULE_IDS if rule_id not in enabled_set]

    customized = (
        enabled_set != set(base_preset["enabled_rules"])
        or normalized["rule_weights"] != base_preset["rule_weights"]
        or normalized["thresholds"] != base_preset["thresholds"]
        or effective_rule_thresholds != base_preset.get("rule_thresholds", {})
    )

    canonical_payload = {
        "schema_version": CONFIG_SNAPSHOT_SCHEMA_VERSION,
        "enabled_rules": sorted(enabled_rules),
        "rule_weights": {k: int(normalized["rule_weights"][k]) for k in sorted(normalized["rule_weights"])},
        "thresholds": {
            "medium": int(normalized["thresholds"]["medium"]),
            "high": int(normalized["thresholds"]["high"]),
        },
        "rule_thresholds": {
            r_id: {pk: effective_rule_thresholds[r_id][pk] for pk in sorted(effective_rule_thresholds[r_id])}
            for r_id in sorted(effective_rule_thresholds)
        },
    }
    canonical_bytes = json.dumps(canonical_payload, sort_keys=True, separators=(",", ":")).encode("utf-8")
    config_digest = hashlib.sha256(canonical_bytes).hexdigest()[:16]

    return {
        "schema_version": CONFIG_SNAPSHOT_SCHEMA_VERSION,
        "preset": preset_name,
        "preset_name": base_preset["name"],
        "customized": customized,
        "config_digest": config_digest,
        "enabled_rule_count": len(enabled_rules),
        "disabled_rule_count": len(disabled_rules),
        "enabled_rules": enabled_rules,
        "disabled_rules": disabled_rules,
        "rule_weights": copy.deepcopy(normalized["rule_weights"]),
        "thresholds": copy.deepcopy(normalized["thresholds"]),
        "rule_thresholds": copy.deepcopy(effective_rule_thresholds),
    }
