"""Framework-agnostic three-state rule evaluation engine driven solely by RuleRegistry."""

from __future__ import annotations

from typing import Any

from .base import (
    REASON_PRIOR,
    TERMINAL_HIT,
    TERMINAL_UNANALYZED,
    make_terminal,
    merge_unanalyzed,
    trace_terminal,
)
from .contracts import rule_domain
from .registry import RuleRegistry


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
    enabled: set[str],
    findings: list[dict[str, Any]],
    traces: dict[str, dict[str, Any]],
    workflow_terminals: dict[str, tuple[str, list[dict[str, Any]]]],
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
        if rule_id in workflow_terminals:
            state, reasons = workflow_terminals[rule_id]
            outcomes.append(make_terminal(rule_id, state, reasons))
            continue
        outcomes.append(trace_terminal(rule_id, traces, parse_failures))
    return outcomes


def evaluate_rules(
    structure_record: dict[str, Any],
    rule_config: dict[str, Any] | None = None,
    *,
    registry: RuleRegistry,
) -> dict[str, Any]:
    """Run all enabled rules registered in ``registry`` and record explicit three-state outcomes."""
    status = structure_record.get("status")
    config_dict = rule_config or {}
    enabled = set(config_dict.get("enabled_rules", registry.rule_ids()))
    rule_thresholds = config_dict.get("rule_thresholds", {})

    if status == "excluded":
        return {
            "schema_version": RULE_EVALUATION_SCHEMA_VERSION,
            "status": "excluded",
            "repo": structure_record.get("repo"),
            "pr_number": structure_record.get("pr_number"),
            "findings": [],
            "rule_outcomes": _unavailable_outcomes(registry, enabled),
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
            "rule_outcomes": _unavailable_outcomes(registry, enabled),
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
    gap_entries: list[dict[str, Any]] = []
    workflow_terminals: dict[str, tuple[str, list[dict[str, Any]]]] = {}
    summary_flags: dict[str, bool] = {}

    for collector_spec in registry.collector_specs():
        batch = collector_spec.collector(
            structure_record,
            enabled,
            rule_thresholds=rule_thresholds,
        )
        findings.extend(batch.findings)
        gap_entries.extend(batch.gaps)
        traces.update(batch.traces)
        workflow_terminals.update(batch.workflow_terminals)
        for key, flag in batch.summary_flags.items():
            summary_flags[key] = bool(summary_flags.get(key, False) or flag)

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
            registry,
            enabled,
            findings,
            traces,
            workflow_terminals,
            parse_failures,
        ),
        "summary": {
            "finding_count": len(findings),
            "domains": domains,
            "test_collaboration": bool(summary_flags.get("test_collaboration", False)),
            "parse_degraded": degraded,
            "unanalyzed": all_gaps,
        },
        "errors": [],
    }
