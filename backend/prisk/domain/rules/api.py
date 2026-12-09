"""API domain rules: DRF ViewSet actions, DRF public parameters, and Django URL patterns."""

from __future__ import annotations

import ast
import re
from typing import Any

from ..ast.framework_bases import resolve_class_bases
from .base import (
    REASON_DETAILS as _REASON_DETAILS,
    REASON_FRAMEWORK as _REASON_FRAMEWORK,
    base_evidence as _base_evidence,
    decorator_name as _decorator_name,
    expr_last_segment as _expr_last_segment,
    has_changed_lines as _changed,
    last_segment as _last_segment,
    make_finding as _finding,
    nodes_by_side as _nodes,
    parse_expr as _parse_expr,
    parse_module as _parse_module,
    record_path as _path,
    run_file_collectors,
)
from .catalog import RULES_BY_ID as _RULES_BY_ID


VIEWSET_RULE_ID = "api.drf_viewset_action_changed"
PARAM_ADDED_ID = "api.drf_public_parameter_added"
PARAM_REMOVED_ID = "api.drf_public_parameter_removed"
URL_PATTERN_ID = "api.django_url_pattern_changed"

API_RULE_IDS: frozenset[str] = frozenset({
    VIEWSET_RULE_ID,
    PARAM_ADDED_ID,
    PARAM_REMOVED_ID,
    URL_PATTERN_ID,
})

_VIEWSET_NATIVE = frozenset({"ViewSet", "GenericViewSet", "ModelViewSet", "ReadOnlyModelViewSet"})
_STANDARD_ACTIONS = frozenset({"list", "create", "retrieve", "update", "partial_update", "destroy"})
_SERIALIZER_NATIVE = frozenset({"Serializer", "ModelSerializer"})
_SUPPORTED_ROUTING_CALLEES = frozenset({"path", "re_path", "register"})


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
    details = klass.get("details") if isinstance(klass.get("details"), dict) else {}
    bases = details.get("base_expressions") or details.get("bases") or []
    resolved = resolve_class_bases(list(bases) if isinstance(bases, list) else [])
    natives = set(resolved.get("native_or_mapped_bases") or [])
    if natives & _VIEWSET_NATIVE:
        return {"status": "applicable", "bases": natives}
    if resolved.get("unlisted_last_segments") or resolved.get("has_unreadable_base"):
        return {"status": "framework", "bases": natives}
    return {"status": "out"}


def _collect_viewset(file_item: dict[str, Any], enabled: set[str]) -> tuple[list, list, dict]:
    if VIEWSET_RULE_ID not in enabled:
        return [], [], {}
    path = _path(file_item)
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
    details = klass.get("details") if isinstance(klass.get("details"), dict) else {}
    bases = details.get("base_expressions") or details.get("bases") or []
    resolved = resolve_class_bases(list(bases) if isinstance(bases, list) else [])
    natives = set(resolved.get("native_or_mapped_bases") or [])
    if natives & _SERIALIZER_NATIVE:
        return {"status": "applicable", "bases": natives}
    if resolved.get("unlisted_last_segments") or resolved.get("has_unreadable_base"):
        return {"status": "framework"}
    return {"status": "out"}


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


def _collect_url_pattern(
    file_item: dict[str, Any],
    enabled: set[str],
) -> tuple[list[dict[str, Any]], list[dict[str, str]], dict[str, Any]]:
    if URL_PATTERN_ID not in enabled:
        return [], [], {"examined": 0, "gaps": []}

    path = _path(file_item)
    findings: list[dict[str, Any]] = []
    gaps: list[dict[str, str]] = []
    examined = 0

    base_call_nodes = [
        node for node in _nodes(file_item, side="base", kind="call")
        if (node.get("details") or {}).get("routing_call") is not None
    ]
    head_call_nodes = [
        node for node in _nodes(file_item, side="head", kind="call")
        if (node.get("details") or {}).get("routing_call") is not None
    ]

    all_routing_nodes = base_call_nodes + head_call_nodes
    if not all_routing_nodes:
        return [], [], {"examined": 0, "gaps": []}

    # Inspect all changed calls for unsupported callees (url, include) or unreadable expressions
    for node in all_routing_nodes:
        if not _changed(node):
            continue
        r_info = (node.get("details") or {}).get("routing_call") or {}
        callee = r_info.get("callee_name")
        node_id = str(node.get("node_id") or "")
        if callee in {"url", "include"}:
            gaps.append({"path": path, "node_id": node_id, "reason": _REASON_FRAMEWORK})
            continue
        if r_info.get("has_unpacking") or r_info.get("route_status") == "unreadable" or r_info.get("view_status") == "unreadable" or r_info.get("name_status") == "unreadable":
            gaps.append({"path": path, "node_id": node_id, "reason": _REASON_DETAILS})
            continue

    if gaps:
        return [], gaps, {"examined": examined, "gaps": gaps}

    # Filter to supported routing calls: path, re_path, register
    base_supported = [
        n for n in base_call_nodes
        if ((n.get("details") or {}).get("routing_call") or {}).get("callee_name") in _SUPPORTED_ROUTING_CALLEES
    ]
    head_supported = [
        n for n in head_call_nodes
        if ((n.get("details") or {}).get("routing_call") or {}).get("callee_name") in _SUPPORTED_ROUTING_CALLEES
    ]

    if not base_supported and not head_supported:
        return [], [], {"examined": 0, "gaps": []}

    # Check for unchanged include() views: if view is include_call and unchanged, that's fine;
    # but if an include() call view is changed without route text change, we cannot inspect target cross-file.
    for n in head_supported:
        if not _changed(n):
            continue
        r_info = (n.get("details") or {}).get("routing_call") or {}
        if r_info.get("view_status") == "include_call":
            # If the route text itself didn't change relative to a paired base node, we report missing_framework_context
            matched_base = None
            for b in base_supported:
                b_info = (b.get("details") or {}).get("routing_call") or {}
                if b_info.get("route_text") == r_info.get("route_text"):
                    matched_base = b
                    break
            if matched_base is not None:
                # route didn't change, but view is include() target
                gaps.append({"path": path, "node_id": str(n.get("node_id") or ""), "reason": _REASON_FRAMEWORK})

    if gaps:
        return [], gaps, {"examined": examined, "gaps": gaps}

    # Match base and head routing calls:
    # 1. Match by (name_text) if name_text is present on both
    # 2. Match by (route_text) if route_text is present on both
    # 3. Match by (view_text) if view_text is present on both
    # 4. If lengths match, match by index
    matched_pairs: list[tuple[dict[str, Any] | None, dict[str, Any] | None]] = []
    unmatched_base = list(base_supported)
    unmatched_head = list(head_supported)

    def extract_routing(n: dict[str, Any] | None) -> dict[str, Any]:
        if n is None:
            return {}
        return (n.get("details") or {}).get("routing_call") or {}

    # Pass 1: match by non-empty name_text
    b_idx = 0
    while b_idx < len(unmatched_base):
        b = unmatched_base[b_idx]
        b_name = extract_routing(b).get("name_text")
        if b_name:
            h_match = next((h for h in unmatched_head if extract_routing(h).get("name_text") == b_name), None)
            if h_match is not None:
                matched_pairs.append((b, h_match))
                unmatched_base.pop(b_idx)
                unmatched_head.remove(h_match)
                continue
        b_idx += 1

    # Pass 2: match by non-empty route_text
    b_idx = 0
    while b_idx < len(unmatched_base):
        b = unmatched_base[b_idx]
        b_route = extract_routing(b).get("route_text")
        if b_route is not None:
            h_match = next((h for h in unmatched_head if extract_routing(h).get("route_text") == b_route), None)
            if h_match is not None:
                matched_pairs.append((b, h_match))
                unmatched_base.pop(b_idx)
                unmatched_head.remove(h_match)
                continue
        b_idx += 1

    # Pass 3: match by non-empty view_text
    b_idx = 0
    while b_idx < len(unmatched_base):
        b = unmatched_base[b_idx]
        b_view = extract_routing(b).get("view_text")
        if b_view:
            h_match = next((h for h in unmatched_head if extract_routing(h).get("view_text") == b_view), None)
            if h_match is not None:
                matched_pairs.append((b, h_match))
                unmatched_base.pop(b_idx)
                unmatched_head.remove(h_match)
                continue
        b_idx += 1

    # Pass 4: if single pair remains and same callee, pair them (in-place modification of both route & view)
    if len(unmatched_base) == 1 and len(unmatched_head) == 1:
        if extract_routing(unmatched_base[0]).get("callee_name") == extract_routing(unmatched_head[0]).get("callee_name"):
            matched_pairs.append((unmatched_base.pop(0), unmatched_head.pop(0)))

    # Remaining unmatched are deletions / additions
    for b in unmatched_base:
        matched_pairs.append((b, None))
    for h in unmatched_head:
        matched_pairs.append((None, h))

    for base_node, head_node in matched_pairs:
        # Check if either side changed
        is_changed = (base_node is not None and _changed(base_node)) or (head_node is not None and _changed(head_node))
        if not is_changed:
            examined += 1
            continue

        b_info = extract_routing(base_node)
        h_info = extract_routing(head_node)

        # Deletion
        if head_node is None and base_node is not None:
            examined += 1
            b_route = b_info.get("route_text")
            b_name = b_info.get("name_text")
            ident = b_route or b_name or "pattern"
            findings.append(_finding(
                URL_PATTERN_ID,
                f"删除路由声明 '{ident}'。此线索不表示线上路由已 404。",
                _base_evidence(
                    path, base_node,
                    impact_type="pr_intrinsic_risk",
                    callee=b_info.get("callee_name"),
                    old_route=b_route,
                    new_route=None,
                    old_view=b_info.get("view_text"),
                    new_view=None,
                    old_name=b_name,
                    new_name=None,
                    change_kind="route_removed",
                ),
                "pr_intrinsic_risk",
            ))
            continue

        # Addition
        if base_node is None and head_node is not None:
            examined += 1
            h_route = h_info.get("route_text")
            h_name = h_info.get("name_text")
            ident = h_route or h_name or "pattern"
            findings.append(_finding(
                URL_PATTERN_ID,
                f"新增路由声明 '{ident}'。此线索不表示线上路由已 404。",
                _base_evidence(
                    path, head_node,
                    impact_type="pr_intrinsic_risk",
                    callee=h_info.get("callee_name"),
                    old_route=None,
                    new_route=h_route,
                    old_view=None,
                    new_view=h_info.get("view_text"),
                    old_name=None,
                    new_name=h_name,
                    change_kind="route_added",
                ),
                "pr_intrinsic_risk",
            ))
            continue

        # Paired modification
        assert base_node is not None and head_node is not None
        examined += 1
        b_route = b_info.get("route_text")
        h_route = h_info.get("route_text")
        b_view = b_info.get("view_text")
        h_view = h_info.get("view_text")
        b_name = b_info.get("name_text")
        h_name = h_info.get("name_text")

        route_diff = b_route != h_route
        view_diff = b_view != h_view
        name_diff = b_name != h_name

        if not (route_diff or view_diff or name_diff):
            # Only formatting/whitespace changed
            continue

        ident = h_route or h_name or b_route or b_name or "pattern"
        if route_diff:
            msg = f"路由声明 '{ident}' 路径变更 ('{b_route}' → '{h_route}')。此线索不表示线上路由已 404。"
            change_kind = "route_changed"
        elif view_diff:
            msg = f"路由声明 '{ident}' 视图变更 ('{b_view}' → '{h_view}')。此线索不表示线上路由已 404。"
            change_kind = "view_changed"
        else:
            msg = f"路由声明 '{ident}' 名称变更 ('{b_name}' → '{h_name}')。此线索不表示线上路由已 404。"
            change_kind = "name_changed"

        findings.append(_finding(
            URL_PATTERN_ID,
            msg,
            _base_evidence(
                path, head_node,
                impact_type="pr_intrinsic_risk",
                callee=h_info.get("callee_name"),
                old_route=b_route,
                new_route=h_route,
                old_view=b_view,
                new_view=h_view,
                old_name=b_name,
                new_name=h_name,
                change_kind=change_kind,
            ),
            "pr_intrinsic_risk",
        ))

    return findings, gaps, {"examined": examined, "gaps": gaps}


_COLLECTORS = {
    VIEWSET_RULE_ID: _collect_viewset,
    PARAM_ADDED_ID: _collect_param_added,
    PARAM_REMOVED_ID: _collect_param_removed,
    URL_PATTERN_ID: _collect_url_pattern,
}


def collect_api_findings(
    structure_record: dict[str, Any],
    enabled: set[str],
) -> tuple[list[dict[str, Any]], list[dict[str, Any]], dict[str, dict[str, Any]]]:
    return run_file_collectors(structure_record, enabled, _COLLECTORS)
