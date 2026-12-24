"""Stateless rule catalog helpers parameterized by a RuleRegistry."""

from __future__ import annotations

from typing import Any

from .registry import RuleRegistry


def validate_rule_catalog(registry: RuleRegistry) -> None:
    """Validate registry uniqueness invariants."""
    ids = registry.rule_ids()
    if len(ids) != len(set(ids)):
        raise ValueError("规则 ID 必须全局唯一")


def enriched_rule_catalog(
    registry: RuleRegistry,
    *,
    default_weights: dict[str, int] | None = None,
    default_enabled: set[str] | None = None,
    presets: dict[str, dict[str, Any]] | None = None,
) -> list[dict[str, Any]]:
    """Return full API-ready metadata for all active rules from ``registry``."""
    return registry.to_catalog(
        default_weights=default_weights,
        default_enabled=default_enabled,
        presets=presets,
    )


def enriched_rule_detail(
    registry: RuleRegistry,
    rule_id: str,
    *,
    default_weights: dict[str, int] | None = None,
    default_enabled: set[str] | None = None,
    presets: dict[str, dict[str, Any]] | None = None,
) -> dict[str, Any] | None:
    """Return full API-ready rule card metadata for a single active rule, or None."""
    return registry.to_rule_entry(
        rule_id,
        default_weights=default_weights,
        default_enabled=default_enabled,
        presets=presets,
    )
