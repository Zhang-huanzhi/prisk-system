"""Rules domain public facade backed by DEFAULT_PACK_REGISTRY and DEFAULT_RULE_REGISTRY."""

from __future__ import annotations

from typing import Any

from .core import (
    BREAKING_IMPACT_LABELS,
    BREAKING_IMPACT_ORDER,
    BREAKING_IMPACTS,
    DOMAIN_LABELS,
    DOMAIN_ORDER,
    PACK_ID_PATTERN,
    QUALITY_ATTR_LABELS,
    QUALITY_ATTR_ORDER,
    QUALITY_ATTRS,
    RULE_DOMAINS,
    RULE_EVALUATION_SCHEMA_VERSION,
    RULE_ID_PATTERN,
    RULE_SCHEMA_VERSION,
    DEFAULT_MANIFEST_MAX_DEPTH,
    SOURCE_ALWAYS_ON_ONLY,
    SOURCE_CLI_OR_API,
    SOURCE_IMPORT_FALLBACK,
    SOURCE_MANIFEST,
    SOURCE_PROJECT_CONFIG,
    CollectorBatchResult,
    GatekeeperHook,
    PackCollectorFn,
    PackCollectorSpec,
    PackManifest,
    PackRegistry,
    PackResolution,
    RuleBasisSpec,
    RuleDefinitionSpec,
    RuleLimitationsSpec,
    RuleParamSpec,
    RuleRationaleSpec,
    RuleRegistry,
    RuleSpec,
    RuleTriggerFeatureSpec,
    RuleValidationObligationSpec,
    RuntimeRuleBinding,
    normalize_package_name,
    resolve_active_packs,
    rule_domain,
)
from .core.base import set_default_rule_lookup
from .core.catalog import (
    enriched_rule_catalog as _core_enriched_rule_catalog,
    enriched_rule_detail as _core_enriched_rule_detail,
    validate_rule_catalog as _core_validate_rule_catalog,
)
from .core.engine import evaluate_rules as _core_evaluate_rules
from .packs import PACK_MANIFESTS
from .packs.workflow.test_collaboration import COLLABORATION_RULE_ID


DEFAULT_PACK_REGISTRY = PackRegistry(PACK_MANIFESTS)
DEFAULT_RULE_REGISTRY = RuleRegistry(pack_registry=DEFAULT_PACK_REGISTRY)

RULE_CATALOG: list[dict[str, Any]] = DEFAULT_RULE_REGISTRY.to_catalog()
RULES_BY_ID: dict[str, dict[str, Any]] = {item["rule_id"]: item for item in RULE_CATALOG}
RULE_IDS: list[str] = DEFAULT_RULE_REGISTRY.rule_ids()
RULE_ID_SET: frozenset[str] = DEFAULT_RULE_REGISTRY.rule_id_set()

set_default_rule_lookup(lambda rid: RULES_BY_ID[rid])


def rule_name(rule_id: str) -> str:
    """Return the authoritative Chinese display name for a rule ID."""
    return DEFAULT_RULE_REGISTRY.rule_name(rule_id)


def validate_rule_catalog() -> None:
    """Validate registry uniqueness invariants."""
    _core_validate_rule_catalog(DEFAULT_RULE_REGISTRY)


def enriched_rule_catalog(
    *,
    default_weights: dict[str, int] | None = None,
    default_enabled: set[str] | None = None,
    presets: dict[str, dict[str, Any]] | None = None,
) -> list[dict[str, Any]]:
    """Return full API-ready metadata for all active rules from DEFAULT_RULE_REGISTRY."""
    return _core_enriched_rule_catalog(
        DEFAULT_RULE_REGISTRY,
        default_weights=default_weights,
        default_enabled=default_enabled,
        presets=presets,
    )


def enriched_rule_detail(
    rule_id: str,
    *,
    default_weights: dict[str, int] | None = None,
    default_enabled: set[str] | None = None,
    presets: dict[str, dict[str, Any]] | None = None,
) -> dict[str, Any] | None:
    """Return full API-ready rule card metadata for a single active rule, or None."""
    return _core_enriched_rule_detail(
        DEFAULT_RULE_REGISTRY,
        rule_id,
        default_weights=default_weights,
        default_enabled=default_enabled,
        presets=presets,
    )


def evaluate_rules(
    structure_record: dict[str, Any],
    rule_config: dict[str, Any] | None = None,
    *,
    registry: RuleRegistry | None = None,
) -> dict[str, Any]:
    """Run all enabled rules registered in ``registry`` (defaults to DEFAULT_RULE_REGISTRY)."""
    return _core_evaluate_rules(
        structure_record,
        rule_config,
        registry=registry or DEFAULT_RULE_REGISTRY,
    )


__all__ = [
    "BREAKING_IMPACT_LABELS",
    "BREAKING_IMPACT_ORDER",
    "BREAKING_IMPACTS",
    "COLLABORATION_RULE_ID",
    "DEFAULT_MANIFEST_MAX_DEPTH",
    "DEFAULT_PACK_REGISTRY",
    "DEFAULT_RULE_REGISTRY",
    "DOMAIN_LABELS",
    "DOMAIN_ORDER",
    "PACK_ID_PATTERN",
    "PACK_MANIFESTS",
    "QUALITY_ATTR_LABELS",
    "QUALITY_ATTR_ORDER",
    "QUALITY_ATTRS",
    "RULE_CATALOG",
    "RULE_DOMAINS",
    "RULE_EVALUATION_SCHEMA_VERSION",
    "RULE_ID_PATTERN",
    "RULE_ID_SET",
    "RULE_IDS",
    "RULE_SCHEMA_VERSION",
    "RULES_BY_ID",
    "SOURCE_ALWAYS_ON_ONLY",
    "SOURCE_CLI_OR_API",
    "SOURCE_IMPORT_FALLBACK",
    "SOURCE_MANIFEST",
    "SOURCE_PROJECT_CONFIG",
    "CollectorBatchResult",
    "GatekeeperHook",
    "PackCollectorFn",
    "PackCollectorSpec",
    "PackManifest",
    "PackRegistry",
    "PackResolution",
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
    "enriched_rule_catalog",
    "enriched_rule_detail",
    "evaluate_rules",
    "normalize_package_name",
    "resolve_active_packs",
    "rule_domain",
    "rule_name",
    "validate_rule_catalog",
]
