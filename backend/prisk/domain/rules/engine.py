"""Three-state rule evaluation engine driven exclusively by RuleRegistry."""

from __future__ import annotations

from typing import Any

from .base import (
    REASON_CONTEXT,
    REASON_PRIOR,
    TERMINAL_HIT,
    TERMINAL_UNANALYZED,
    make_terminal,
    merge_unanalyzed,
    trace_terminal,
)
from .registry import DEFAULT_RULE_REGISTRY, RuleRegistry, rule_domain
from .workflow import collaboration_terminal


RULE_EVALUATION_SCHEMA_VERSION = "prisk.rules.v2"
RULE_SCHEMA_VERSION = RULE_EVALUATION_SCHEMA_VERSION


def _unanalyzed_files(structure_record: dict[str, Any]) -> list[dict[str, str]]:
    """Record files whose head AST failed to parse."""
    entries: list[dict[str, str]] = []
    for file_item in structure_record.get("files", []):
        if file_item.get("parse_status", {}).get("head") != "failed":
            continue
        reason = "head_parse_failed"
        for error in file_item.get("errors", []):
            code = error.get("code")
            if code:
                reason = str(code)
                break
        path = str(file_item.get("path") or file_item.get("new_path") or file_item.get("old_path") or "")
        entries.append({"path": path, "reason": reason})
    return entries


def _unavailable_outcomes(registry: RuleRegistry, enabled: set[str]) -> list[dict[str, Any]]:
    return [
        make_terminal(spec.rule_id, TERMINAL_UNANALYZED, [{"reason": REASON_PRIOR, "objects": []}])
        for spec in registry.specs()
        if spec.rule_id in enabled
    ]


def _rule_outcomes(
    registry: RuleRegistry,
    structure_record: dict[str, Any],
    enabled: set[str],
    findings: list[dict[str, Any]],
    traces: dict[str, dict[str, Any]],
    collaboration_finding: dict[str, Any] | None,
    collaboration_gaps: list[dict[str, str]],
    parse_failures: list[dict[str, Any]],
) -> list[dict[str, Any]]:
    """Produce exactly one terminal state (Hit / NotFound / Unanalyzed) per enabled rule."""
    finding_ids = {item.get("rule_id") for item in findings}
    outcomes: list[dict[str, Any]] = []

    for spec in registry.specs():
        rule_id = spec.rule_id
        if rule_id not in enabled:
            continue
        if rule_id in finding_ids:
            outcomes.append(make_terminal(rule_id, TERMINAL_HIT))
            continue
        if spec.evaluation_mode == "workflow":
            state, reasons = collaboration_terminal(structure_record, collaboration_finding, collaboration_gaps)
            outcomes.append(make_terminal(rule_id, state, reasons))
            continue
        if spec.evaluation_mode in {"ast_trace", "smell_trace"}:
            outcomes.append(
                trace_terminal(
                    rule_id,
                    traces,
                    parse_failures,
                    force_details_reason=spec.evaluation_mode == "smell_trace",
                )
            )
            continue
        outcomes.append(make_terminal(rule_id, TERMINAL_UNANALYZED, [{"reason": REASON_CONTEXT, "objects": []}]))
    return outcomes


def evaluate_rules(
    structure_record: dict[str, Any],
    rule_config: dict[str, Any] | None = None,
    *,
    registry: RuleRegistry | None = None,
) -> dict[str, Any]:
    """Run all enabled rules registered in ``registry`` and record explicit three-state outcomes."""
    active_registry = registry or DEFAULT_RULE_REGISTRY
    status = structure_record.get("status")
    config_dict = rule_config or {}
    enabled = set(config_dict.get("enabled_rules", active_registry.rule_ids()))
    rule_thresholds = config_dict.get("rule_thresholds", {})

    if status == "excluded":
        return {
            "schema_version": RULE_EVALUATION_SCHEMA_VERSION,
            "status": "excluded",
            "repo": structure_record.get("repo"),
            "pr_number": structure_record.get("pr_number"),
            "findings": [],
            "rule_outcomes": _unavailable_outcomes(active_registry, enabled),
            "summary": {
                "finding_count": 0,
                "domains": [],
                "test_collaboration": False,
                "parse_degraded": False,
                "unanalyzed": [],
            },
            "errors": [],
        }

    if status != "ok":
        return {
            "schema_version": RULE_EVALUATION_SCHEMA_VERSION,
            "status": "error",
            "repo": structure_record.get("repo"),
            "pr_number": structure_record.get("pr_number"),
            "findings": [],
            "rule_outcomes": _unavailable_outcomes(active_registry, enabled),
            "summary": {
                "finding_count": 0,
                "domains": [],
                "test_collaboration": False,
                "parse_degraded": False,
                "unanalyzed": [],
            },
            "errors": structure_record.get("errors", []),
        }

    findings: list[dict[str, Any]] = []
    traces: dict[str, dict[str, Any]] = {}
    gap_entries: list[dict[str, str]] = []
    collaboration_finding: dict[str, Any] | None = None
    collaboration_gaps: list[dict[str, str]] = []

    for group in active_registry.collector_groups():
        if group.kind == "code_domain":
            group_findings, group_gaps, group_trace = group.collector(
                structure_record, enabled, rule_thresholds=rule_thresholds
            )
            findings.extend(group_findings)
            gap_entries.extend(group_gaps)
            traces.update(group_trace)
        elif group.kind == "ast_domain":
            group_findings, group_gaps, group_trace = group.collector(structure_record, enabled)
            findings.extend(group_findings)
            gap_entries.extend(group_gaps)
            traces.update(group_trace)
        elif group.kind == "workflow_domain":
            collaboration_finding, collaboration_gaps = group.collector(structure_record, enabled)
            if collaboration_finding is not None:
                findings.append(collaboration_finding)
            gap_entries.extend(collaboration_gaps)

    degraded = any(
        "failed" in file_item.get("parse_status", {}).values()
        for file_item in structure_record.get("files", [])
    )
    domains = sorted({rule_domain(str(item["rule_id"])) for item in findings if item.get("rule_id")})
    parse_failures = _unanalyzed_files(structure_record)
    all_gaps = merge_unanalyzed([*parse_failures, *gap_entries])

    return {
        "schema_version": RULE_EVALUATION_SCHEMA_VERSION,
        "status": "ok",
        "repo": structure_record.get("repo"),
        "pr_number": structure_record.get("pr_number"),
        "base_sha": structure_record.get("base_sha"),
        "head_sha": structure_record.get("head_sha"),
        "findings": findings,
        "rule_outcomes": _rule_outcomes(
            active_registry,
            structure_record,
            enabled,
            findings,
            traces,
            collaboration_finding,
            collaboration_gaps,
            parse_failures,
        ),
        "summary": {
            "finding_count": len(findings),
            "domains": domains,
            "test_collaboration": collaboration_finding is not None,
            "parse_degraded": degraded,
            "unanalyzed": all_gaps,
        },
        "errors": [],
    }
