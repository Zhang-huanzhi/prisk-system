"""DRF pack serializer rules: Meta.fields="__all__" exposure and read-only relaxation."""

from __future__ import annotations

import ast
from typing import Any

from ....ast.framework_bases import (
    NATIVE_MODEL_SERIALIZER_BASES,
    NATIVE_SERIALIZER_BASES,
    classify_class_framework_bases,
)
from ...core.base import (
    REASON_DETAILS as _REASON_DETAILS,
    REASON_FRAMEWORK as _REASON_FRAMEWORK,
    base_evidence as _base_evidence,
    expr_last_segment as _expr_last_segment,
    has_changed_lines as _changed,
    is_test_file as _is_test_file,
    make_finding as _finding,
    nodes_by_side as _nodes,
    parse_statement as _parse_statement,
    record_path as _path,
)


SERIALIZER_FIELDS_ALL_ID = "api.drf_serializer_fields_all_exposed"
SERIALIZER_READONLY_RELAXED_ID = "auth.drf_serializer_readonly_relaxed"

_INHERENTLY_READ_ONLY_SERIALIZER_FIELDS: frozenset[str] = frozenset({
    "ReadOnlyField",
    "SerializerMethodField",
    "HiddenField",
})


def _extract_assign_value(segment: str, expected_name: str, *, truncated: bool) -> dict[str, Any]:
    if truncated:
        return {"status": "unsupported"}
    stmt = _parse_statement(segment)
    if isinstance(stmt, ast.Assign) and len(stmt.targets) == 1:
        target = stmt.targets[0]
        if isinstance(target, ast.Name) and target.id == expected_name:
            return {"status": "ready", "value": stmt.value}
    elif isinstance(stmt, ast.AnnAssign) and isinstance(stmt.target, ast.Name) and stmt.target.id == expected_name:
        if stmt.value is None:
            return {"status": "unsupported"}
        return {"status": "ready", "value": stmt.value}
    return {"status": "unsupported"}



def _collect_serializer_fields_all(
    file_item: dict[str, Any],
    enabled: set[str],
) -> tuple[list[dict[str, Any]], list[dict[str, str]], dict[str, Any]]:
    if SERIALIZER_FIELDS_ALL_ID not in enabled:
        return [], [], {}
    path = _path(file_item)
    if _is_test_file(file_item, path):
        return [], [], {"examined": 0, "gaps": []}
    findings: list[dict[str, Any]] = []
    gaps: list[dict[str, str]] = []
    examined = 0

    head_classes = {
        str(node.get("qualified_name") or node.get("name") or ""): node
        for node in _nodes(file_item, side="head", kind="class")
    }
    base_fields = {
        str(node.get("qualified_name") or ""): node
        for node in _nodes(file_item, side="base", kind="field")
    }

    for node in _nodes(file_item, side="head", kind="field"):
        if not _changed(node):
            continue
        details = node.get("details") if isinstance(node.get("details"), dict) else {}
        meta_option = details.get("meta_option")
        if meta_option not in {"fields", "exclude"}:
            continue
        qname = str(node.get("qualified_name") or "")
        if ".Meta." not in qname:
            continue
        meta_owner = qname.rsplit(".", 1)[0]
        parent_name = meta_owner.rsplit(".", 1)[0]
        parent_klass = head_classes.get(parent_name)
        if parent_klass is None:
            continue
        status = classify_class_framework_bases(parent_klass, NATIVE_MODEL_SERIALIZER_BASES)
        node_id = str(node.get("node_id") or "")
        if status["status"] == "framework":
            gaps.append({"path": path, "node_id": node_id, "reason": _REASON_FRAMEWORK})
            continue
        if status["status"] != "applicable":
            continue

        meta_klass = head_classes.get(meta_owner)
        meta_details = (meta_klass or {}).get("details") if isinstance((meta_klass or {}).get("details"), dict) else {}
        if meta_details.get("meta_read_only_all") is True:
            examined += 1
            continue

        if bool(node.get("source_segment_truncated")) or details.get("meta_list_readable") is False:
            gaps.append({"path": path, "node_id": node_id, "reason": _REASON_DETAILS})
            continue

        list_kind = details.get("meta_list_kind")
        members = details.get("meta_list_members")
        base_node = base_fields.get(qname)
        base_details = (base_node or {}).get("details") if isinstance((base_node or {}).get("details"), dict) else {}

        if meta_option == "fields":
            examined += 1
            if list_kind != "all":
                continue
            if base_node is not None and base_details.get("meta_list_kind") == "all":
                continue
            findings.append(_finding(
                SERIALIZER_FIELDS_ALL_ID,
                f"序列化器 {parent_name} 的 Meta.fields 使用 '__all__' 全字段暴露。后续模型新增敏感字段将自动暴露，建议改为显式字段白名单。",
                _base_evidence(
                    path,
                    node,
                    impact_type="pr_intrinsic_risk",
                    class_name=parent_name,
                    meta_option="fields",
                    exposure_form="fields_all",
                ),
                "pr_intrinsic_risk",
            ))
            continue

        if meta_option == "exclude":
            examined += 1
            if list_kind != "list" or not isinstance(members, list) or len(members) > 0:
                continue
            if (
                base_node is not None
                and base_details.get("meta_list_kind") == "list"
                and isinstance(base_details.get("meta_list_members"), list)
                and len(base_details["meta_list_members"]) == 0
            ):
                continue
            findings.append(_finding(
                SERIALIZER_FIELDS_ALL_ID,
                f"序列化器 {parent_name} 的 Meta.exclude 为空列表/元组，等价于暴露模型全部字段，建议改为显式 Meta.fields 白名单。",
                _base_evidence(
                    path,
                    node,
                    impact_type="pr_intrinsic_risk",
                    class_name=parent_name,
                    meta_option="exclude",
                    exposure_form="empty_exclude",
                ),
                "pr_intrinsic_risk",
            ))
    return findings, gaps, {"examined": examined, "gaps": gaps}


def _field_read_only_state(segment: str, *, truncated: bool) -> dict[str, Any]:
    if truncated:
        return {"status": "unsupported"}
    stmt = _parse_statement(segment)
    value = None
    if isinstance(stmt, ast.Assign) and len(stmt.targets) == 1:
        value = stmt.value
    elif isinstance(stmt, ast.AnnAssign):
        value = stmt.value
    if not isinstance(value, ast.Call):
        return {"status": "other"}
    if any(kw.arg is None for kw in value.keywords):
        return {"status": "unsupported"}
    for kw in value.keywords:
        if kw.arg == "read_only":
            if isinstance(kw.value, ast.Constant) and isinstance(kw.value.value, bool):
                return {"status": "ready", "read_only": kw.value.value}
            return {"status": "unsupported"}
    if _expr_last_segment(value.func) in _INHERENTLY_READ_ONLY_SERIALIZER_FIELDS:
        return {"status": "ready", "read_only": True}
    return {"status": "ready", "read_only": False}


def _parse_extra_kwargs_readonly(segment: str, *, truncated: bool) -> dict[str, Any]:
    if truncated:
        return {"status": "unsupported"}
    stmt = _parse_statement(segment)
    value = None
    if isinstance(stmt, ast.Assign) and len(stmt.targets) == 1:
        value = stmt.value
    elif isinstance(stmt, ast.AnnAssign):
        value = stmt.value
    if not isinstance(value, ast.Dict):
        return {"status": "unsupported"}
    readonly_fields: set[str] = set()
    for key, val in zip(value.keys, value.values):
        if key is None:
            return {"status": "unsupported"}
        if not (isinstance(key, ast.Constant) and isinstance(key.value, str)):
            return {"status": "unsupported"}
        if not isinstance(val, ast.Dict):
            return {"status": "unsupported"}
        for sub_k, sub_v in zip(val.keys, val.values):
            if sub_k is None:
                return {"status": "unsupported"}
            if isinstance(sub_k, ast.Constant) and sub_k.value == "read_only":
                if isinstance(sub_v, ast.Constant) and isinstance(sub_v.value, bool):
                    if sub_v.value is True:
                        readonly_fields.add(key.value)
                else:
                    return {"status": "unsupported"}
    return {"status": "ready", "readonly_fields": readonly_fields}


def _collect_serializer_readonly_relaxed(
    file_item: dict[str, Any],
    enabled: set[str],
) -> tuple[list[dict[str, Any]], list[dict[str, str]], dict[str, Any]]:
    if SERIALIZER_READONLY_RELAXED_ID not in enabled:
        return [], [], {}
    path = _path(file_item)
    if _is_test_file(file_item, path):
        return [], [], {"examined": 0, "gaps": []}
    findings: list[dict[str, Any]] = []
    gaps: list[dict[str, str]] = []
    examined = 0

    base_classes = {
        str(node.get("qualified_name") or node.get("name") or ""): node
        for node in _nodes(file_item, side="base", kind="class")
    }
    head_classes = {
        str(node.get("qualified_name") or node.get("name") or ""): node
        for node in _nodes(file_item, side="head", kind="class")
    }
    base_fields = {
        str(node.get("qualified_name") or ""): node
        for node in _nodes(file_item, side="base", kind="field")
    }
    head_fields = {
        str(node.get("qualified_name") or ""): node
        for node in _nodes(file_item, side="head", kind="field")
    }

    # 1. Explicit serializer field: read_only=True -> False or omitted
    for qname, head_node in head_fields.items():
        if not _changed(head_node):
            continue
        if "." not in qname:
            continue
        details = head_node.get("details") if isinstance(head_node.get("details"), dict) else {}
        if details.get("meta_option"):
            continue
        base_node = base_fields.get(qname)
        if base_node is None:
            continue
        owner = qname.rsplit(".", 1)[0]
        head_klass = head_classes.get(owner)
        if head_klass is None or owner not in base_classes:
            continue
        status = classify_class_framework_bases(head_klass, NATIVE_SERIALIZER_BASES)
        node_id = str(head_node.get("node_id") or "")
        if status["status"] == "framework":
            gaps.append({"path": path, "node_id": node_id, "reason": _REASON_FRAMEWORK})
            continue
        if status["status"] != "applicable":
            continue

        base_ro = _field_read_only_state(
            str(base_node.get("source_segment") or ""),
            truncated=bool(base_node.get("source_segment_truncated")),
        )
        head_ro = _field_read_only_state(
            str(head_node.get("source_segment") or ""),
            truncated=bool(head_node.get("source_segment_truncated")),
        )
        if base_ro["status"] == "unsupported" or head_ro["status"] == "unsupported":
            gaps.append({"path": path, "node_id": node_id, "reason": _REASON_DETAILS})
            continue
        if base_ro["status"] != "ready" or head_ro["status"] != "ready":
            continue
        examined += 1
        if base_ro["read_only"] is True and head_ro["read_only"] is False:
            findings.append(_finding(
                SERIALIZER_READONLY_RELAXED_ID,
                f"序列化器 {owner} 字段 {head_node.get('name')} 撤销了 read_only=True 保护，客户端可能直接写入该字段。",
                _base_evidence(
                    path,
                    head_node,
                    impact_type="external_impact",
                    class_name=owner,
                    field_name=head_node.get("name"),
                    relaxation_surface="field_kwarg",
                ),
                "external_impact",
            ))

    # 2. Meta.read_only_fields & Meta.extra_kwargs
    for meta_owner, head_meta in head_classes.items():
        if not meta_owner.endswith(".Meta"):
            continue
        if meta_owner not in base_classes:
            continue
        parent = meta_owner.rsplit(".", 1)[0]
        parent_head = head_classes.get(parent)
        if parent_head is None or parent not in base_classes:
            continue
        status = classify_class_framework_bases(parent_head, NATIVE_SERIALIZER_BASES)
        if status["status"] == "framework":
            if _changed(head_meta) or _changed(parent_head):
                gaps.append({"path": path, "node_id": str(head_meta.get("node_id") or ""), "reason": _REASON_FRAMEWORK})
            continue
        if status["status"] != "applicable":
            continue

        # 2a. Meta.read_only_fields
        ro_key = f"{meta_owner}.read_only_fields"
        base_ro_node = base_fields.get(ro_key)
        head_ro_node = head_fields.get(ro_key)
        if base_ro_node is not None and (
            _changed(base_ro_node) or (head_ro_node is not None and _changed(head_ro_node))
        ):
            probe = head_ro_node or base_ro_node
            node_id = str(probe.get("node_id") or "")
            base_det = base_ro_node.get("details") if isinstance(base_ro_node.get("details"), dict) else {}
            head_det = (head_ro_node or {}).get("details") if isinstance((head_ro_node or {}).get("details"), dict) else {}
            if (
                bool(base_ro_node.get("source_segment_truncated"))
                or bool(head_ro_node and head_ro_node.get("source_segment_truncated"))
                or base_det.get("meta_list_readable") is False
                or (head_ro_node is not None and head_det.get("meta_list_readable") is False)
            ):
                gaps.append({"path": path, "node_id": node_id, "reason": _REASON_DETAILS})
            elif base_det.get("meta_list_kind") == "all":
                examined += 1
                if head_ro_node is None or head_det.get("meta_list_kind") != "all":
                    findings.append(_finding(
                        SERIALIZER_READONLY_RELAXED_ID,
                        f"序列化器 {parent} 的 Meta.read_only_fields 从 '__all__' 放宽，原有字段可能变为可写。",
                        _base_evidence(
                            path,
                            probe,
                            impact_type="external_impact",
                            class_name=parent,
                            field_name="__all__",
                            relaxation_surface="meta_read_only_fields",
                        ),
                        "external_impact",
                    ))
            else:
                base_members = set(base_det.get("meta_list_members") or [])
                head_members = (
                    set(head_det.get("meta_list_members") or [])
                    if head_ro_node is not None and head_det.get("meta_list_kind") != "all"
                    else (base_members if head_det.get("meta_list_kind") == "all" else set())
                )
                removed = sorted(base_members - head_members)
                if not removed:
                    examined += 1
                else:
                    for field_name in removed:
                        examined += 1
                        findings.append(_finding(
                            SERIALIZER_READONLY_RELAXED_ID,
                            f"序列化器 {parent} 的 Meta.read_only_fields 移除字段 {field_name}，该字段可能变为可写。",
                            _base_evidence(
                                path,
                                probe,
                                impact_type="external_impact",
                                class_name=parent,
                                field_name=field_name,
                                relaxation_surface="meta_read_only_fields",
                            ),
                            "external_impact",
                        ))

        # 2b. Meta.extra_kwargs
        ek_key = f"{meta_owner}.extra_kwargs"
        base_ek_node = base_fields.get(ek_key)
        head_ek_node = head_fields.get(ek_key)
        if base_ek_node is not None and (
            _changed(base_ek_node) or (head_ek_node is not None and _changed(head_ek_node))
        ):
            probe = head_ek_node or base_ek_node
            node_id = str(probe.get("node_id") or "")
            base_ek = _parse_extra_kwargs_readonly(
                str(base_ek_node.get("source_segment") or ""),
                truncated=bool(base_ek_node.get("source_segment_truncated")),
            )
            head_ek = (
                _parse_extra_kwargs_readonly(
                    str(head_ek_node.get("source_segment") or ""),
                    truncated=bool(head_ek_node.get("source_segment_truncated")),
                )
                if head_ek_node is not None
                else {"status": "ready", "readonly_fields": set()}
            )
            if base_ek["status"] != "ready" or head_ek["status"] != "ready":
                gaps.append({"path": path, "node_id": node_id, "reason": _REASON_DETAILS})
            else:
                removed_ek = sorted(base_ek["readonly_fields"] - head_ek["readonly_fields"])
                if not removed_ek:
                    examined += 1
                else:
                    for field_name in removed_ek:
                        examined += 1
                        findings.append(_finding(
                            SERIALIZER_READONLY_RELAXED_ID,
                            f"序列化器 {parent} 的 Meta.extra_kwargs 撤销字段 {field_name} 的 read_only=True 保护。",
                            _base_evidence(
                                path,
                                probe,
                                impact_type="external_impact",
                                class_name=parent,
                                field_name=field_name,
                                relaxation_surface="meta_extra_kwargs",
                            ),
                            "external_impact",
                        ))

    return findings, gaps, {"examined": examined, "gaps": gaps}

DRF_SERIALIZER_COLLECTORS = {
    SERIALIZER_FIELDS_ALL_ID: _collect_serializer_fields_all,
    SERIALIZER_READONLY_RELAXED_ID: _collect_serializer_readonly_relaxed,
}
