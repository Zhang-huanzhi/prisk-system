"""Scoring, configuration presets, gatekeeper, and report export domain package."""

from .config import (
    CALIBRATED_ACTIVE_RULE_IDS,
    CONFIG_SCHEMA_VERSION,
    CONFIG_SNAPSHOT_SCHEMA_VERSION,
    DEFAULT_PRESET,
    HIGH_NOISE_DEFAULT_DISABLED_IDS,
    PRESET_BALANCED,
    PRESET_DAILY_REVIEW,
    PRESET_RELEASE_MIGRATION,
    PRESET_SECURITY_FOCUS,
    PRESETS,
    RULE_PARAM_SCHEMAS,
    build_config_snapshot,
    get_preset,
    list_presets,
    load_config_payload,
    normalize_audit_config,
)
from .gatekeeper import (
    apply_gatekeeper_lift,
    gatekeeper_rules,
    load_rule_registry,
    structural_gatekeeper_hits,
)
from .report_export import render_json_report, render_markdown_report
from .scorer import (
    SATURATION_ANCHOR,
    SCORING_MODEL,
    compute_saturation_score,
    score_rule_results,
    summed_rule_points,
)

__all__ = [
    "CALIBRATED_ACTIVE_RULE_IDS",
    "CONFIG_SCHEMA_VERSION",
    "CONFIG_SNAPSHOT_SCHEMA_VERSION",
    "DEFAULT_PRESET",
    "HIGH_NOISE_DEFAULT_DISABLED_IDS",
    "PRESET_BALANCED",
    "PRESET_DAILY_REVIEW",
    "PRESET_RELEASE_MIGRATION",
    "PRESET_SECURITY_FOCUS",
    "PRESETS",
    "RULE_PARAM_SCHEMAS",
    "SATURATION_ANCHOR",
    "SCORING_MODEL",
    "apply_gatekeeper_lift",
    "build_config_snapshot",
    "compute_saturation_score",
    "gatekeeper_rules",
    "get_preset",
    "list_presets",
    "load_config_payload",
    "load_rule_registry",
    "normalize_audit_config",
    "render_json_report",
    "render_markdown_report",
    "score_rule_results",
    "structural_gatekeeper_hits",
    "summed_rule_points",
]
