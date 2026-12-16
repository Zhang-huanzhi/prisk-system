"""Derived rule catalog facade backed exclusively by DEFAULT_RULE_REGISTRY."""

from __future__ import annotations

from typing import Any

from .registry import (
    DEFAULT_RULE_REGISTRY,
    DOMAIN_LABELS,
    RULE_DOMAINS,
    rule_domain,
)


RULE_CATALOG: list[dict[str, Any]] = DEFAULT_RULE_REGISTRY.to_catalog()
RULES_BY_ID: dict[str, dict[str, Any]] = {item["rule_id"]: item for item in RULE_CATALOG}
RULE_IDS: list[str] = DEFAULT_RULE_REGISTRY.rule_ids()
RULE_ID_SET: frozenset[str] = DEFAULT_RULE_REGISTRY.rule_id_set()


def rule_name(rule_id: str) -> str:
    """Return the authoritative Chinese display name for a rule ID."""
    return DEFAULT_RULE_REGISTRY.rule_name(rule_id)


def validate_rule_catalog() -> None:
    """Validate registry bijection and naming invariants."""
    ids = DEFAULT_RULE_REGISTRY.rule_ids()
    if len(ids) != len(set(ids)):
        raise ValueError("规则 ID 必须全局唯一")


def enriched_rule_catalog(
    *,
    default_weights: dict[str, int] | None = None,
    default_enabled: set[str] | None = None,
    presets: dict[str, dict[str, Any]] | None = None,
) -> list[dict[str, Any]]:
    """Return full API-ready metadata for all active rules from DEFAULT_RULE_REGISTRY."""
    return DEFAULT_RULE_REGISTRY.to_catalog(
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
    return DEFAULT_RULE_REGISTRY.to_rule_entry(
        rule_id,
        default_weights=default_weights,
        default_enabled=default_enabled,
        presets=presets,
    )


__all__ = [
    "DOMAIN_LABELS",
    "RULE_CATALOG",
    "RULE_DOMAINS",
    "RULE_ID_SET",
    "RULE_IDS",
    "RULES_BY_ID",
    "enriched_rule_catalog",
    "enriched_rule_detail",
    "rule_domain",
    "rule_name",
    "validate_rule_catalog",
]
