"""DRF pack API rules: ViewSet actions, public parameters, and pagination disablement."""

from __future__ import annotations

import ast
import re
from typing import Any

from ....ast.framework_bases import (
    NATIVE_LIST_VIEW_BASES,
    NATIVE_SERIALIZER_BASES,
    NATIVE_VIEWSET_BASES,
    classify_class_framework_bases,
)
from ...core.base import (
    REASON_DETAILS as _REASON_DETAILS,
    REASON_FRAMEWORK as _REASON_FRAMEWORK,
    base_evidence as _base_evidence,
    decorator_name as _decorator_name,
    expr_last_segment as _expr_last_segment,
    has_changed_lines as _changed,
    is_test_file as _is_test_file,
    make_finding as _finding,
    nodes_by_side as _nodes,
    parse_expr as _parse_expr,
    record_path as _path,
)
from .serializers import _extract_assign_value


VIEWSET_RULE_ID = "api.drf_viewset_action_changed"
PARAM_ADDED_ID = "api.drf_public_parameter_added"
PARAM_REMOVED_ID = "api.drf_public_parameter_removed"
PAGINATION_DISABLED_ID = "api.drf_pagination_disabled"

_STANDARD_ACTIONS = frozenset({"list", "create", "retrieve", "update", "partial_update", "destroy"})


def _class_header_untouched(klass: dict[str, Any]) -> bool:
    """True when the class statement line itself is outside changed_lines."""
    start = klass.get("start_line")
    if not isinstance(start, int):
        return False
    return start not in set(klass.get("changed_lines") or [])


def _action_decorator_parts(expression: str, *, truncated: bool) -> dict[str, Any]:
    if truncated:
        return {"status": "unsupported"}
    tree = _parse_expr(expression)
    if tree is None:
        return {"status": "unsupported"}
    if not isinstance(tree, ast.Call) or _expr_last_segment(tree.func) != "action":
        return {"status": "examined"}
    detail = None
    methods = None
    for kw in tree.keywords:
        if kw.arg == "detail":
            try:
                detail = ast.unparse(kw.value)
            except Exception:
                return {"status": "unsupported"}
        if kw.arg == "methods":
            try:
                methods = ast.unparse(kw.value)
            except Exception:
                return {"status": "unsupported"}
    return {"status": "action", "detail": detail, "methods": methods}


def _class_viewset_status(klass: dict[str, Any]) -> dict[str, Any]:
    return classify_class_framework_bases(klass, NATIVE_VIEWSET_BASES)


def _collect_viewset(file_item: dict[str, Any], enabled: set[str]) -> tuple[list, list, dict]:
    if VIEWSET_RULE_ID not in enabled:
        return [], [], {}
    path = _path(file_item)
    if _is_test_file(file_item, path):
        return [], [], {"examined": 0, "gaps": []}
    findings: list[dict[str, Any]] = []
    gaps: list[dict[str, str]] = []
    examined = 0

    def inventory(side: str) -> dict[str, dict[str, Any]]:
        classes: dict[str, dict[str, Any]] = {}
        for klass in _nodes(file_item, side=side, kind="class"):
            name = str(klass.get("qualified_name") or klass.get("name") or "")
            status = _class_viewset_status(klass)
            classes[name] = {
                "node": klass,
                "status": status,
                "actions": {},
                "extras": {},
            }
        for func in _nodes(file_item, side=side, kind="function"):
            qname = str(func.get("qualified_name") or "")
            if "." not in qname:
                continue
            owner, _, method = qname.rpartition(".")
            if owner not in classes:
                continue
            decorators = (func.get("details") or {}).get("decorators") or []
            action_expr = None
            for item in decorators:
                text = str(item)
                if "action" in text:
                    action_expr = text
                    break
            if method in _STANDARD_ACTIONS:
                classes[owner]["actions"][method] = func
            if action_expr is not None:
                classes[owner]["extras"][method] = {"node": func, "expression": action_expr}
        return classes

    base_classes = inventory("base")
    head_classes = inventory("head")
    names = sorted(set(base_classes) | set(head_classes))
    for name in names:
        head = head_classes.get(name)
        base = base_classes.get(name)
        probe = head or base
        if probe is None:
            continue
        status = probe["status"]["status"]
        node = probe["node"]
        node_id = str(node.get("node_id") or "")
        if status == "framework":
            if _changed(node) or any(_changed(f) for f in (probe["actions"].values())):
                gaps.append({"path": path, "node_id": node_id, "reason": _REASON_FRAMEWORK})
            continue
        if status != "applicable":
            continue
        head_actions = (head or {}).get("actions") or {}
        base_actions = (base or {}).get("actions") or {}
        head_extras = (head or {}).get("extras") or {}
        base_extras = (base or {}).get("extras") or {}
        # standard action presence
        for action_name in sorted(set(head_actions) | set(base_actions)):
            in_head = action_name in head_actions
            in_base = action_name in base_actions
            if in_head == in_base:
                if in_head and _changed(head_actions[action_name]):
                    examined += 1
                continue
            evidence_node = head_actions.get(action_name) or base_actions.get(action_name)
            if evidence_node is None or not _changed(evidence_node):
                # still count presence delta when class body changed
                if not (_changed(node) or (evidence_node and _changed(evidence_node))):
                    continue
            examined += 1
            delta = "added" if in_head and not in_base else "removed"
            findings.append(_finding(
                VIEWSET_RULE_ID,
                f"ViewSet {name} 标准动作 {action_name} {delta}。此线索只表示本文件动作集合变化，不表示 URL 已变。",
                _base_evidence(
                    path, evidence_node or node,
                    impact_type="pr_intrinsic_risk",
                    class_name=name,
                    action_name=action_name,
                    action_delta=delta,
                ),
                "pr_intrinsic_risk",
            ))
        for method in sorted(set(head_extras) | set(base_extras)):
            head_extra = head_extras.get(method)
            base_extra = base_extras.get(method)
            if head_extra and not base_extra:
                evidence_node = head_extra["node"]
                if not _changed(evidence_node):
                    continue
                examined += 1
                findings.append(_finding(
                    VIEWSET_RULE_ID,
                    f"ViewSet {name} 新增 @action 方法 {method}。此线索只表示本文件动作集合变化，不表示 URL 已变。",
                    _base_evidence(
                        path, evidence_node,
                        impact_type="pr_intrinsic_risk",
                        class_name=name,
                        action_name=method,
                        action_delta="added",
                        decorator_expression=head_extra["expression"],
                    ),
                    "pr_intrinsic_risk",
                ))
                continue
            if base_extra and not head_extra:
                evidence_node = base_extra["node"]
                if not _changed(evidence_node) and not _changed(node):
                    continue
                examined += 1
                findings.append(_finding(
                    VIEWSET_RULE_ID,
                    f"ViewSet {name} 删除 @action 方法 {method}。此线索只表示本文件动作集合变化，不表示 URL 已变。",
                    _base_evidence(
                        path, evidence_node or node,
                        impact_type="pr_intrinsic_risk",
                        class_name=name,
                        action_name=method,
                        action_delta="removed",
                    ),
                    "pr_intrinsic_risk",
                ))
                continue
            if head_extra and base_extra:
                head_parts = _action_decorator_parts(
                    head_extra["expression"],
                    truncated=bool(head_extra["node"].get("source_segment_truncated")),
                )
                base_parts = _action_decorator_parts(
                    base_extra["expression"],
                    truncated=bool(base_extra["node"].get("source_segment_truncated")),
                )
                if head_parts["status"] == "unsupported" or base_parts["status"] == "unsupported":
                    gaps.append({"path": path, "node_id": str(head_extra["node"].get("node_id") or ""), "reason": _REASON_DETAILS})
                    continue
                if head_parts.get("detail") != base_parts.get("detail") or head_parts.get("methods") != base_parts.get("methods"):
                    evidence_node = head_extra["node"]
                    if not _changed(evidence_node):
                        continue
                    examined += 1
                    findings.append(_finding(
                        VIEWSET_RULE_ID,
                        f"ViewSet {name} 的 @action {method} 的 detail/methods 文本变化。此线索只表示本文件动作声明变化。",
                        _base_evidence(
                            path, evidence_node,
                            impact_type="pr_intrinsic_risk",
                            class_name=name,
                            action_name=method,
                            action_delta="methods_or_detail_changed",
                            decorator_expression=head_extra["expression"],
                        ),
                        "pr_intrinsic_risk",
                    ))
                elif _changed(head_extra["node"]):
                    examined += 1
    return findings, gaps, {"examined": examined, "gaps": gaps}


def _serializer_status(klass: dict[str, Any]) -> dict[str, Any]:
    return classify_class_framework_bases(klass, NATIVE_SERIALIZER_BASES)


def _required_true_no_default(segment: str, *, truncated: bool, keyword_names: list[Any] | None) -> dict[str, Any]:
    if truncated:
        return {"status": "unsupported"}
    if keyword_names is not None and any(item is None for item in keyword_names):
        return {"status": "unsupported"}
    kw = {str(item) for item in (keyword_names or []) if isinstance(item, str)}
    if "default" in kw or re.search(r"\bdefault\s*=", segment):
        return {"status": "optional"}
    if "required" not in kw and not re.search(r"\brequired\s*=", segment):
        return {"status": "omitted"}
    if re.search(r"required\s*=\s*True\b", segment):
        return {"status": "required"}
    if re.search(r"required\s*=\s*False\b", segment):
        return {"status": "optional"}
    return {"status": "unsupported"}


def _has_public_view_decorator(decorators: list[Any]) -> bool:
    for item in decorators or []:
        name = _decorator_name(str(item))
        if name in {"api_view", "action"}:
            return True
    return False


def _collect_param_added(file_item: dict[str, Any], enabled: set[str]) -> tuple[list, list, dict]:
    if PARAM_ADDED_ID not in enabled:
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
    for node in _nodes(file_item, side="head", kind="field"):
        if not _changed(node):
            continue
        qname = str(node.get("qualified_name") or "")
        if "." not in qname:
            continue
        details = node.get("details") if isinstance(node.get("details"), dict) else {}
        if details.get("meta_option"):
            continue
        owner = qname.rsplit(".", 1)[0]
        head_klass = head_classes.get(owner)
        if head_klass is None:
            continue
        base_klass = base_classes.get(owner)
        if base_klass is None and not _class_header_untouched(head_klass):
            # Brand-new class (class header itself is on added lines).
            examined += 1
            continue
        status = _serializer_status(head_klass)
        node_id = str(node.get("node_id") or "")
        if status["status"] == "framework":
            gaps.append({"path": path, "node_id": node_id, "reason": _REASON_FRAMEWORK})
            continue
        if status["status"] != "applicable":
            continue
        if qname in base_fields:
            examined += 1
            continue
        segment = str(node.get("source_segment") or "")
        classified = _required_true_no_default(
            segment,
            truncated=bool(node.get("source_segment_truncated")),
            keyword_names=details.get("value_keyword_names") if isinstance(details.get("value_keyword_names"), list) else None,
        )
        if classified["status"] == "unsupported":
            gaps.append({"path": path, "node_id": node_id, "reason": _REASON_DETAILS})
            continue
        if classified["status"] == "omitted":
            gaps.append({"path": path, "node_id": node_id, "reason": _REASON_FRAMEWORK})
            continue
        examined += 1
        if classified["status"] != "required":
            continue
        findings.append(_finding(
            PARAM_ADDED_ID,
            f"序列化器 {owner} 新增必填字段 {node.get('name')}。此线索不表示客户端已失败。",
            _base_evidence(
                path, node,
                impact_type="pr_intrinsic_risk",
                class_name=owner,
                parameter_name=node.get("name"),
            ),
            "pr_intrinsic_risk",
        ))

    base_funcs = {
        str(node.get("qualified_name") or node.get("name") or ""): node
        for node in _nodes(file_item, side="base", kind="function")
    }
    for node in _nodes(file_item, side="head", kind="function"):
        if not _changed(node):
            continue
        qname = str(node.get("qualified_name") or node.get("name") or "")
        if qname not in base_funcs:
            continue
        details = node.get("details") if isinstance(node.get("details"), dict) else {}
        decorators = details.get("decorators") or []
        if not _has_public_view_decorator(decorators):
            continue
        base_details = base_funcs[qname].get("details") if isinstance(base_funcs[qname].get("details"), dict) else {}
        base_params = {
            str(item.get("name")): item
            for item in (base_details.get("signature") or {}).get("parameters") or []
            if isinstance(item, dict)
        }
        head_params = {
            str(item.get("name")): item
            for item in (details.get("signature") or {}).get("parameters") or []
            if isinstance(item, dict)
        }
        for name, item in head_params.items():
            if name in base_params or name in {"self", "cls"}:
                continue
            examined += 1
            if item.get("has_default"):
                continue
            findings.append(_finding(
                PARAM_ADDED_ID,
                f"公有视图 {qname} 新增无默认参数 {name}。此线索不表示客户端已失败。",
                _base_evidence(
                    path, node,
                    impact_type="pr_intrinsic_risk",
                    function_name=qname,
                    parameter_name=name,
                ),
                "pr_intrinsic_risk",
            ))
    return findings, gaps, {"examined": examined, "gaps": gaps}


def _collect_param_removed(file_item: dict[str, Any], enabled: set[str]) -> tuple[list, list, dict]:
    if PARAM_REMOVED_ID not in enabled:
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
    head_fields = {
        str(node.get("qualified_name") or ""): node
        for node in _nodes(file_item, side="head", kind="field")
    }

    for node in _nodes(file_item, side="base", kind="field"):
        if not _changed(node):
            continue
        details = node.get("details") if isinstance(node.get("details"), dict) else {}
        qname = str(node.get("qualified_name") or "")
        node_id = str(node.get("node_id") or "")
        if details.get("meta_option") in {"fields", "exclude"}:
            continue
        if "." not in qname:
            continue
        owner = qname.rsplit(".", 1)[0]
        base_klass = base_classes.get(owner)
        head_klass = head_classes.get(owner)
        if base_klass is None:
            continue
        status = _serializer_status(base_klass)
        if status["status"] == "framework":
            gaps.append({"path": path, "node_id": node_id, "reason": _REASON_FRAMEWORK})
            continue
        if status["status"] != "applicable":
            continue
        if head_klass is None:
            if not _class_header_untouched(base_klass):
                # Class header deleted with the field — not a same-surface removal.
                examined += 1
                continue
        else:
            base_bases = (base_klass.get("details") or {}).get("base_expressions") or (base_klass.get("details") or {}).get("bases")
            head_bases = (head_klass.get("details") or {}).get("base_expressions") or (head_klass.get("details") or {}).get("bases")
            if list(base_bases or []) != list(head_bases or []):
                gaps.append({"path": path, "node_id": node_id, "reason": _REASON_FRAMEWORK})
                continue
        if qname in head_fields:
            examined += 1
            continue
        if bool(node.get("source_segment_truncated")):
            gaps.append({"path": path, "node_id": node_id, "reason": _REASON_DETAILS})
            continue
        examined += 1
        findings.append(_finding(
            PARAM_REMOVED_ID,
            f"序列化器 {owner} 删除字段 {node.get('name')}。此线索不表示客户端已失败。",
            _base_evidence(
                path, node,
                impact_type="pr_intrinsic_risk",
                class_name=owner,
                parameter_name=node.get("name"),
            ),
            "pr_intrinsic_risk",
        ))

    for owner, head_klass in head_classes.items():
        if not str(owner).endswith(".Meta"):
            continue
        base_klass = base_classes.get(owner)
        if base_klass is None:
            continue
        parent = owner.rsplit(".", 1)[0]
        parent_base = base_classes.get(parent)
        parent_head = head_classes.get(parent)
        if parent_base is None or parent_head is None:
            continue
        status = _serializer_status(parent_head)
        if status["status"] == "framework":
            if _changed(head_klass) or _changed(parent_head):
                gaps.append({"path": path, "node_id": str(head_klass.get("node_id") or ""), "reason": _REASON_FRAMEWORK})
            continue
        if status["status"] != "applicable":
            continue
        base_meta_fields = {
            str(node.get("name") or ""): node
            for node in _nodes(file_item, side="base", kind="field")
            if str(node.get("qualified_name") or "").startswith(owner + ".")
        }
        head_meta_fields = {
            str(node.get("name") or ""): node
            for node in _nodes(file_item, side="head", kind="field")
            if str(node.get("qualified_name") or "").startswith(owner + ".")
        }
        for option in ("fields", "exclude"):
            base_node = base_meta_fields.get(option)
            head_node = head_meta_fields.get(option)
            if base_node is None and head_node is None:
                continue
            probe = head_node or base_node
            if probe is None or not (_changed(probe) or (base_node and _changed(base_node))):
                continue
            base_details = (base_node or {}).get("details") if isinstance((base_node or {}).get("details"), dict) else {}
            head_details = (head_node or {}).get("details") if isinstance((head_node or {}).get("details"), dict) else {}
            if base_node and base_details.get("meta_list_kind") == "all" and head_node and head_details.get("meta_list_kind") == "list":
                gaps.append({"path": path, "node_id": str(probe.get("node_id") or ""), "reason": _REASON_FRAMEWORK})
                continue
            if head_node and head_details.get("meta_list_kind") == "all" and base_node and base_details.get("meta_list_kind") == "list":
                gaps.append({"path": path, "node_id": str(probe.get("node_id") or ""), "reason": _REASON_FRAMEWORK})
                continue
            if (base_node and base_details.get("meta_list_readable") is False) or (
                head_node and head_details.get("meta_list_readable") is False
            ):
                gaps.append({"path": path, "node_id": str(probe.get("node_id") or ""), "reason": _REASON_DETAILS})
                continue
            base_members = set(base_details.get("meta_list_members") or []) if base_node else set()
            head_members = set(head_details.get("meta_list_members") or []) if head_node else set()
            if option == "fields":
                removed_names = sorted(base_members - head_members)
            else:
                removed_names = sorted(head_members - base_members)
            if not removed_names:
                examined += 1
                continue
            for name in removed_names:
                examined += 1
                findings.append(_finding(
                    PARAM_REMOVED_ID,
                    f"序列化器 {parent} 的 Meta.{option} 去掉 {name}。此线索不表示客户端已失败。",
                    _base_evidence(
                        path, probe,
                        impact_type="pr_intrinsic_risk",
                        class_name=parent,
                        parameter_name=name,
                        meta_option=option,
                    ),
                    "pr_intrinsic_risk",
                ))

    head_funcs = {
        str(node.get("qualified_name") or node.get("name") or ""): node
        for node in _nodes(file_item, side="head", kind="function")
    }
    for node in _nodes(file_item, side="base", kind="function"):
        qname = str(node.get("qualified_name") or node.get("name") or "")
        details = node.get("details") if isinstance(node.get("details"), dict) else {}
        if not _has_public_view_decorator(details.get("decorators") or []):
            continue
        head = head_funcs.get(qname)
        if head is None:
            continue
        if not (_changed(node) or _changed(head)):
            continue
        head_details = head.get("details") if isinstance(head.get("details"), dict) else {}
        base_params = {
            str(item.get("name"))
            for item in (details.get("signature") or {}).get("parameters") or []
            if isinstance(item, dict)
        }
        head_params = {
            str(item.get("name"))
            for item in (head_details.get("signature") or {}).get("parameters") or []
            if isinstance(item, dict)
        }
        for name in sorted(base_params - head_params):
            if name in {"self", "cls"}:
                continue
            examined += 1
            findings.append(_finding(
                PARAM_REMOVED_ID,
                f"公有视图 {qname} 删除参数 {name}。此线索不表示客户端已失败。",
                _base_evidence(
                    path, node,
                    impact_type="pr_intrinsic_risk",
                    function_name=qname,
                    parameter_name=name,
                ),
                "pr_intrinsic_risk",
            ))
    return findings, gaps, {"examined": examined, "gaps": gaps}


def _classify_pagination_value(value: ast.AST) -> str:
    if isinstance(value, ast.Constant) and value.value is None:
        return "none"
    if isinstance(value, (ast.Name, ast.Attribute)):
        return "configured"
    return "unsupported"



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

DRF_API_COLLECTORS = {
    VIEWSET_RULE_ID: _collect_viewset,
    PARAM_ADDED_ID: _collect_param_added,
    PARAM_REMOVED_ID: _collect_param_removed,
    PAGINATION_DISABLED_ID: _collect_pagination_disabled,
}
