"""Registry-backed one-vote gatekeeper lift for review scoring."""

from __future__ import annotations

import json
import re
from functools import lru_cache
from pathlib import Path
from typing import Any, Iterable

from ...paths import rule_registry_path
from ..rules.registry import DEFAULT_RULE_REGISTRY


_MIGRATIONS_SEGMENT = re.compile(r"(?:^|/)migrations(?:/|$)", re.I)
_DESTRUCTIVE_OPS = frozenset({"DeleteModel", "RemoveField"})
_ALLOW_ANY = re.compile(r"\bAllowAny\b")
_EMPTY_PERMISSION = re.compile(
    r"permission_classes\s*=\s*\[\s*\]|permission_classes\s*=\s*\(\s*\)|@permission_classes\(\s*\[\s*\]\s*\)|@permission_classes\(\s*\(\s*\)\s*\)"
)
_GLOBAL_PERM_EMPTY = re.compile(
    r"""["']DEFAULT_PERMISSION_CLASSES["']\s*[:\]]\s*(?:=\s*)?(?:\[\s*\]|\(\s*\))"""
)
_GLOBAL_PERM_ALLOW_ANY = re.compile(
    r"""["']DEFAULT_PERMISSION_CLASSES["']\s*[:\]]\s*(?:=\s*)?[\[\(][^\]\)]*\bAllowAny\b"""
)


@lru_cache(maxsize=1)
def load_rule_registry(path: str | None = None) -> dict[str, Any]:
    target = Path(path) if path else rule_registry_path()
    return json.loads(target.read_text(encoding="utf-8-sig"))


def gatekeeper_rules(registry: dict[str, Any] | None = None) -> dict[str, dict[str, Any]]:
    if registry is None:
        return {
            rule_id: {
                "rule_id": spec.rule_id,
                "gatekeeper": True,
                "gatekeeper_condition": spec.gatekeeper_condition,
            }
            for rule_id, spec in DEFAULT_RULE_REGISTRY.gatekeeper_specs().items()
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


def _callee_last_segment(details: dict[str, Any]) -> str | None:
    direct = details.get("direct_callee_name")
    if isinstance(direct, str) and direct.isidentifier():
        return direct
    callee = details.get("callee")
    if not isinstance(callee, str) or not callee.strip():
        return None
    text = callee.strip()
    if "(" in text:
        text = text.split("(", 1)[0].strip()
    segment = text.replace("\\", "/").rsplit(".", 1)[-1].strip()
    return segment if segment.isidentifier() else None


def _path_has_migrations(path: str) -> bool:
    return bool(_MIGRATIONS_SEGMENT.search(path.replace("\\", "/")))


def structural_gatekeeper_hits(structure_or_report: dict[str, Any]) -> list[dict[str, str]]:
    """Score-side reads of DeleteModel/RemoveField and AllowAny downgrade forms."""
    hits: list[dict[str, str]] = []
    for file_item in structure_or_report.get("files") or []:
        if not isinstance(file_item, dict):
            continue
        path = str(file_item.get("path") or file_item.get("new_path") or file_item.get("old_path") or "")
        for node in file_item.get("nodes") or []:
            if not isinstance(node, dict) or node.get("side") not in {None, "head"}:
                continue
            if not node.get("changed_lines"):
                continue
            details = node.get("details") or {}
            if node.get("kind") == "call" and _path_has_migrations(path):
                segment = _callee_last_segment(details if isinstance(details, dict) else {})
                if segment in _DESTRUCTIVE_OPS:
                    hits.append({
                        "rule_id": "data.django_destructive_migration",
                        "path": path,
                        "node_id": str(node.get("node_id") or ""),
                        "operation": segment,
                    })
            segment_text = node.get("source_segment")
            if isinstance(segment_text, str) and (
                _ALLOW_ANY.search(segment_text) or _EMPTY_PERMISSION.search(segment_text)
            ):
                if "permission_classes" in segment_text or "@permission_classes" in segment_text:
                    hits.append({
                        "rule_id": "auth.drf_permission_policy_downgrade",
                        "path": path,
                        "node_id": str(node.get("node_id") or ""),
                        "operation": "AllowAny_or_empty",
                    })
            if isinstance(segment_text, str) and "DEFAULT_PERMISSION_CLASSES" in segment_text and (
                _GLOBAL_PERM_EMPTY.search(segment_text) or _GLOBAL_PERM_ALLOW_ANY.search(segment_text)
            ):
                hits.append({
                    "rule_id": "config.drf_global_settings_weakened",
                    "path": path,
                    "node_id": str(node.get("node_id") or ""),
                    "operation": "global_permission_AllowAny_or_empty",
                })
    unique: list[dict[str, str]] = []
    seen: set[tuple[str, str, str]] = set()
    for item in hits:
        key = (item["rule_id"], item["path"], item["node_id"])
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
) -> tuple[str, dict[str, Any]]:
    """Force high risk when an enabled gatekeeper registry rule or structural condition hits."""
    rules = gatekeeper_rules(registry)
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
        for hit in structural_gatekeeper_hits(structure_record or {})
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
