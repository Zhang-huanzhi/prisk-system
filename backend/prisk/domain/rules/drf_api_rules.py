"""DRF API expansion rules: Serializer fields="__all__" exposure and list view pagination disablement."""

from __future__ import annotations

import ast
from typing import Any

from ..ast.framework_bases import (
    NATIVE_LIST_VIEW_BASES,
    NATIVE_MODEL_SERIALIZER_BASES,
    classify_class_framework_bases,
)
from .base import (
    REASON_DETAILS as _REASON_DETAILS,
    REASON_FRAMEWORK as _REASON_FRAMEWORK,
    base_evidence as _base_evidence,
    has_changed_lines as _changed,
    is_test_file as _is_test_file,
    make_finding as _finding,
    nodes_by_side as _nodes,
    parse_statement as _parse_statement,
    record_path as _path,
)


SERIALIZER_FIELDS_ALL_ID = "api.drf_serializer_fields_all_exposed"
PAGINATION_DISABLED_ID = "api.drf_pagination_disabled"

DRF_API_EXTRA_RULE_IDS: frozenset[str] = frozenset({
    SERIALIZER_FIELDS_ALL_ID,
    PAGINATION_DISABLED_ID,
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


def _classify_pagination_value(value: ast.AST) -> str:
    if isinstance(value, ast.Constant) and value.value is None:
        return "none"
    if isinstance(value, (ast.Name, ast.Attribute)):
        return "configured"
    return "unsupported"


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


def _collect_pagination_disabled(
    file_item: dict[str, Any],
    enabled: set[str],
) -> tuple[list[dict[str, Any]], list[dict[str, str]], dict[str, Any]]:
    if PAGINATION_DISABLED_ID not in enabled:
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
        if str(node.get("name") or "") != "pagination_class":
            continue
        qname = str(node.get("qualified_name") or "")
        if "." not in qname:
            continue
        owner = qname.rsplit(".", 1)[0]
        klass = head_classes.get(owner)
        if klass is None:
            continue
        status = classify_class_framework_bases(klass, NATIVE_LIST_VIEW_BASES)
        node_id = str(node.get("node_id") or "")
        if status["status"] == "framework":
            gaps.append({"path": path, "node_id": node_id, "reason": _REASON_FRAMEWORK})
            continue
        if status["status"] != "applicable":
            continue

        parsed = _extract_assign_value(
            str(node.get("source_segment") or ""),
            "pagination_class",
            truncated=bool(node.get("source_segment_truncated")),
        )
        if parsed["status"] != "ready":
            gaps.append({"path": path, "node_id": node_id, "reason": _REASON_DETAILS})
            continue
        head_kind = _classify_pagination_value(parsed["value"])
        if head_kind == "unsupported":
            gaps.append({"path": path, "node_id": node_id, "reason": _REASON_DETAILS})
            continue

        base_node = base_fields.get(qname)
        base_kind = "absent"
        if base_node is not None:
            base_parsed = _extract_assign_value(
                str(base_node.get("source_segment") or ""),
                "pagination_class",
                truncated=bool(base_node.get("source_segment_truncated")),
            )
            if base_parsed["status"] != "ready":
                gaps.append({"path": path, "node_id": node_id, "reason": _REASON_DETAILS})
                continue
            base_kind = _classify_pagination_value(base_parsed["value"])
            if base_kind == "unsupported":
                gaps.append({"path": path, "node_id": node_id, "reason": _REASON_DETAILS})
                continue

        examined += 1
        if head_kind != "none" or base_kind == "none":
            continue
        findings.append(_finding(
            PAGINATION_DISABLED_ID,
            f"DRF 列表视图 {owner} 显式设置 pagination_class = None，全量返回存在资源耗尽与 OOM 风险。此线索不表示线上数据量已超限。",
            _base_evidence(
                path,
                node,
                impact_type="pr_intrinsic_risk",
                class_name=owner,
                base_pagination=base_kind,
                head_pagination="none",
            ),
            "pr_intrinsic_risk",
        ))
    return findings, gaps, {"examined": examined, "gaps": gaps}


DRF_API_EXTRA_COLLECTORS = {
    SERIALIZER_FIELDS_ALL_ID: _collect_serializer_fields_all,
    PAGINATION_DISABLED_ID: _collect_pagination_disabled,
}
