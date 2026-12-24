"""Shared detector helpers, three-state terminal builders, and gap aggregation."""

from __future__ import annotations

import ast
import re
import textwrap
from typing import Any, Callable

from ...diff.path_classifier import classify_collaboration_path


TERMINAL_HIT = "Hit"
TERMINAL_NOT_FOUND = "NotFound"
TERMINAL_UNANALYZED = "Unanalyzed"

REASON_DETAILS = "unsupported_structure_details"
REASON_FRAMEWORK = "missing_framework_context"
REASON_CONTEXT = "context_not_established"
REASON_PRIOR = "prior_stage_unavailable"
REASON_PATH = "path_classification_unavailable"

MIGRATIONS_RE = re.compile(r"(?:^|/)(?:[a-z0-9_]+_)?migrations(?:/|$)", re.I)
IDENTIFIER_RE = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*$")

_rule_meta_lookup: Callable[[str], dict[str, Any]] | None = None


def set_default_rule_lookup(lookup: Callable[[str], dict[str, Any]]) -> None:
    """Bind the facade's rule metadata lookup used by ``make_finding``."""
    global _rule_meta_lookup
    _rule_meta_lookup = lookup


def lookup_rule_meta(rule_id: str) -> dict[str, Any]:
    """Return minimal catalog metadata (``severity``, ``suggested_action``) for ``rule_id``."""
    if _rule_meta_lookup is None:
        raise RuntimeError("Rule metadata lookup has not been bound on core.base")
    return _rule_meta_lookup(rule_id)


def record_path(file_item: dict[str, Any]) -> str:
    return str(file_item.get("path") or file_item.get("new_path") or file_item.get("old_path") or "")


def is_migrations_path(path: str) -> bool:
    return bool(MIGRATIONS_RE.search(path.replace("\\", "/")))


def is_test_file(file_item: dict[str, Any], path: str) -> bool:
    return file_item.get("role") == "test" or classify_collaboration_path(path) == "test"


def last_segment(text: str | None) -> str | None:
    if not isinstance(text, str) or not text.strip():
        return None
    cleaned = text.strip().lstrip("@")
    if "(" in cleaned:
        cleaned = cleaned.split("(", 1)[0].strip()
    segment = cleaned.rsplit(".", 1)[-1].strip()
    return segment if IDENTIFIER_RE.fullmatch(segment) else None


def callee_last_segment(text: str | None) -> str | None:
    """Extract the trailing identifier of a call target expression (e.g. '\"...\".format' -> 'format')."""
    if not isinstance(text, str) or not text.strip():
        return None
    cleaned = text.strip()
    if IDENTIFIER_RE.fullmatch(cleaned):
        return cleaned
    expr = parse_expr(cleaned)
    if expr is not None:
        seg = expr_last_segment(expr)
        if seg and IDENTIFIER_RE.fullmatch(seg):
            return seg
        return None
    if "(" not in cleaned and ")" not in cleaned:
        tail = cleaned.rsplit(".", 1)[-1].strip()
        return tail if IDENTIFIER_RE.fullmatch(tail) else None
    return None


def decorator_name(expression: str | None) -> str | None:
    if not isinstance(expression, str):
        return None
    return last_segment(expression.strip().lstrip("@"))


def expr_last_segment(node: ast.AST | None) -> str | None:
    if isinstance(node, ast.Name):
        return node.id
    if isinstance(node, ast.Attribute):
        return node.attr
    return None


def parse_module(segment: str | None) -> ast.Module | None:
    if not isinstance(segment, str) or not segment.strip():
        return None
    prepared = textwrap.dedent(segment).strip("\n")
    try:
        return ast.parse(prepared)
    except SyntaxError:
        return None


def parse_expr(segment: str | None) -> ast.AST | None:
    if not isinstance(segment, str) or not segment.strip():
        return None
    prepared = textwrap.dedent(segment).strip().lstrip("@")
    try:
        return ast.parse(prepared, mode="eval").body
    except SyntaxError:
        try:
            tree = ast.parse(prepared)
        except SyntaxError:
            return None
        if len(tree.body) == 1 and isinstance(tree.body[0], ast.Expr):
            return tree.body[0].value
        return None


def parse_statement(segment: str | None) -> ast.stmt | None:
    if not isinstance(segment, str) or not segment.strip():
        return None
    prepared = textwrap.dedent(segment).strip("\n")
    try:
        tree = ast.parse(prepared)
    except SyntaxError:
        return None
    return tree.body[0] if len(tree.body) == 1 else None


def nodes_by_side(
    file_item: dict[str, Any],
    side: str | None = None,
    kind: str | None = None,
    *,
    kinds: set[str] | None = None,
) -> list[dict[str, Any]]:
    out: list[dict[str, Any]] = []
    for node in file_item.get("nodes") or []:
        if not isinstance(node, dict):
            continue
        node_side = node.get("side")
        if side == "head" and node_side not in {None, "head"}:
            continue
        if side == "base" and node_side != "base":
            continue
        if kind is not None and node.get("kind") != kind:
            continue
        if kinds is not None and node.get("kind") not in kinds:
            continue
        out.append(node)
    return out


def has_changed_lines(node: dict[str, Any]) -> bool:
    return bool(node.get("changed_lines"))


def make_finding(
    rule_id: str,
    message: str,
    evidence: dict[str, Any],
    impact_type: str = "pr_intrinsic_risk",
) -> dict[str, Any]:
    rule = lookup_rule_meta(rule_id)
    return {
        "rule_id": rule_id,
        "severity": rule["severity"],
        "confidence": "structural",
        "message": message,
        "impact_type": impact_type,
        "evidence": [evidence],
        "suggested_action": rule["suggested_action"],
    }


def base_evidence(path: str, node: dict[str, Any], **extra: Any) -> dict[str, Any]:
    evidence: dict[str, Any] = {
        "path": path,
        "node_id": node.get("node_id"),
        "node_kind": node.get("kind"),
        "lines": sorted(set(node.get("changed_lines") or [])),
        "qualified_name": node.get("qualified_name"),
        "start_line": node.get("start_line"),
        "end_line": node.get("end_line"),
        "source_segment": node.get("source_segment"),
    }
    evidence.update(extra)
    return evidence


def summary_gaps(entries: list[dict[str, Any]]) -> list[dict[str, Any]]:
    grouped: dict[tuple[str, str], set[str]] = {}
    for entry in entries:
        key = (str(entry.get("path") or ""), str(entry.get("reason") or REASON_DETAILS))
        bucket = grouped.setdefault(key, set())
        if entry.get("node_id"):
            bucket.add(str(entry["node_id"]))
    out: list[dict[str, Any]] = []
    for (path, reason), ids in sorted(grouped.items()):
        row: dict[str, Any] = {"path": path, "reason": reason}
        if ids:
            row["node_ids"] = sorted(ids)
        out.append(row)
    return out


def merge_unanalyzed(entries: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Fold duplicate path+reason gaps while unioning node_ids."""
    merged: list[dict[str, Any]] = []
    index: dict[tuple[str, str], int] = {}
    for entry in entries:
        path = str(entry.get("path") or "")
        reason = str(entry.get("reason") or "")
        key = (path, reason)
        if key not in index:
            copied = dict(entry)
            node_ids = copied.get("node_ids")
            if isinstance(node_ids, list):
                copied["node_ids"] = list(node_ids)
            index[key] = len(merged)
            merged.append(copied)
            continue
        extra_ids = entry.get("node_ids")
        if not isinstance(extra_ids, list):
            continue
        current = merged[index[key]]
        existing = current.get("node_ids")
        if not isinstance(existing, list):
            current["node_ids"] = list(extra_ids)
            continue
        added = False
        for node_id in extra_ids:
            if node_id not in existing:
                existing.append(node_id)
                added = True
        if added:
            current["node_ids"] = sorted(existing)
    return merged


def make_object(path: str, node_id: str | None = None) -> dict[str, str]:
    item = {"path": path}
    if node_id:
        item["node_id"] = node_id
    return item


def dedupe_objects(objects: list[dict[str, str]]) -> list[dict[str, str]]:
    seen: set[tuple[str, str]] = set()
    unique: list[dict[str, str]] = []
    for item in objects:
        key = (item.get("path", ""), item.get("node_id", ""))
        if key in seen:
            continue
        seen.add(key)
        unique.append(item)
    unique.sort(key=lambda item: (item.get("path", ""), item.get("node_id", "")))
    return unique


def reasons_from_pairs(pairs: list[tuple[str, dict[str, str]]]) -> list[dict[str, Any]]:
    grouped: dict[str, list[dict[str, str]]] = {}
    for reason, obj in pairs:
        grouped.setdefault(reason, []).append(obj)
    return [
        {"reason": reason, "objects": dedupe_objects(objects)}
        for reason, objects in sorted(grouped.items())
    ]


def make_terminal(rule_id: str, state: str, reasons: list[dict[str, Any]] | None = None) -> dict[str, Any]:
    item: dict[str, Any] = {"rule_id": rule_id, "state": state}
    if state == TERMINAL_UNANALYZED:
        item["reasons"] = reasons or [{"reason": REASON_CONTEXT, "objects": []}]
    return item


def trace_terminal(
    rule_id: str,
    trace: dict[str, dict[str, Any]],
    parse_failures: list[dict[str, Any]],
    *,
    force_details_reason: bool = False,
) -> dict[str, Any]:
    """Build NotFound or Unanalyzed terminal from collector trace + parse failures."""
    info = trace.get(rule_id) or {"examined": 0, "gaps": []}
    pairs: list[tuple[str, dict[str, str]]] = []
    for gap in info.get("gaps") or []:
        if not isinstance(gap, dict):
            continue
        node_id = str(gap.get("node_id") or "") or None
        reason = REASON_DETAILS if force_details_reason else str(gap.get("reason") or REASON_DETAILS)
        pairs.append((reason, make_object(str(gap.get("path") or ""), node_id)))
    for failure in parse_failures:
        pairs.append((
            str(failure.get("reason") or "head_parse_failed"),
            make_object(str(failure.get("path") or "")),
        ))
    reasons = reasons_from_pairs(pairs)
    if reasons:
        return make_terminal(rule_id, TERMINAL_UNANALYZED, reasons)
    if int(info.get("examined") or 0) > 0:
        return make_terminal(rule_id, TERMINAL_NOT_FOUND)
    return make_terminal(rule_id, TERMINAL_UNANALYZED, [{"reason": REASON_CONTEXT, "objects": []}])


CollectorFn = Callable[
    [dict[str, Any], set[str]],
    tuple[list[dict[str, Any]], list[dict[str, Any]], dict[str, Any]],
]


def run_file_collectors(
    structure_record: dict[str, Any],
    enabled: set[str],
    collectors: dict[str, CollectorFn],
) -> tuple[list[dict[str, Any]], list[dict[str, Any]], dict[str, dict[str, Any]]]:
    """Run a domain's per-file rule collectors across all valid Python files."""
    active_ids = [rule_id for rule_id in collectors if rule_id in enabled]
    trace: dict[str, dict[str, Any]] = {
        rule_id: {"examined": 0, "gaps": []} for rule_id in active_ids
    }
    if not active_ids or structure_record.get("status") != "ok":
        return [], [], trace

    findings: list[dict[str, Any]] = []
    raw_gaps: list[dict[str, Any]] = []
    for file_item in structure_record.get("files") or []:
        if not isinstance(file_item, dict):
            continue
        if file_item.get("parse_status", {}).get("head") == "failed":
            continue
        for rule_id in active_ids:
            rule_findings, rule_gaps, rule_trace = collectors[rule_id](file_item, enabled)
            findings.extend(rule_findings)
            raw_gaps.extend(rule_gaps)
            trace[rule_id]["examined"] += int(rule_trace.get("examined") or 0)
            trace[rule_id]["gaps"].extend(rule_trace.get("gaps") or [])
    return findings, summary_gaps(raw_gaps), trace
