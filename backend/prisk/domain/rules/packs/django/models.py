"""Django pack model & data-access rules: raw SQL execution and field renames without db_column."""

from __future__ import annotations

import ast
import re
import textwrap
from typing import Any

from ....ast.framework_bases import NATIVE_MODEL_BASES, classify_class_framework_bases
from ...core.base import (
    REASON_DETAILS as _REASON_DETAILS,
    REASON_FRAMEWORK as _REASON_FRAMEWORK,
    base_evidence as _base_evidence,
    has_changed_lines as _changed,
    is_migrations_path as _migrations_path,
    is_test_file as _is_test_file,
    last_segment as _last_segment,
    lookup_rule_meta as _lookup_rule_meta,
    make_finding as _finding,
    nodes_by_side as _nodes,
    record_path as _path,
)


RAW_SQL_RULE_ID = "data.django_raw_sql_execution"
FIELD_RENAME_ID = "data.django_field_rename_without_db_column"

_FIELD_CTOR = re.compile(r"(?:Field|ForeignKey|OneToOneField|ManyToManyField)$")
_HIT_SEGMENTS = frozenset({"execute", "executemany", "raw"})
_DIRECT_HIT = "RawSQL"
_FRAMEWORK_SEGMENTS = frozenset({"extra", "callproc"})
_SCHEMA_EDITOR = "schema_editor"
_IDENTIFIER = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*$")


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
        "severity": _lookup_rule_meta(RAW_SQL_RULE_ID)["severity"],
        "confidence": "structural",
        "message": _message(callee),
        "impact_type": "pr_intrinsic_risk",
        "evidence": [_evidence(path, file_item, node, resolved)],
        "suggested_action": _lookup_rule_meta(RAW_SQL_RULE_ID)["suggested_action"],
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
    if _migrations_path(path) or _is_test_file(file_item, path):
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

DJANGO_MODEL_FILE_COLLECTORS = {
    FIELD_RENAME_ID: _collect_field_rename,
}
