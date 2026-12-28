"""Pydantic BaseModel rules: required field added, field removed/type changed, sensitive field exposed."""

from __future__ import annotations

import re
from typing import Any

from ...core.base import (
    REASON_DETAILS as _REASON_DETAILS,
    REASON_FRAMEWORK as _REASON_FRAMEWORK,
    base_evidence as _base_evidence,
    has_changed_lines as _changed,
    is_test_file as _is_test_file,
    make_finding as _finding,
    nodes_by_side as _nodes,
    record_path as _path,
)
from .common import (
    changed_head_field_names,
    changed_side_field_names,
    class_header_untouched,
    class_member_names,
    classify_pydantic_class,
    collect_side_classes,
    extract_class_model_inventory,
    is_response_semantic_model,
    is_widening_to_optional,
    response_model_references_in_file,
)


REQUIRED_FIELD_ADDED_ID = "api.pydantic_required_field_added"
FIELD_REMOVED_OR_TYPE_ID = "api.pydantic_field_removed_or_type_changed"
SENSITIVE_FIELD_EXPOSED_ID = "auth.pydantic_sensitive_field_exposed"

_SENSITIVE_FIELD_EXACT: frozenset[str] = frozenset({
    "password",
    "hashed_password",
    "password_hash",
    "passwd",
    "pwd",
    "secret",
    "secret_key",
    "api_secret",
    "client_secret",
    "private_key",
    "access_token",
    "refresh_token",
    "auth_token",
    "session_token",
    "id_token",
    "token",
    "salt",
    "ssn",
})

_SENSITIVE_FIELD_EXEMPT: frozenset[str] = frozenset({
    "csrf_token",
    "xsrf_token",
    "anti_csrf_token",
})

_SENSITIVE_SAFE_MODIFIERS: frozenset[str] = frozenset({
    "has",
    "is",
    "count",
    "type",
    "expires",
    "expiry",
    "expired",
    "updated",
    "created",
    "changed",
    "length",
    "hint",
    "prefix",
    "last4",
    "masked",
    "required",
    "enabled",
})


def _is_sensitive_field_name(name: str) -> bool:
    lower = name.lower().strip()
    if lower in _SENSITIVE_FIELD_EXEMPT:
        return False
    if lower in _SENSITIVE_FIELD_EXACT:
        return True
    tokens = [tok for tok in re.split(r"[^a-z0-9]+", lower) if tok]
    if not tokens:
        return False
    token_set = set(tokens)
    if token_set & _SENSITIVE_SAFE_MODIFIERS:
        return False
    return bool(token_set & {"password", "passwd", "secret", "token"}) or (
        "private" in token_set and "key" in token_set
    )


def _collect_required_field_added(
    file_item: dict[str, Any],
    enabled: set[str],
) -> tuple[list[dict[str, Any]], list[dict[str, str]], dict[str, Any]]:
    if REQUIRED_FIELD_ADDED_ID not in enabled:
        return [], [], {}
    path = _path(file_item)
    if _is_test_file(file_item, path):
        return [], [], {"examined": 0, "gaps": []}

    base_classes = collect_side_classes(file_item, "base")
    head_classes = collect_side_classes(file_item, "head")
    findings: list[dict[str, Any]] = []
    gaps: list[dict[str, str]] = []
    examined = 0

    for qname, head_cls in sorted(head_classes.items()):
        if not _changed(head_cls):
            continue
        status = classify_pydantic_class(head_cls, include_model=True, include_settings=False)
        node_id = str(head_cls.get("node_id") or "")
        if status["status"] == "framework":
            gaps.append({"path": path, "node_id": node_id, "reason": _REASON_FRAMEWORK})
            continue
        if status["status"] != "applicable":
            continue

        base_cls = base_classes.get(qname)
        if base_cls is None and not class_header_untouched(head_cls):
            # Pure new BaseModel class does not break existing callers.
            examined += 1
            continue

        head_inv = extract_class_model_inventory(head_cls, file_item, "head")
        if head_inv["status"] != "ok":
            gaps.append({"path": path, "node_id": node_id, "reason": _REASON_DETAILS})
            continue

        head_fields = head_inv["fields"]
        if base_cls is None:
            # Existing class modified by pure line additions (no base_lines deleted).
            examined += 1
            added_names = changed_head_field_names(file_item, qname)
            added_required = sorted(
                fname for fname in added_names
                if fname in head_fields and head_fields[fname]["required"]
            )
            tightened_required: list[str] = []
        else:
            base_inv = extract_class_model_inventory(base_cls, file_item, "base")
            if base_inv["status"] != "ok":
                gaps.append({"path": path, "node_id": node_id, "reason": _REASON_DETAILS})
                continue
            examined += 1
            base_fields = base_inv["fields"]
            if base_inv["complete"]:
                added_required = sorted(
                    fname for fname, meta in head_fields.items()
                    if fname not in base_fields and meta["required"]
                )
            else:
                changed_head = changed_head_field_names(file_item, qname)
                base_members = class_member_names(base_cls)
                added_required = sorted(
                    fname for fname, meta in head_fields.items()
                    if fname in changed_head and fname not in base_members and fname not in base_fields and meta["required"]
                )
            tightened_required = sorted(
                fname for fname, meta in head_fields.items()
                if fname in base_fields and not base_fields[fname]["required"] and meta["required"]
            )
        if added_required or tightened_required:
            parts: list[str] = []
            if added_required:
                parts.append(f"新增必填字段 {added_required}")
            if tightened_required:
                parts.append(f"将可选字段收紧为必填 {tightened_required}")
            findings.append(_finding(
                REQUIRED_FIELD_ADDED_ID,
                f"Pydantic 模型 {qname} {'、'.join(parts)}，可能导致未传该字段的既有请求校验失败。",
                _base_evidence(
                    path,
                    head_cls,
                    impact_type="external_impact",
                    model_name=qname,
                    added_required_fields=added_required,
                    tightened_required_fields=tightened_required,
                ),
                "external_impact",
            ))

    return findings, gaps, {"examined": examined, "gaps": gaps}


def _collect_field_removed_or_type_changed(
    file_item: dict[str, Any],
    enabled: set[str],
) -> tuple[list[dict[str, Any]], list[dict[str, str]], dict[str, Any]]:
    if FIELD_REMOVED_OR_TYPE_ID not in enabled:
        return [], [], {}
    path = _path(file_item)
    if _is_test_file(file_item, path):
        return [], [], {"examined": 0, "gaps": []}

    base_classes = collect_side_classes(file_item, "base")
    head_classes = collect_side_classes(file_item, "head")
    findings: list[dict[str, Any]] = []
    gaps: list[dict[str, str]] = []
    examined = 0

    for qname, head_cls in sorted(head_classes.items()):
        if not _changed(head_cls):
            continue
        status = classify_pydantic_class(head_cls, include_model=True, include_settings=False)
        node_id = str(head_cls.get("node_id") or "")
        if status["status"] == "framework":
            gaps.append({"path": path, "node_id": node_id, "reason": _REASON_FRAMEWORK})
            continue
        if status["status"] != "applicable":
            continue

        base_cls = base_classes.get(qname)
        if base_cls is None:
            examined += 1
            continue

        base_inv = extract_class_model_inventory(base_cls, file_item, "base")
        head_inv = extract_class_model_inventory(head_cls, file_item, "head")
        if base_inv["status"] != "ok" or head_inv["status"] != "ok":
            gaps.append({"path": path, "node_id": node_id, "reason": _REASON_DETAILS})
            continue

        examined += 1
        base_fields = base_inv["fields"]
        head_fields = head_inv["fields"]
        if head_inv["complete"]:
            removed_fields = sorted(set(base_fields) - set(head_fields))
        else:
            changed_base = changed_side_field_names(file_item, "base", qname)
            head_members = class_member_names(head_cls)
            removed_fields = sorted(
                fname for fname in (set(base_fields) - set(head_fields))
                if fname in changed_base and fname not in head_members
            )
        type_changes: list[dict[str, str | None]] = []
        for fname in sorted(set(base_fields) & set(head_fields)):
            b_type = base_fields[fname]["type_expr"]
            h_type = head_fields[fname]["type_expr"]
            if b_type is None or h_type is None or b_type == h_type:
                continue
            if is_widening_to_optional(base_fields[fname]["annotation_ast"], head_fields[fname]["annotation_ast"]):
                continue
            type_changes.append({"field": fname, "before": b_type, "after": h_type})

        if removed_fields or type_changes:
            parts: list[str] = []
            if removed_fields:
                parts.append(f"删除既有字段 {removed_fields}")
            if type_changes:
                desc = [f"{item['field']}: {item['before']} → {item['after']}" for item in type_changes]
                parts.append(f"字段类型变更 ({', '.join(desc)})")
            findings.append(_finding(
                FIELD_REMOVED_OR_TYPE_ID,
                f"Pydantic 模型 {qname} 发生破坏性结构变更：{'；'.join(parts)}。",
                _base_evidence(
                    path,
                    head_cls,
                    impact_type="external_impact",
                    model_name=qname,
                    removed_fields=removed_fields,
                    type_changes=type_changes,
                ),
                "external_impact",
            ))

    # Pure-deletion case: existing BaseModel had field line(s) deleted with zero lines added (head_lines == []).
    for qname in sorted(set(base_classes) - set(head_classes)):
        base_cls = base_classes[qname]
        if not _changed(base_cls) or not class_header_untouched(base_cls):
            continue
        status = classify_pydantic_class(base_cls, include_model=True, include_settings=False)
        node_id = str(base_cls.get("node_id") or "")
        if status["status"] == "framework":
            gaps.append({"path": path, "node_id": node_id, "reason": _REASON_FRAMEWORK})
            continue
        if status["status"] != "applicable":
            continue
        base_inv = extract_class_model_inventory(base_cls, file_item, "base")
        if base_inv["status"] != "ok":
            gaps.append({"path": path, "node_id": node_id, "reason": _REASON_DETAILS})
            continue
        deleted_fields = sorted({
            str(node.get("name") or "")
            for node in _nodes(file_item, side="base", kind="field")
            if _changed(node)
            and str((node.get("details") or {}).get("scope") or "") == qname
            and str(node.get("name") or "") in base_inv["fields"]
        })
        examined += 1
        if deleted_fields:
            findings.append(_finding(
                FIELD_REMOVED_OR_TYPE_ID,
                f"Pydantic 模型 {qname} 发生破坏性结构变更：删除既有字段 {deleted_fields}。",
                _base_evidence(
                    path,
                    base_cls,
                    impact_type="external_impact",
                    model_name=qname,
                    removed_fields=deleted_fields,
                    type_changes=[],
                ),
                "external_impact",
            ))

    return findings, gaps, {"examined": examined, "gaps": gaps}


def _collect_sensitive_field_exposed(
    file_item: dict[str, Any],
    enabled: set[str],
) -> tuple[list[dict[str, Any]], list[dict[str, str]], dict[str, Any]]:
    if SENSITIVE_FIELD_EXPOSED_ID not in enabled:
        return [], [], {}
    path = _path(file_item)
    if _is_test_file(file_item, path):
        return [], [], {"examined": 0, "gaps": []}

    base_classes = collect_side_classes(file_item, "base")
    head_classes = collect_side_classes(file_item, "head")
    response_refs = response_model_references_in_file(file_item, "head")
    findings: list[dict[str, Any]] = []
    gaps: list[dict[str, str]] = []
    examined = 0

    for qname, head_cls in sorted(head_classes.items()):
        if not _changed(head_cls):
            continue
        status = classify_pydantic_class(head_cls, include_model=True, include_settings=False)
        node_id = str(head_cls.get("node_id") or "")
        if status["status"] == "framework":
            gaps.append({"path": path, "node_id": node_id, "reason": _REASON_FRAMEWORK})
            continue
        if status["status"] != "applicable":
            continue

        if not is_response_semantic_model(qname, response_refs):
            # Explicitly examined a non-response BaseModel (e.g. *Create / *Request).
            examined += 1
            continue

        head_inv = extract_class_model_inventory(head_cls, file_item, "head")
        if head_inv["status"] != "ok":
            gaps.append({"path": path, "node_id": node_id, "reason": _REASON_DETAILS})
            continue

        base_cls = base_classes.get(qname)
        base_exposed: set[str] = set()
        base_complete = True
        if base_cls is not None:
            base_inv = extract_class_model_inventory(base_cls, file_item, "base")
            if base_inv["status"] != "ok":
                gaps.append({"path": path, "node_id": node_id, "reason": _REASON_DETAILS})
                continue
            base_complete = bool(base_inv["complete"])
            base_exposed = {
                fname for fname, meta in base_inv["fields"].items()
                if _is_sensitive_field_name(fname) and not meta["excluded"]
            }

        examined += 1
        if base_cls is None and class_header_untouched(head_cls):
            candidate_fields = changed_head_field_names(file_item, qname)
        elif base_cls is not None and not base_complete:
            base_members = class_member_names(base_cls)
            candidate_fields = {
                fname for fname in changed_head_field_names(file_item, qname)
                if fname not in base_members or fname in base_inv["fields"]
            }
        else:
            candidate_fields = set(head_inv["fields"])
        newly_exposed = sorted(
            fname for fname, meta in head_inv["fields"].items()
            if fname in candidate_fields
            and _is_sensitive_field_name(fname)
            and not meta["excluded"]
            and fname not in base_exposed
        )
        if newly_exposed:
            findings.append(_finding(
                SENSITIVE_FIELD_EXPOSED_ID,
                f"响应语义 Pydantic 模型 {qname} 暴露敏感字段 {newly_exposed}（未配置 Field(exclude=True)），存在敏感凭据随响应体泄露风险。",
                _base_evidence(
                    path,
                    head_cls,
                    impact_type="external_impact",
                    model_name=qname,
                    exposed_fields=newly_exposed,
                    referenced_by_response_model=(qname.rsplit(".", 1)[-1] in response_refs),
                ),
                "external_impact",
            ))

    return findings, gaps, {"examined": examined, "gaps": gaps}


PYDANTIC_MODEL_COLLECTORS = {
    REQUIRED_FIELD_ADDED_ID: _collect_required_field_added,
    FIELD_REMOVED_OR_TYPE_ID: _collect_field_removed_or_type_changed,
    SENSITIVE_FIELD_EXPOSED_ID: _collect_sensitive_field_exposed,
}
