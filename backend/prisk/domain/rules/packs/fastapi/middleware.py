"""FastAPI CORS wildcard+credentials and router/middleware removal rules."""

from __future__ import annotations

import ast
from typing import Any

from ...core.base import (
    REASON_DETAILS as _REASON_DETAILS,
    base_evidence as _base_evidence,
    expr_last_segment as _expr_last_segment,
    has_changed_lines as _changed,
    is_test_file as _is_test_file,
    make_finding as _finding,
    nodes_by_side as _nodes,
    parse_expr as _parse_expr,
    record_path as _path,
)
from .common import file_imports_fastapi, file_imports_fastapi_or_starlette, module_file_decorators


CORS_WILDCARD_ID = "config.fastapi_cors_wildcard_credentials"
ROUTER_OR_MIDDLEWARE_REMOVED_ID = "api.fastapi_router_or_middleware_removed"

_NON_WEB_MIDDLEWARE_RECEIVERS: frozenset[str] = frozenset({
    "broker",
    "celery",
    "dramatiq",
    "worker",
    "queue",
    "bus",
    "pipeline",
    "client",
    "session",
})


def _contains_wildcard_origin(node: ast.AST | None) -> str:
    """Return ``'wildcard' | 'safe' | 'unsupported'``."""
    if node is None:
        return "safe"
    if isinstance(node, ast.Constant) and isinstance(node.value, str):
        return "wildcard" if node.value.strip() == "*" else "safe"
    if isinstance(node, (ast.List, ast.Tuple, ast.Set)):
        if any(isinstance(elem, ast.Starred) for elem in node.elts):
            return "unsupported"
        has_dynamic = False
        for elem in node.elts:
            if isinstance(elem, ast.Constant) and isinstance(elem.value, str):
                if elem.value.strip() == "*":
                    return "wildcard"
            else:
                has_dynamic = True
        return "unsupported" if has_dynamic else "safe"
    return "unsupported"


def _bool_literal(node: ast.AST | None) -> str:
    """Return ``'true' | 'false' | 'absent' | 'unsupported'``."""
    if node is None:
        return "absent"
    if isinstance(node, ast.Constant) and isinstance(node.value, bool):
        return "true" if node.value else "false"
    return "unsupported"


def _is_cors_call(tree: ast.Call) -> bool:
    last = _expr_last_segment(tree.func)
    if last == "CORSMiddleware":
        return True
    if last == "add_middleware":
        mw_arg = next((kw.value for kw in tree.keywords if kw.arg == "middleware_class"), None)
        if mw_arg is None and tree.args and not isinstance(tree.args[0], ast.Starred):
            mw_arg = tree.args[0]
        return _expr_last_segment(mw_arg) == "CORSMiddleware"
    return False


def _collect_cors_wildcard_credentials(
    file_item: dict[str, Any],
    enabled: set[str],
) -> tuple[list[dict[str, Any]], list[dict[str, str]], dict[str, Any]]:
    if CORS_WILDCARD_ID not in enabled:
        return [], [], {}
    path = _path(file_item)
    if _is_test_file(file_item, path):
        return [], [], {"examined": 0, "gaps": []}

    findings: list[dict[str, Any]] = []
    gaps: list[dict[str, str]] = []
    examined = 0

    for call_node in _nodes(file_item, side="head", kind="call"):
        if not _changed(call_node):
            continue
        details = call_node.get("details") if isinstance(call_node.get("details"), dict) else {}
        last = details.get("attribute_callee_name") or details.get("direct_callee_name")
        if last not in {"add_middleware", "CORSMiddleware"}:
            continue
        segment = str(call_node.get("source_segment") or "")
        if call_node.get("source_segment_truncated"):
            if "CORSMiddleware" in segment:
                gaps.append({"path": path, "node_id": str(call_node.get("node_id") or ""), "reason": _REASON_DETAILS})
            continue
        tree = _parse_expr(segment)
        if not isinstance(tree, ast.Call) or not _is_cors_call(tree):
            continue

        if any(kw.arg is None for kw in tree.keywords):
            gaps.append({"path": path, "node_id": str(call_node.get("node_id") or ""), "reason": _REASON_DETAILS})
            continue

        origins_node = next((kw.value for kw in tree.keywords if kw.arg == "allow_origins"), None)
        creds_node = next((kw.value for kw in tree.keywords if kw.arg == "allow_credentials"), None)

        origins_state = _contains_wildcard_origin(origins_node)
        creds_state = _bool_literal(creds_node)

        if origins_state == "wildcard" and creds_state == "true":
            examined += 1
            findings.append(_finding(
                CORS_WILDCARD_ID,
                "CORSMiddleware 同时配置了通配符 allow_origins=['*'] 与 allow_credentials=True，存在跨域凭证泄露风险。",
                _base_evidence(
                    path,
                    call_node,
                    impact_type="external_impact",
                    allow_origins="*",
                    allow_credentials=True,
                ),
                "external_impact",
            ))
            continue

        if (origins_state == "unsupported" and creds_state in {"true", "unsupported"}) or (
            creds_state == "unsupported" and origins_state in {"wildcard", "unsupported"}
        ):
            gaps.append({"path": path, "node_id": str(call_node.get("node_id") or ""), "reason": _REASON_DETAILS})
            continue

        examined += 1

    return findings, gaps, {"examined": examined, "gaps": gaps}


def _mount_inventory(file_item: dict[str, Any], side: str) -> tuple[dict[str, dict[str, Any]], list[dict[str, str]]]:
    path = _path(file_item)
    items: dict[str, dict[str, Any]] = {}
    gaps: list[dict[str, str]] = []
    has_web_import = (
        file_imports_fastapi_or_starlette(file_item, "base")
        or file_imports_fastapi_or_starlette(file_item, "head")
    )

    for call_node in _nodes(file_item, side=side, kind="call"):
        details = call_node.get("details") if isinstance(call_node.get("details"), dict) else {}
        last = details.get("attribute_callee_name") or details.get("direct_callee_name")
        if last not in {"include_router", "add_middleware"}:
            continue
        segment = str(call_node.get("source_segment") or "")
        if call_node.get("source_segment_truncated"):
            gaps.append({"path": path, "node_id": str(call_node.get("node_id") or ""), "reason": _REASON_DETAILS})
            continue
        tree = _parse_expr(segment)
        if not isinstance(tree, ast.Call):
            gaps.append({"path": path, "node_id": str(call_node.get("node_id") or ""), "reason": _REASON_DETAILS})
            continue
        if last == "add_middleware":
            recv = (
                (_expr_last_segment(tree.func.value) or "").lower()
                if isinstance(tree.func, ast.Attribute)
                else ""
            )
            if recv in _NON_WEB_MIDDLEWARE_RECEIVERS:
                continue
            if not (has_web_import or recv in {"app", "application", "api", "server"} or recv.endswith(("app", "api"))):
                continue
        if any(isinstance(arg, ast.Starred) for arg in tree.args) or any(kw.arg is None for kw in tree.keywords):
            gaps.append({"path": path, "node_id": str(call_node.get("node_id") or ""), "reason": _REASON_DETAILS})
            continue

        scope = str(call_node.get("qualified_name") or "<module>")
        if last == "include_router":
            router_arg = next((kw.value for kw in tree.keywords if kw.arg == "router"), None)
            if router_arg is None and tree.args:
                router_arg = tree.args[0]
            if router_arg is None:
                gaps.append({"path": path, "node_id": str(call_node.get("node_id") or ""), "reason": _REASON_DETAILS})
                continue
            target = ast.unparse(router_arg)
            prefix_node = next((kw.value for kw in tree.keywords if kw.arg == "prefix"), None)
            prefix_status = "absent"
            prefix_val: str | None = None
            if prefix_node is not None:
                if isinstance(prefix_node, ast.Constant) and isinstance(prefix_node.value, str):
                    prefix_status = "str"
                    prefix_val = prefix_node.value
                else:
                    prefix_status = "dynamic"
            key = f"include_router:{scope}:{target}"
            items[key] = {
                "kind": "include_router",
                "target": target,
                "prefix_status": prefix_status,
                "prefix": prefix_val,
                "node": call_node,
            }
        else:
            mw_arg = next((kw.value for kw in tree.keywords if kw.arg == "middleware_class"), None)
            if mw_arg is None and tree.args:
                mw_arg = tree.args[0]
            if mw_arg is None:
                gaps.append({"path": path, "node_id": str(call_node.get("node_id") or ""), "reason": _REASON_DETAILS})
                continue
            target = ast.unparse(mw_arg)
            key = f"add_middleware:{scope}:{target}"
            items[key] = {
                "kind": "add_middleware",
                "target": target,
                "node": call_node,
            }

    # Include @app.middleware("http") decorators from module file_decorators.
    has_fa = file_imports_fastapi(file_item, side)
    file_decs = module_file_decorators(file_item, side)
    dec_nodes_by_owner = {
        str((n.get("details") or {}).get("owner") or ""): n
        for n in _nodes(file_item, side=side, kind="decorator")
    }
    for owner, dec_list in file_decs.items():
        for dec in dec_list:
            if dec.get("name") != "middleware" or not dec.get("is_call"):
                continue
            expr = str(dec.get("expression") or "")
            tree = _parse_expr(expr)
            if not isinstance(tree, ast.Call) or not isinstance(tree.func, ast.Attribute):
                continue
            recv = (_expr_last_segment(tree.func.value) or "").lower()
            if not (has_fa or recv in {"app", "application"} or recv.endswith("app")):
                continue
            key = f"middleware_decorator:{owner}"
            node = dec_nodes_by_owner.get(owner) or {"node_id": f"{side}:decorator:{owner}", "kind": "decorator", "qualified_name": owner, "changed_lines": []}
            items[key] = {
                "kind": "middleware_decorator",
                "target": owner,
                "node": node,
            }

    return items, gaps


def _collect_router_or_middleware_removed(
    file_item: dict[str, Any],
    enabled: set[str],
) -> tuple[list[dict[str, Any]], list[dict[str, str]], dict[str, Any]]:
    if ROUTER_OR_MIDDLEWARE_REMOVED_ID not in enabled:
        return [], [], {}
    path = _path(file_item)
    if _is_test_file(file_item, path):
        return [], [], {"examined": 0, "gaps": []}

    base_items, base_gaps = _mount_inventory(file_item, "base")
    head_items, head_gaps = _mount_inventory(file_item, "head")
    gaps = [*base_gaps, *head_gaps]
    findings: list[dict[str, Any]] = []
    examined = 0

    for key in sorted(set(base_items) | set(head_items)):
        b_item = base_items.get(key)
        h_item = head_items.get(key)

        if b_item is not None and h_item is None:
            kind = b_item["kind"]
            if kind in {"include_router", "add_middleware"}:
                b_start = b_item["node"].get("start_line")
                b_changed = set(b_item["node"].get("changed_lines") or [])
                if isinstance(b_start, int) and b_start not in b_changed:
                    # Pure deletion of an interior kwarg line (e.g. tags=[...]) inside a surviving multiline call.
                    examined += 1
                    continue
            examined += 1
            label = "路由挂载 include_router" if kind == "include_router" else "中间件挂载"
            findings.append(_finding(
                ROUTER_OR_MIDDLEWARE_REMOVED_ID,
                f"FastAPI {label}（{b_item['target']}）被移除，可能导致下挂接口不可达或全局中间件保护缺失。",
                _base_evidence(
                    path,
                    b_item["node"],
                    impact_type="external_impact",
                    mount_kind=kind,
                    target=b_item["target"],
                    change_kind="removed",
                ),
                "external_impact",
            ))
            continue

        if b_item is None and h_item is not None:
            if _changed(h_item["node"]):
                examined += 1
            continue

        assert b_item is not None and h_item is not None
        if not (_changed(h_item["node"]) or _changed(b_item["node"])):
            continue
        if b_item["kind"] == "include_router":
            if b_item["prefix_status"] == "dynamic" or h_item["prefix_status"] == "dynamic":
                gaps.append({"path": path, "node_id": str(h_item["node"].get("node_id") or ""), "reason": _REASON_DETAILS})
                continue
            examined += 1
            if b_item["prefix"] != h_item["prefix"]:
                findings.append(_finding(
                    ROUTER_OR_MIDDLEWARE_REMOVED_ID,
                    f"FastAPI include_router({h_item['target']}) 的路由前缀发生变更（{b_item['prefix']!r} → {h_item['prefix']!r}），可能破坏外部 API 路径契约。",
                    _base_evidence(
                        path,
                        h_item["node"],
                        impact_type="external_impact",
                        mount_kind="include_router",
                        target=h_item["target"],
                        change_kind="prefix_changed",
                        base_prefix=b_item["prefix"],
                        head_prefix=h_item["prefix"],
                    ),
                    "external_impact",
                ))
        else:
            examined += 1

    return findings, gaps, {"examined": examined, "gaps": gaps}


FASTAPI_MIDDLEWARE_COLLECTORS = {
    CORS_WILDCARD_ID: _collect_cors_wildcard_credentials,
    ROUTER_OR_MIDDLEWARE_REMOVED_ID: _collect_router_or_middleware_removed,
}
