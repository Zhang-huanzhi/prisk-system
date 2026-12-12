"""Single-track authoritative review priority scoring engine."""

from __future__ import annotations

from typing import Any, Iterable

from ..rules.workflow import COLLABORATION_RULE_ID
from .gatekeeper import apply_gatekeeper_lift


def summed_rule_points(rule_ids: Iterable[str], rule_weights: dict[str, int]) -> int:
    """Sum configured weights across unique rule IDs (all active rules unified)."""
    return sum(int(rule_weights.get(rule_id, 0)) for rule_id in set(rule_ids))


def score_rule_results(
    *,
    findings: list[dict[str, Any]],
    config: dict[str, Any],
    structure_record: dict[str, Any] | None = None,
    registry: dict[str, Any] | None = None,
    enable_gatekeeper: bool = True,
) -> tuple[int, str, dict[str, Any]]:
    """Compute transparent 0..100 review priority score, risk level, and score_basis."""
    enabled = set(config["enabled_rules"])
    selected = [
        item for item in findings
        if isinstance(item, dict) and item.get("rule_id") in enabled
    ]
    matched = {str(item["rule_id"]) for item in selected if item.get("rule_id")}
    maximum = summed_rule_points(enabled, config["rule_weights"])
    earned = summed_rule_points(matched, config["rule_weights"])

    score = round(100 * earned / maximum) if maximum else 0
    thresholds = config["thresholds"]
    level = (
        "high"
        if score >= thresholds["high"]
        else "medium"
        if score >= thresholds["medium"]
        else "low"
    )

    if enable_gatekeeper:
        level, gatekeeper_basis = apply_gatekeeper_lift(
            risk_level=level,
            findings=selected,
            structure_record=structure_record,
            registry=registry,
        )
    else:
        gatekeeper_basis = {
            "gatekeeper_lift": False,
            "gatekeeper_finding_rule_ids": [],
            "gatekeeper_structural_rule_ids": [],
            "gatekeeper_structural_hits": [],
            "registry_gatekeeper_rule_ids": [],
        }

    return score, level, {
        "earned_points": earned,
        "maximum_points": maximum,
        "matched_rule_ids": sorted(matched),
        "test_collaboration": COLLABORATION_RULE_ID in matched,
        "configuration": config,
        **gatekeeper_basis,
    }
