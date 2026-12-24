"""Plugin-backed one-vote gatekeeper lift for review scoring."""

from __future__ import annotations

import json
from functools import lru_cache
from pathlib import Path
from typing import Any, Iterable

from ...paths import rule_registry_path
from ..rules import DEFAULT_RULE_REGISTRY, RuleRegistry


@lru_cache(maxsize=1)
def load_rule_registry(path: str | None = None) -> dict[str, Any]:
    target = Path(path) if path else rule_registry_path()
    return json.loads(target.read_text(encoding="utf-8-sig"))


def gatekeeper_rules(
    registry: dict[str, Any] | None = None,
    *,
    rule_registry: RuleRegistry | None = None,
) -> dict[str, dict[str, Any]]:
    if registry is None:
        active_registry = rule_registry or DEFAULT_RULE_REGISTRY
        return {
            rule_id: {
                "rule_id": spec.rule_id,
                "gatekeeper": True,
                "gatekeeper_condition": spec.gatekeeper_condition,
            }
            for rule_id, spec in active_registry.gatekeeper_specs().items()
        }
    found: dict[str, dict[str, Any]] = {}
    for rule in registry.get("rules", []):
        if not isinstance(rule, dict):
            continue
        classification = rule.get("classification") or {}
        if classification.get("gatekeeper") is True:
            found[str(rule.get("rule_id"))] = {
                "rule_id": rule.get("rule_id"),
                "gatekeeper": True,
                "gatekeeper_condition": classification.get("gatekeeper_condition"),
            }
    return found


def structural_gatekeeper_hits(
    structure_or_report: dict[str, Any],
    *,
    rule_registry: RuleRegistry | None = None,
    enabled_rules: Iterable[str] | None = None,
) -> list[dict[str, str]]:
    """Collect deduplicated structural lift hits from registered GatekeeperHooks."""
    active_registry = rule_registry or DEFAULT_RULE_REGISTRY
    hits: list[dict[str, str]] = []
    for hook in active_registry.gatekeeper_hooks(enabled_rules=enabled_rules):
        hits.extend(hook.detect(structure_or_report))
    unique: list[dict[str, str]] = []
    seen: set[tuple[str, str, str]] = set()
    for item in hits:
        key = (
            str(item.get("rule_id") or ""),
            str(item.get("path") or ""),
            str(item.get("node_id") or ""),
        )
        if key in seen:
            continue
        seen.add(key)
        unique.append(item)
    return unique


def _finding_gatekeeper_eligible(item: dict[str, Any]) -> bool:
    """Respect explicit ``gatekeeper_eligible`` evidence flags for multi-condition rules."""
    evidence = item.get("evidence")
    if isinstance(evidence, list) and evidence and isinstance(evidence[0], dict):
        flag = evidence[0].get("gatekeeper_eligible")
        if isinstance(flag, bool):
            return flag
    return True


def apply_gatekeeper_lift(
    *,
    risk_level: str,
    findings: list[dict[str, Any]],
    structure_record: dict[str, Any] | None = None,
    registry: dict[str, Any] | None = None,
    enabled_rules: Iterable[str] | None = None,
    rule_registry: RuleRegistry | None = None,
) -> tuple[str, dict[str, Any]]:
    """Force high risk when an enabled gatekeeper rule or registered hook hits."""
    rules = gatekeeper_rules(registry, rule_registry=rule_registry)
    enabled_set = set(enabled_rules) if enabled_rules is not None else None
    matched_finding_ids = sorted({
        str(item.get("rule_id"))
        for item in findings
        if isinstance(item, dict)
        and str(item.get("rule_id")) in rules
        and (enabled_set is None or str(item.get("rule_id")) in enabled_set)
        and _finding_gatekeeper_eligible(item)
    })
    structural = [
        hit
        for hit in structural_gatekeeper_hits(
            structure_record or {},
            rule_registry=rule_registry,
            enabled_rules=enabled_set,
        )
        if hit["rule_id"] in rules and (enabled_set is None or hit["rule_id"] in enabled_set)
    ]
    structural_ids = sorted({item["rule_id"] for item in structural})
    lifted = bool(matched_finding_ids or structural_ids)
    basis = {
        "gatekeeper_lift": lifted,
        "gatekeeper_finding_rule_ids": matched_finding_ids,
        "gatekeeper_structural_rule_ids": structural_ids,
        "gatekeeper_structural_hits": structural,
        "registry_gatekeeper_rule_ids": sorted(rules),
    }
    if lifted:
        return "high", basis
    return risk_level, basis
