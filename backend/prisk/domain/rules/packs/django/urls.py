"""Django pack URL routing and CSRF exemption rules."""

from __future__ import annotations

import ast
from typing import Any

from ...core.base import (
    REASON_DETAILS as _REASON_DETAILS,
    REASON_FRAMEWORK as _REASON_FRAMEWORK,
    base_evidence as _base_evidence,
    expr_last_segment as _expr_last_segment,
    has_changed_lines as _changed,
    is_test_file as _is_test_file,
    last_segment as _last_segment,
    make_finding as _finding,
    nodes_by_side as _nodes,
    parse_expr as _parse_expr,
    record_path as _path,
)


URL_PATTERN_ID = "api.django_url_pattern_changed"
CSRF_RULE_ID = "auth.django_csrf_exempt_added"

_SUPPORTED_ROUTING_CALLEES = frozenset({"path", "re_path", "register"})

_NON_CSRF_STANDARD_DECORATORS = frozenset({
    # Python builtins & stdlib decorators
    "property",
    "classmethod",
    "staticmethod",
    "abstractmethod",
    "cached_property",
    "dataclass",
    "lru_cache",
    "cache",
    "contextmanager",
    "asynccontextmanager",
    "overload",
    "override",
    "final",
    "total_ordering",
    "setter",
    "getter",
    "deleter",
    # Known Django / DRF non-csrf-exempt decorators
    "login_required",
    "staff_member_required",
    "permission_required",
    "user_passes_test",
    "require_POST",
    "require_GET",
    "require_safe",
    "require_http_methods",
    "atomic",
    "never_cache",
    "sensitive_variables",
    "sensitive_post_parameters",
    "simple_tag",
    "inclusion_tag",
    "filter",
    "api_view",
    "action",
    "permission_classes",
    "authentication_classes",
    "throttle_classes",
    "renderer_classes",
    "parser_classes",
})


def _csrf_closed_form(expression: str, *, truncated: bool) -> dict[str, Any]:
    if truncated:
        return {"status": "unsupported"}
    segment = expression.strip()
    last = _last_segment(segment)
    if last == "csrf_exempt" and "(" not in segment.split("csrf_exempt", 1)[0]:
        # bare name or attr ending in csrf_exempt, not a call wrapper other than the name itself
        if segment == "csrf_exempt" or segment.endswith(".csrf_exempt"):
            return {"status": "hit", "form": "csrf_exempt"}
    tree = _parse_expr(segment)
    if tree is None:
        # alias-like: identifier that is not csrf_exempt
        if last and last != "csrf_exempt" and "(" not in segment:
            return {"status": "framework", "form": "alias"}
        return {"status": "unsupported"}
    if isinstance(tree, (ast.Name, ast.Attribute)):
        seg = _expr_last_segment(tree)
        if seg == "csrf_exempt":
            return {"status": "hit", "form": "csrf_exempt"}
        if seg in _NON_CSRF_STANDARD_DECORATORS:
            return {"status": "examined"}
        return {"status": "framework", "form": "alias"}
    if isinstance(tree, ast.Call) and _expr_last_segment(tree.func) == "method_decorator":
        candidates: list[ast.AST] = list(tree.args)
        for kw in tree.keywords:
            if kw.arg in {None, "decorator"}:
                candidates.append(kw.value)
        for candidate in candidates:
            if isinstance(candidate, (ast.List, ast.Tuple)):
                for element in candidate.elts:
                    if _expr_last_segment(element) == "csrf_exempt":
                        return {"status": "hit", "form": "method_decorator"}
            elif _expr_last_segment(candidate) == "csrf_exempt":
                return {"status": "hit", "form": "method_decorator"}
        return {"status": "examined"}
    return {"status": "examined"}


def _collect_csrf(file_item: dict[str, Any], enabled: set[str]) -> tuple[list, list, dict]:
    if CSRF_RULE_ID not in enabled:
        return [], [], {}
    path = _path(file_item)
    if _is_test_file(file_item, path):
        return [], [], {"examined": 0, "gaps": []}
    findings: list[dict[str, Any]] = []
    gaps: list[dict[str, str]] = []
    examined = 0
    base_by_owner: dict[str, set[str]] = {}
    for node in _nodes(file_item, side="base", kind="decorator"):
        owner = str((node.get("details") or {}).get("owner") or "")
        expression = str((node.get("details") or {}).get("expression") or node.get("source_segment") or "").strip()
        if expression:
            base_by_owner.setdefault(owner, set()).add(expression)
    for node in _nodes(file_item, side="base", kind="function") + _nodes(file_item, side="base", kind="class"):
        owner = str(node.get("qualified_name") or node.get("name") or "")
        for expression in (node.get("details") or {}).get("decorators") or []:
            text = str(expression).strip()
            if text:
                base_by_owner.setdefault(owner, set()).add(text)

    # Explicit changed decorator nodes drive Hit / Unanalyzed.
    for node in _nodes(file_item, side="head", kind="decorator"):
        if not _changed(node):
            continue
        details = node.get("details") if isinstance(node.get("details"), dict) else {}
        expression = str(details.get("expression") or node.get("source_segment") or "").strip()
        owner = str(details.get("owner") or "")
        truncated = bool(node.get("source_segment_truncated"))
        classified = _csrf_closed_form(expression, truncated=truncated)
        node_id = str(node.get("node_id") or "")
        if classified["status"] == "hit":
            examined += 1
            if expression in base_by_owner.get(owner, set()):
                continue
            findings.append(_finding(
                CSRF_RULE_ID,
                f"所有者 {owner or 'unknown'} 新增装饰器 {expression}。此线索只要求复核 CSRF 中间件覆盖，不表示跨站请求已发生。",
                _base_evidence(
                    path, node,
                    impact_type="external_impact",
                    owner=owner,
                    decorator_expression=expression,
                    base_status="absent",
                    decorator_form=classified.get("form"),
                ),
                "external_impact",
            ))
        elif classified["status"] == "framework":
            gaps.append({"path": path, "node_id": node_id, "reason": _REASON_FRAMEWORK})
        elif classified["status"] == "unsupported":
            gaps.append({"path": path, "node_id": node_id, "reason": _REASON_DETAILS})
        else:
            examined += 1

    # Body-only edits: function/class still carries decorator list → count as examined NotFound.
    for node in _nodes(file_item, side="head", kind="function") + _nodes(file_item, side="head", kind="class"):
        if not _changed(node):
            continue
        decorators = (node.get("details") or {}).get("decorators") or []
        if not decorators:
            continue
        for expression in decorators:
            classified = _csrf_closed_form(str(expression).strip(), truncated=False)
            if classified["status"] in {"hit", "examined"}:
                examined += 1
            elif classified["status"] == "framework":
                # unchanged alias on body edit is still framework context if newly introduced via details only
                pass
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

        # Pure route addition is backward-compatible and converged to NotFound (Task 044 noise governance).
        if base_node is None and head_node is not None:
            examined += 1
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

DJANGO_URL_COLLECTORS = {
    URL_PATTERN_ID: _collect_url_pattern,
    CSRF_RULE_ID: _collect_csrf,
}
