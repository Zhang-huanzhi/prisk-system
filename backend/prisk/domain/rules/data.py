"""Data domain rules: Raw SQL, destructive migrations, non-null tightening, signals, and field renames."""

from __future__ import annotations

import ast
import re
import textwrap
from typing import Any

from ..ast.framework_bases import NATIVE_MODEL_BASES, classify_class_framework_bases
from .base import (
    REASON_DETAILS as _REASON_DETAILS,
    REASON_FRAMEWORK as _REASON_FRAMEWORK,
    base_evidence as _base_evidence,
    decorator_name as _decorator_name,
    expr_last_segment as _expr_last_segment,
    has_changed_lines as _changed,
    is_migrations_path as _migrations_path,
    last_segment as _last_segment,
    make_finding as _finding,
    nodes_by_side as _nodes,
    parse_expr as _parse_expr,
    parse_module as _parse_module,
    parse_statement as _parse_statement,
    record_path as _path,
    run_file_collectors,
)
from .catalog import RULES_BY_ID as _RULES_BY_ID
from .django_migration_rules import (
    CASCADE_DELETE_INTRODUCED_ID,
    DJANGO_MIGRATION_EXTRA_COLLECTORS,
    DJANGO_MIGRATION_EXTRA_RULE_IDS,
    IRREVERSIBLE_MIGRATION_ID,
    UNIQUE_CONSTRAINT_ADDED_ID,
    is_squashed_migration_file,
)


RAW_SQL_RULE_ID = "data.django_raw_sql_execution"
DESTRUCTIVE_RULE_ID = "data.django_destructive_migration"
NON_NULL_RULE_ID = "data.django_non_null_constraint_tightened"
SIGNAL_LEAK_ID = "data.django_signal_receiver_leak"
FIELD_RENAME_ID = "data.django_field_rename_without_db_column"

DATA_RULE_IDS: frozenset[str] = frozenset({
    RAW_SQL_RULE_ID,
    DESTRUCTIVE_RULE_ID,
    NON_NULL_RULE_ID,
    SIGNAL_LEAK_ID,
    FIELD_RENAME_ID,
}) | DJANGO_MIGRATION_EXTRA_RULE_IDS

_AUTO_PK_FIELDS = frozenset({"AutoField", "BigAutoField", "SmallAutoField"})

_SQUASHED_MIGRATION = re.compile(r"\breplaces\s*=\s*\[")
_MANY_TO_MANY_FIELD = re.compile(r"\bManyToManyField\b")
_DESTRUCTIVE = frozenset({"DeleteModel", "RemoveField"})
_RUN_OPS = frozenset({"RunSQL", "RunPython"})
_FIELD_SUFFIX = re.compile(r"Field$")
_FIELD_CTOR = re.compile(r"(?:Field|ForeignKey|OneToOneField|ManyToManyField)$")
_SIGNAL_NAMES = frozenset({
    "pre_save", "post_save", "pre_delete", "post_delete", "m2m_changed",
    "pre_init", "post_init", "class_prepared", "pre_migrate", "post_migrate",
})
_OUT_OF_SET_SIGNALS = frozenset({
    "request_started", "request_finished", "got_request_exception",
    "user_logged_in", "user_logged_out", "user_login_failed",
})
_TASK_SIGNALS = frozenset({
    "before_task_publish", "after_task_publish", "task_prerun", "task_postrun",
    "task_retry", "task_success", "task_failure", "task_internal_error",
    "task_received", "task_revoked", "task_rejected", "task_unknown", "task_sent",
})
_SIGNAL_CONNECT_KEYWORDS = frozenset({"sender", "weak", "dispatch_uid"})
_CUSTOM_SIGNAL_BINDING = re.compile(r"\b([A-Za-z_][A-Za-z0-9_]*)\s*=\s*(?:[A-Za-z0-9_.]+\.)?Signal\s*\(")


_HIT_SEGMENTS = frozenset({"execute", "executemany", "raw"})
_DIRECT_HIT = "RawSQL"
_FRAMEWORK_SEGMENTS = frozenset({"extra", "callproc"})
_SCHEMA_EDITOR = "schema_editor"
_IDENTIFIER = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*$")
_REASON_DETAILS = "unsupported_structure_details"
_REASON_FRAMEWORK = "missing_framework_context"

def _message(callee: str) -> str:
    return (
        f"调用 {callee}。"
        "此线索只标记原生 SQL 调用形态，供人工复核，不表示已经存在注入，也不表示这条语句不该出现。"
        "证据保留完整调用名和路径，不截取 SQL 字符串来判断它是否安全。"
    )


def _segments(callee: str) -> list[str]:
    return [part.strip() for part in callee.split(".") if part.strip()]


def _raw_sql_last_segment(callee: str) -> str | None:
    parts = _segments(callee)
    if not parts:
        return None
    last = parts[-1]
    if _IDENTIFIER.fullmatch(last):
        return last
    return None


def _ready(callee: str, direct_name: str | None) -> dict[str, Any]:
    return {
        "status": "ready",
        "callee": callee,
        "direct_name": direct_name,
        "last_segment": _raw_sql_last_segment(callee),
    }


def _unsupported() -> dict[str, Any]:
    return {"status": "unsupported", "callee": None, "direct_name": None, "last_segment": None}


def _recover_from_segment(segment: str) -> dict[str, Any] | None:
    """Read one complete call slice when the node has no callee field.

    A slice with zero calls, or with more than one, does not identify the
    node's last segment. Nested calls stay unsupported rather than guessed.
    """
    try:
        tree = ast.parse(textwrap.dedent(segment).strip())
    except SyntaxError:
        return None
    calls = [node for node in ast.walk(tree) if isinstance(node, ast.Call)]
    if len(calls) != 1:
        return None
    func = calls[0].func
    try:
        callee = ast.unparse(func)
    except (AttributeError, ValueError):
        return None
    if not isinstance(callee, str) or not callee.strip() or _raw_sql_last_segment(callee) is None:
        return None
    direct = func.id if isinstance(func, ast.Name) else None
    return _ready(callee.strip(), direct)


def _resolve_call(node: dict[str, Any]) -> dict[str, Any]:
    details = node.get("details") if isinstance(node.get("details"), dict) else {}
    has_callee = "callee" in details
    has_direct = "direct_callee_name" in details
    callee = details.get("callee") if has_callee else None
    direct = details.get("direct_callee_name") if has_direct else None
    if has_direct and direct is not None and not isinstance(direct, str):
        return _unsupported()
    if has_callee:
        # An empty or unsegmentable callee is not completed by another field.
        if not isinstance(callee, str) or not callee.strip() or _raw_sql_last_segment(callee) is None:
            return _unsupported()
        direct_name = direct if isinstance(direct, str) and direct.strip() else None
        return _ready(callee.strip(), direct_name)
    if isinstance(direct, str) and _IDENTIFIER.fullmatch(direct.strip()):
        name = direct.strip()
        return _ready(name, name)
    if node.get("source_segment_truncated"):
        return _unsupported()
    segment = node.get("source_segment")
    if isinstance(segment, str) and segment.strip():
        recovered = _recover_from_segment(segment)
        if recovered is not None:
            return recovered
    return _unsupported()


def _contains_schema_editor(callee: str) -> bool:
    return _SCHEMA_EDITOR in callee


def _classification(resolved: dict[str, Any]) -> str:
    if resolved["status"] != "ready":
        return "unsupported"
    callee = str(resolved["callee"])
    last = resolved["last_segment"]
    if _contains_schema_editor(callee) or last in _FRAMEWORK_SEGMENTS:
        return "framework"
    if resolved["direct_name"] == _DIRECT_HIT or last in _HIT_SEGMENTS:
        return "hit"
    return "examined"


def _change_type(file_item: dict[str, Any], node_id: str | None) -> str:
    for change in file_item.get("structural_changes") or []:
        if not isinstance(change, dict):
            continue
        after = change.get("after") or {}
        if node_id and (change.get("node_id") == node_id or after.get("node_id") == node_id):
            return str(change.get("type") or "added_line_overlap")
    return "added_line_overlap"


def _slice_record(node: dict[str, Any] | None, *, missing_reason: str) -> dict[str, Any]:
    if node is None:
        return {"status": "unavailable", "reason": missing_reason, "source_segment": None}
    segment = node.get("source_segment")
    if isinstance(segment, str) and segment:
        return {"status": "available", "source_segment": segment}
    return {"status": "unavailable", "reason": "source_missing", "source_segment": None}


def _paired_before(file_item: dict[str, Any], node: dict[str, Any]) -> dict[str, Any] | None:
    node_id = node.get("node_id")
    for change in file_item.get("structural_changes") or []:
        if not isinstance(change, dict):
            continue
        after = change.get("after") or {}
        if node_id and (change.get("node_id") == node_id or after.get("node_id") == node_id):
            before = change.get("before")
            return before if isinstance(before, dict) else None
    match_key = node.get("match_key")
    if not match_key:
        return None
    for candidate in file_item.get("nodes") or []:
        if isinstance(candidate, dict) and candidate.get("side") == "base" and candidate.get("match_key") == match_key:
            return candidate
    return None


def _evidence(path: str, file_item: dict[str, Any], node: dict[str, Any], resolved: dict[str, Any]) -> dict[str, Any]:
    after = _slice_record(node, missing_reason="source_missing")
    before = _slice_record(_paired_before(file_item, node), missing_reason="no_base_node")
    evidence: dict[str, Any] = {
        "path": path,
        "node_id": node.get("node_id"),
        "node_kind": node.get("kind"),
        "structural_change_type": _change_type(file_item, node.get("node_id")),
        "lines": sorted(set(node.get("changed_lines") or [])),
        "qualified_name": node.get("qualified_name"),
        "start_line": node.get("start_line"),
        "end_line": node.get("end_line"),
        "impact_type": "pr_intrinsic_risk",
        "callee": resolved["callee"],
        "source_segment": after["source_segment"],
        "source_status": after["status"],
        "before": before,
        "after": after,
    }
    if isinstance(resolved.get("direct_name"), str):
        evidence["direct_callee_name"] = resolved["direct_name"]
    return evidence


def _raw_sql_finding(path: str, file_item: dict[str, Any], node: dict[str, Any], resolved: dict[str, Any]) -> dict[str, Any]:
    callee = str(resolved["callee"])
    return {
        "rule_id": RAW_SQL_RULE_ID,
        "severity": _RULES_BY_ID[RAW_SQL_RULE_ID]["severity"],
        "confidence": "structural",
        "message": _message(callee),
        "impact_type": "pr_intrinsic_risk",
        "evidence": [_evidence(path, file_item, node, resolved)],
        "suggested_action": _RULES_BY_ID[RAW_SQL_RULE_ID]["suggested_action"],
    }


def _changed_head_calls(file_item: dict[str, Any]) -> list[dict[str, Any]]:
    """Head calls that already intersect added lines.

    Stage 04 stores that intersection on ``changed_lines``. This is the same
    filter the code-smell detectors use. Nodes that do not intersect are absent
    or have an empty line list, and are not examined.
    """
    if file_item.get("parse_status", {}).get("head") == "failed":
        return []
    calls: list[dict[str, Any]] = []
    for node in file_item.get("nodes") or []:
        if not isinstance(node, dict):
            continue
        if node.get("side") == "head" and node.get("kind") == "call" and node.get("changed_lines"):
            calls.append(node)
    return calls


def _raw_sql_summary_gaps(gaps: list[dict[str, str]]) -> list[dict[str, Any]]:
    grouped: dict[tuple[str, str], list[str]] = {}
    for gap in gaps:
        grouped.setdefault((gap["path"], gap["reason"]), []).append(gap["node_id"])
    return [
        {"path": path, "reason": reason, "node_ids": sorted(set(node_ids))}
        for (path, reason), node_ids in sorted(grouped.items())
    ]


def collect_django_raw_sql(
    structure_record: dict[str, Any],
    enabled: set[str],
) -> tuple[list[dict[str, Any]], list[dict[str, Any]], dict[str, Any]]:
    """Return findings, summary gaps, and the outcome trace.

    One finding per matching call. Framework-boundary calls and unreadable
    callees are gaps, not hits and not completed misses.
    """
    if RAW_SQL_RULE_ID not in enabled:
        return [], [], {}
    findings: list[dict[str, Any]] = []
    gaps: list[dict[str, str]] = []
    examined = 0
    for file_item in structure_record.get("files") or []:
        if not isinstance(file_item, dict):
            continue
        path = str(file_item.get("path") or file_item.get("new_path") or file_item.get("old_path") or "")
        for node in _changed_head_calls(file_item):
            resolved = _resolve_call(node)
            kind = _classification(resolved)
            node_id = str(node.get("node_id") or "")
            if kind == "hit":
                examined += 1
                findings.append(_raw_sql_finding(path, file_item, node, resolved))
            elif kind == "examined":
                examined += 1
            elif kind == "framework":
                gaps.append({"path": path, "node_id": node_id, "reason": _REASON_FRAMEWORK})
            else:
                gaps.append({"path": path, "node_id": node_id, "reason": _REASON_DETAILS})
    findings.sort(
        key=lambda item: (
            item["evidence"][0].get("path") or "",
            item["evidence"][0].get("start_line") or 0,
            item["evidence"][0].get("node_id") or "",
        )
    )
    return findings, _raw_sql_summary_gaps(gaps), {"examined": examined, "gaps": gaps}


def _is_squashed_migration(file_item: dict[str, Any], path: str) -> bool:
    return is_squashed_migration_file(file_item, path)


def _collect_destructive(file_item: dict[str, Any], enabled: set[str]) -> tuple[list, list, dict]:
    if DESTRUCTIVE_RULE_ID not in enabled:
        return [], [], {}
    path = _path(file_item)
    findings: list[dict[str, Any]] = []
    gaps: list[dict[str, str]] = []
    examined = 0
    in_migrations = _migrations_path(path)
    for node in _nodes(file_item, side="head", kind="call"):
        if not _changed(node):
            continue
        details = node.get("details") if isinstance(node.get("details"), dict) else {}
        segment = _last_segment(details.get("direct_callee_name") if details.get("direct_callee_name") else details.get("callee"))
        if segment is None:
            if details.get("callee") or details.get("direct_callee_name") or node.get("source_segment_truncated"):
                gaps.append({"path": path, "node_id": str(node.get("node_id") or ""), "reason": _REASON_DETAILS})
            continue
        if segment in _RUN_OPS:
            gaps.append({"path": path, "node_id": str(node.get("node_id") or ""), "reason": _REASON_FRAMEWORK})
            continue
        if segment in _DESTRUCTIVE:
            if not in_migrations:
                gaps.append({"path": path, "node_id": str(node.get("node_id") or ""), "reason": _REASON_FRAMEWORK})
                continue
            examined += 1
            findings.append(_finding(
                DESTRUCTIVE_RULE_ID,
                f"迁移调用 {segment}。此线索只标记破坏性迁移操作类名，不表示生产库已丢数据。",
                _base_evidence(
                    path, node,
                    impact_type="external_impact",
                    operation_name=segment,
                    callee=details.get("callee"),
                ),
                "external_impact",
            ))
        else:
            if in_migrations:
                examined += 1
    return findings, gaps, {"examined": examined, "gaps": gaps}


def _null_from_details(details: dict[str, Any]) -> Any:
    if "null_literal" in details:
        return details.get("null_literal")
    return None


def _has_default(details: dict[str, Any]) -> bool | None:
    if "has_default_keyword" in details:
        return bool(details.get("has_default_keyword"))
    return None


def _field_call_segment(node: dict[str, Any]) -> str:
    return str(node.get("source_segment") or "")


def _is_field_ctor(callee: str | None) -> bool:
    segment = _last_segment(callee)
    if segment is None:
        return False
    return bool(_FIELD_SUFFIX.search(segment)) or segment in {"ForeignKey", "OneToOneField", "ManyToManyField"}


def _null_state_from_segment(segment: str, *, truncated: bool, details: dict[str, Any]) -> dict[str, Any]:
    if truncated:
        return {"status": "unsupported"}
    has_default = _has_default(details)
    null_literal = _null_from_details(details)
    # Prefer structured fields when present; still require readable default presence.
    if has_default is None:
        # fall back to source text
        if "default=" in segment:
            has_default = True
        elif "**" in segment:
            return {"status": "unsupported"}
        else:
            has_default = False
    if null_literal == "unreadable":
        return {"status": "unsupported"}
    if null_literal is True:
        null_state = "true"
    elif null_literal is False:
        null_state = "false"
    elif "null=" not in segment:
        null_state = "absent"
    else:
        # present in text but structured value missing
        if re.search(r"null\s*=\s*True", segment):
            null_state = "true"
        elif re.search(r"null\s*=\s*False", segment):
            null_state = "false"
        else:
            return {"status": "unsupported"}
    return {"status": "ready", "null": null_state, "has_default": has_default}


def _migration_field_call_facts(segment: str) -> dict[str, Any]:
    """Parse migration AddField/AlterField call AST to inspect its ``field=`` constructor."""
    tree = _parse_expr(segment)
    if not isinstance(tree, ast.Call):
        return {"status": "fallback"}
    if any(kw.arg is None for kw in tree.keywords):
        return {"status": "unsupported"}
    field_expr: ast.AST | None = None
    for kw in tree.keywords:
        if kw.arg == "field":
            field_expr = kw.value
            break
    if field_expr is None and len(tree.args) >= 3:
        field_expr = tree.args[2]
    if not isinstance(field_expr, ast.Call):
        return {"status": "fallback"}
    if any(kw.arg is None for kw in field_expr.keywords):
        return {"status": "unsupported"}
    ctor_name = _expr_last_segment(field_expr.func)
    has_default = False
    null_state = "absent"
    auto_populated = ctor_name in _AUTO_PK_FIELDS
    for kw in field_expr.keywords:
        if kw.arg == "default":
            has_default = True
        elif kw.arg == "null":
            if isinstance(kw.value, ast.Constant) and isinstance(kw.value.value, bool):
                null_state = "true" if kw.value.value else "false"
            else:
                return {"status": "unsupported"}
        elif kw.arg in {"auto_now", "auto_now_add"}:
            if isinstance(kw.value, ast.Constant) and kw.value.value is True:
                auto_populated = True
    return {
        "status": "ready",
        "ctor_name": ctor_name,
        "has_default": has_default,
        "null_state": null_state,
        "auto_populated": auto_populated,
    }


def _collect_non_null(file_item: dict[str, Any], enabled: set[str]) -> tuple[list, list, dict]:
    if NON_NULL_RULE_ID not in enabled:
        return [], [], {}
    path = _path(file_item)
    findings: list[dict[str, Any]] = []
    gaps: list[dict[str, str]] = []
    examined = 0
    in_migrations = _migrations_path(path)

    # model field assignments (only outside migration files; migrations use AddField/AlterField below)
    if not in_migrations:
        base_fields = {
            str(node.get("qualified_name") or node.get("name")): node
            for node in _nodes(file_item, side="base", kind="field")
            if "." in str(node.get("qualified_name") or "")
        }
        for node in _nodes(file_item, side="head", kind="field"):
            if not _changed(node):
                continue
            qname = str(node.get("qualified_name") or node.get("name") or "")
            if "." not in qname:
                continue
            details = node.get("details") if isinstance(node.get("details"), dict) else {}
            segment = _field_call_segment(node)
            # only field constructors
            if "Field" not in segment and "ForeignKey" not in segment and "OneToOne" not in segment and "ManyToMany" not in segment:
                continue
            if _MANY_TO_MANY_FIELD.search(segment):
                examined += 1
                continue
            head_state = _null_state_from_segment(segment, truncated=bool(node.get("source_segment_truncated")), details=details)
            node_id = str(node.get("node_id") or "")
            if head_state["status"] != "ready":
                gaps.append({"path": path, "node_id": node_id, "reason": _REASON_DETAILS})
                continue
            base = base_fields.get(qname)
            if base is None:
                # new model field on possibly new model — CreateModel / new class body is NotFound
                examined += 1
                continue
            base_details = base.get("details") if isinstance(base.get("details"), dict) else {}
            base_state = _null_state_from_segment(
                str(base.get("source_segment") or ""),
                truncated=bool(base.get("source_segment_truncated")),
                details=base_details,
            )
            if base_state["status"] != "ready":
                gaps.append({"path": path, "node_id": node_id, "reason": _REASON_DETAILS})
                continue
            examined += 1
            tightened = base_state["null"] == "true" and head_state["null"] in {"false", "absent"}
            if tightened and not head_state["has_default"]:
                findings.append(_finding(
                    NON_NULL_RULE_ID,
                    f"字段 {qname} 的 null 约束收紧且未见 default=。此线索不表示迁移已失败。",
                    _base_evidence(
                        path, node,
                        impact_type="external_impact",
                        field_name=qname,
                        null_before=base_state["null"],
                        null_after=head_state["null"],
                    ),
                    "external_impact",
                ))

    # migration AlterField / AddField
    is_squashed = in_migrations and _is_squashed_migration(file_item, path)
    for node in _nodes(file_item, side="head", kind="call"):
        if not _changed(node):
            continue
        details = node.get("details") if isinstance(node.get("details"), dict) else {}
        segment_name = _last_segment(details.get("callee") or details.get("direct_callee_name"))
        if segment_name not in {"AlterField", "AddField"}:
            continue
        if not in_migrations:
            gaps.append({"path": path, "node_id": str(node.get("node_id") or ""), "reason": _REASON_FRAMEWORK})
            continue
        segment = str(node.get("source_segment") or "")
        truncated = bool(node.get("source_segment_truncated"))
        if truncated:
            gaps.append({"path": path, "node_id": str(node.get("node_id") or ""), "reason": _REASON_DETAILS})
            continue
        if _MANY_TO_MANY_FIELD.search(segment):
            examined += 1
            continue

        parsed_field = _migration_field_call_facts(segment)
        if parsed_field["status"] == "unsupported":
            gaps.append({"path": path, "node_id": str(node.get("node_id") or ""), "reason": _REASON_DETAILS})
            continue
        if parsed_field["status"] == "ready":
            if parsed_field["ctor_name"] == "ManyToManyField":
                examined += 1
                continue
            has_default = bool(parsed_field["has_default"])
            null_true = parsed_field["null_state"] == "true"
            null_false = parsed_field["null_state"] == "false"
            auto_populated = bool(parsed_field["auto_populated"])
        else:
            has_default = "default=" in segment
            null_true = bool(re.search(r"null\s*=\s*True", segment))
            null_false = bool(re.search(r"null\s*=\s*False", segment))
            auto_populated = False

        examined += 1
        if segment_name == "AddField":
            if is_squashed or auto_populated:
                continue
            if not null_true and not has_default:
                findings.append(_finding(
                    NON_NULL_RULE_ID,
                    "迁移 AddField 未见 null=True 且未见 default=。此线索不表示迁移已失败。",
                    _base_evidence(path, node, impact_type="external_impact", operation_name="AddField"),
                    "external_impact",
                ))
            continue
        # AlterField: explicit null=False without default
        if null_false and not has_default and not auto_populated:
            findings.append(_finding(
                NON_NULL_RULE_ID,
                "迁移 AlterField 呈现 null 收紧且未见 default=。此线索不表示迁移已失败。",
                _base_evidence(path, node, impact_type="external_impact", operation_name="AlterField"),
                "external_impact",
            ))
    return findings, gaps, {"examined": examined, "gaps": gaps}


def _signal_from_receiver_call(segment: str, *, truncated: bool) -> dict[str, Any]:
    if truncated:
        return {"status": "unsupported"}
    tree = _parse_expr(segment)
    if tree is None:
        return {"status": "unsupported"}
    if not isinstance(tree, ast.Call) or _expr_last_segment(tree.func) != "receiver":
        return {"status": "other"}
    if not tree.args:
        return {"status": "unsupported"}
    names: list[str] = []
    first = tree.args[0]
    candidates = first.elts if isinstance(first, (ast.List, ast.Tuple)) else [first]
    for item in candidates:
        name = _expr_last_segment(item)
        if name is None:
            return {"status": "unsupported"}
        names.append(name)
    if any(name in _SIGNAL_NAMES for name in names):
        return {"status": "closed", "signals": names}
    return {"status": "framework", "signals": names}


def _custom_signal_names(file_item: dict[str, Any]) -> set[str]:
    """Names bound to ``Signal(...)`` in head nodes of the same file."""
    names: set[str] = set()
    for node in _nodes(file_item, side="head"):
        if node.get("kind") not in {"field", "literal_binding"}:
            continue
        match = _CUSTOM_SIGNAL_BINDING.match(str(node.get("source_segment") or ""))
        if match:
            names.add(match.group(1))
    return names


def _collect_signal_leak(file_item: dict[str, Any], enabled: set[str]) -> tuple[list, list, dict]:
    if SIGNAL_LEAK_ID not in enabled:
        return [], [], {}
    path = _path(file_item)
    findings: list[dict[str, Any]] = []
    gaps: list[dict[str, str]] = []
    examined = 0
    seen_receiver_segments: set[str] = set()
    custom_signals = _custom_signal_names(file_item)
    for node in _nodes(file_item, side="head", kind="call"):
        if not _changed(node):
            continue
        details = node.get("details") if isinstance(node.get("details"), dict) else {}
        callee = str(details.get("callee") or "")
        last = _last_segment(callee)
        node_id = str(node.get("node_id") or "")
        keyword_names = details.get("keyword_names")
        if not isinstance(keyword_names, list):
            keyword_names = []
        has_star_kwargs = any(item is None for item in keyword_names)
        kw_set = {str(item) for item in keyword_names if isinstance(item, str)}
        if last == "connect":
            if "." not in callee:
                # Bare connect(...) is not a signal registration surface on the card.
                continue
            receiver = callee.rsplit(".", 1)[0]
            signal_name = _last_segment(receiver)
            if signal_name is None:
                # Card section 6: an unreadable receiver is a known miss, not a gap.
                continue
            if signal_name not in _SIGNAL_NAMES:
                # Card: names outside the closed set (request_finished, task signals,
                # custom Signal()) are Unanalyzed with missing_framework_context.
                if (
                    signal_name in _OUT_OF_SET_SIGNALS
                    or signal_name in _TASK_SIGNALS
                    or signal_name in custom_signals
                    or kw_set & _SIGNAL_CONNECT_KEYWORDS
                ):
                    gaps.append({"path": path, "node_id": node_id, "reason": _REASON_FRAMEWORK})
                continue
            if has_star_kwargs:
                gaps.append({"path": path, "node_id": node_id, "reason": _REASON_DETAILS})
                continue
            args_count = details.get("args_count")
            if not isinstance(args_count, int):
                gaps.append({"path": path, "node_id": node_id, "reason": _REASON_DETAILS})
                continue
            if args_count >= 4:
                gaps.append({"path": path, "node_id": node_id, "reason": _REASON_DETAILS})
                continue
            examined += 1
            if "dispatch_uid" in kw_set:
                continue
            findings.append(_finding(
                SIGNAL_LEAK_ID,
                f"信号 {signal_name}.connect 缺少 dispatch_uid。此线索不表示接收器已重复执行。",
                _base_evidence(
                    path, node,
                    impact_type="pr_intrinsic_risk",
                    signal_name=signal_name,
                    connect_form="connect",
                    keyword_names=sorted(kw_set),
                    args_count=args_count,
                ),
                "pr_intrinsic_risk",
            ))
            continue
        if last == "receiver":
            segment = str(node.get("source_segment") or "")
            classified = _signal_from_receiver_call(
                segment,
                truncated=bool(node.get("source_segment_truncated")),
            )
            if classified["status"] == "unsupported":
                gaps.append({"path": path, "node_id": node_id, "reason": _REASON_DETAILS})
                continue
            if classified["status"] == "framework":
                gaps.append({"path": path, "node_id": node_id, "reason": _REASON_FRAMEWORK})
                continue
            if classified["status"] != "closed":
                examined += 1
                continue
            if has_star_kwargs:
                gaps.append({"path": path, "node_id": node_id, "reason": _REASON_DETAILS})
                continue
            examined += 1
            seen_receiver_segments.add(segment)
            if "dispatch_uid" in kw_set:
                continue
            signal_name = next(name for name in classified["signals"] if name in _SIGNAL_NAMES)
            findings.append(_finding(
                SIGNAL_LEAK_ID,
                f"@receiver({signal_name}) 缺少 dispatch_uid。此线索不表示接收器已重复执行。",
                _base_evidence(
                    path, node,
                    impact_type="pr_intrinsic_risk",
                    signal_name=signal_name,
                    connect_form="receiver",
                    keyword_names=sorted(kw_set),
                ),
                "pr_intrinsic_risk",
            ))
    for node in _nodes(file_item, side="head", kind="decorator"):
        if not _changed(node):
            continue
        details = node.get("details") if isinstance(node.get("details"), dict) else {}
        expression = str(details.get("expression") or node.get("source_segment") or "")
        if _decorator_name(expression) != "receiver":
            continue
        if expression in seen_receiver_segments:
            continue
        node_id = str(node.get("node_id") or "")
        classified = _signal_from_receiver_call(expression, truncated=bool(node.get("source_segment_truncated")))
        if classified["status"] == "unsupported":
            gaps.append({"path": path, "node_id": node_id, "reason": _REASON_DETAILS})
            continue
        if classified["status"] == "framework":
            gaps.append({"path": path, "node_id": node_id, "reason": _REASON_FRAMEWORK})
            continue
        if classified["status"] != "closed":
            continue
        examined += 1
        if "dispatch_uid" in expression:
            continue
        signal_name = next(name for name in classified["signals"] if name in _SIGNAL_NAMES)
        findings.append(_finding(
            SIGNAL_LEAK_ID,
            f"@receiver({signal_name}) 缺少 dispatch_uid。此线索不表示接收器已重复执行。",
            _base_evidence(
                path, node,
                impact_type="pr_intrinsic_risk",
                signal_name=signal_name,
                connect_form="receiver",
            ),
            "pr_intrinsic_risk",
        ))
    return findings, gaps, {"examined": examined, "gaps": gaps}


def _is_field_ctor_name(name: str | None) -> bool:
    if not name:
        return False
    return bool(_FIELD_CTOR.search(name)) or name in {"ForeignKey", "OneToOneField", "ManyToManyField"}


def _class_model_status(klass: dict[str, Any]) -> dict[str, Any]:
    return classify_class_framework_bases(klass, NATIVE_MODEL_BASES)


def _field_ctor_segment(node: dict[str, Any]) -> str | None:
    segment = str(node.get("source_segment") or "")
    if "=" in segment:
        return segment.split("=", 1)[1].strip()
    return segment or None


def _collect_field_rename(file_item: dict[str, Any], enabled: set[str]) -> tuple[list, list, dict]:
    if FIELD_RENAME_ID not in enabled:
        return [], [], {}
    path = _path(file_item)
    findings: list[dict[str, Any]] = []
    gaps: list[dict[str, str]] = []
    examined = 0
    if _migrations_path(path):
        return [], [], {}

    classes: dict[str, dict[str, Any]] = {}
    for side in ("base", "head"):
        for klass in _nodes(file_item, side=side, kind="class"):
            name = str(klass.get("qualified_name") or klass.get("name") or "")
            if name.endswith(".Meta"):
                continue
            classes.setdefault(name, {})[side] = klass

    for class_name, sides in classes.items():
        if "base" not in sides or "head" not in sides:
            continue
        status = _class_model_status(sides["head"])
        if status["status"] == "out":
            status = _class_model_status(sides["base"])
        node_id = str(sides["head"].get("node_id") or "")
        if status["status"] == "framework":
            if _changed(sides["head"]) or _changed(sides["base"]):
                gaps.append({"path": path, "node_id": node_id, "reason": _REASON_FRAMEWORK})
            continue
        if status["status"] != "applicable":
            continue

        def inventory(side: str) -> dict[str, dict[str, Any]]:
            out: dict[str, dict[str, Any]] = {}
            for node in _nodes(file_item, side=side, kind="field"):
                qname = str(node.get("qualified_name") or "")
                if not qname.startswith(class_name + "."):
                    continue
                details = node.get("details") if isinstance(node.get("details"), dict) else {}
                if details.get("meta_option"):
                    continue
                field_name = str(node.get("name") or "")
                ctor_text = _field_ctor_segment(node)
                ctor = _last_segment(ctor_text.split("(")[0] if ctor_text else None)
                if not _is_field_ctor_name(ctor):
                    continue
                keywords = details.get("value_keyword_names")
                if not isinstance(keywords, list):
                    keywords = None
                out[field_name] = {
                    "node": node,
                    "ctor": ctor,
                    "keywords": keywords,
                    "segment": str(node.get("source_segment") or ""),
                }
            return out

        base_fields = inventory("base")
        head_fields = inventory("head")
        removed = sorted(set(base_fields) - set(head_fields))
        added = sorted(set(head_fields) - set(base_fields))
        if not removed and not added:
            if any(_changed(item["node"]) for item in head_fields.values()):
                examined += 1
            continue
        if len(removed) != 1 or len(added) != 1:
            if any(_changed(base_fields[name]["node"]) for name in removed) or any(
                _changed(head_fields[name]["node"]) for name in added
            ):
                gaps.append({"path": path, "node_id": node_id, "reason": _REASON_FRAMEWORK})
            continue
        old_name, new_name = removed[0], added[0]
        old = base_fields[old_name]
        new = head_fields[new_name]
        if not (_changed(old["node"]) or _changed(new["node"])):
            continue
        if old["ctor"] != new["ctor"]:
            gaps.append({"path": path, "node_id": node_id, "reason": _REASON_FRAMEWORK})
            continue
        keywords = new["keywords"]
        if keywords is None:
            keywords = []
            for call in _nodes(file_item, side="head", kind="call"):
                if not _changed(call):
                    continue
                if _last_segment((call.get("details") or {}).get("callee")) == new["ctor"]:
                    kw = (call.get("details") or {}).get("keyword_names")
                    if isinstance(kw, list):
                        keywords = kw
                        break
        if any(item is None for item in (keywords or [])):
            gaps.append({"path": path, "node_id": str(new["node"].get("node_id") or ""), "reason": _REASON_DETAILS})
            continue
        kw_set = {str(item) for item in (keywords or []) if isinstance(item, str)}
        if "db_column" in new["segment"] or "db_column" in kw_set:
            examined += 1
            continue
        examined += 1
        findings.append(_finding(
            FIELD_RENAME_ID,
            f"模型 {class_name} 字段 {old_name} → {new_name} 且未见 db_column。此线索不表示列数据已丢失。",
            _base_evidence(
                path, new["node"],
                impact_type="external_impact",
                class_name=class_name,
                old_field=old_name,
                new_field=new_name,
                constructor_name=new["ctor"],
            ),
            "external_impact",
        ))
    return findings, gaps, {"examined": examined, "gaps": gaps}


_FILE_COLLECTORS = {
    DESTRUCTIVE_RULE_ID: _collect_destructive,
    NON_NULL_RULE_ID: _collect_non_null,
    SIGNAL_LEAK_ID: _collect_signal_leak,
    FIELD_RENAME_ID: _collect_field_rename,
    **DJANGO_MIGRATION_EXTRA_COLLECTORS,
}


def collect_data_findings(
    structure_record: dict[str, Any],
    enabled: set[str],
) -> tuple[list[dict[str, Any]], list[dict[str, Any]], dict[str, dict[str, Any]]]:
    findings, gaps, trace = run_file_collectors(structure_record, enabled, _FILE_COLLECTORS)
    if RAW_SQL_RULE_ID in enabled:
        raw_findings, raw_gaps, raw_trace = collect_django_raw_sql(structure_record, enabled)
        findings.extend(raw_findings)
        gaps.extend(raw_gaps)
        trace[RAW_SQL_RULE_ID] = raw_trace
    return findings, gaps, trace
