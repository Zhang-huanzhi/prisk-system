"""FastAPI response_model removal rule with full generic Subscript support (e.g. Page[PostResponse])."""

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
    parse_module as _parse_module,
    record_path as _path,
)
from .common import (
    collect_side_functions,
    file_imports_fastapi,
    function_route_decorators,
    module_file_decorators,
    parse_route_decorator,
)


RESPONSE_MODEL_REMOVED_ID = "api.fastapi_response_model_removed"

_WEAK_RETURN_ANNOTATIONS: frozenset[str] = frozenset({"None", "Any", "dict", "object", "Response", "JSONResponse"})

_HTTP_RESPONSE_EXACT: frozenset[str] = frozenset({
    "Response",
    "HTMLResponse",
    "PlainTextResponse",
    "JSONResponse",
    "ORJSONResponse",
    "UJSONResponse",
    "RedirectResponse",
    "StreamingResponse",
    "FileResponse",
    "EventSourceResponse",
    "HXRedirectResponse",
})
_HTTP_RESPONSE_SUFFIXES: tuple[str, ...] = (
    "RedirectResponse",
    "StreamingResponse",
    "HTMLResponse",
    "FileResponse",
    "PlainTextResponse",
)
_NO_BODY_METHODS: frozenset[str] = frozenset({"DELETE", "HEAD", "OPTIONS"})


def _is_raw_http_response_type(node: ast.AST) -> bool:
    if isinstance(node, ast.Constant) and node.value is None:
        return True
    if isinstance(node, (ast.Name, ast.Attribute)):
        seg = _expr_last_segment(node) or ""
        return seg in _HTTP_RESPONSE_EXACT or seg.endswith(_HTTP_RESPONSE_SUFFIXES)
    if isinstance(node, ast.BinOp) and isinstance(node.op, ast.BitOr):
        return _is_raw_http_response_type(node.left) and _is_raw_http_response_type(node.right)
    if isinstance(node, ast.Subscript):
        head = _expr_last_segment(node.value) or ""
        if head in {"Optional", "Union"}:
            elts = list(node.slice.elts) if isinstance(node.slice, ast.Tuple) else [node.slice]
            return bool(elts) and all(_is_raw_http_response_type(e) for e in elts)
    return False


def _route_is_204_or_no_body_method(routes: list[dict[str, Any]]) -> bool:
    if not routes:
        return False
    all_no_body = True
    for route in routes:
        methods = set(route.get("methods") or [])
        kw_map = route.get("keywords") or {}
        sc_node = kw_map.get("status_code")
        is_204 = (
            (isinstance(sc_node, ast.Constant) and sc_node.value == 204)
            or (isinstance(sc_node, (ast.Name, ast.Attribute)) and (_expr_last_segment(sc_node) or "") == "HTTP_204_NO_CONTENT")
        )
        if not (is_204 or (methods and methods.issubset(_NO_BODY_METHODS))):
            all_no_body = False
            break
    return all_no_body


def _function_returns_no_value(func_node: dict[str, Any] | None) -> bool:
    """True when an untruncated function body has no ``return <non-None>`` statement."""
    if func_node is None or func_node.get("source_segment_truncated"):
        return False
    tree = _parse_module(func_node.get("source_segment") if isinstance(func_node.get("source_segment"), str) else None)
    if tree is None or not tree.body or not isinstance(tree.body[0], (ast.FunctionDef, ast.AsyncFunctionDef)):
        return False
    fn = tree.body[0]

    def _has_value_return(stmts: list[ast.stmt]) -> bool:
        for stmt in stmts:
            if isinstance(stmt, ast.Return):
                if stmt.value is not None and not (isinstance(stmt.value, ast.Constant) and stmt.value.value is None):
                    return True
            elif isinstance(stmt, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
                continue
            else:
                for child in ast.iter_child_nodes(stmt):
                    if isinstance(child, ast.stmt) and _has_value_return([child]):
                        return True
        return False

    return not _has_value_return(list(fn.body))


def _is_non_serialized_response_endpoint(routes: list[dict[str, Any]], func_node: dict[str, Any] | None) -> bool:
    """True when FastAPI requires ``response_model=None`` (raw HTTP Response return type or no-body DELETE/204)."""
    if func_node is not None:
        returns = ((func_node.get("details") or {}).get("signature") or {}).get("returns")
        if isinstance(returns, str) and returns.strip():
            tree = _parse_expr(returns)
            if tree is not None and _is_raw_http_response_type(tree):
                return True
    if _route_is_204_or_no_body_method(routes) and _function_returns_no_value(func_node):
        return True
    return False


def _classify_response_model_kw(route: dict[str, Any]) -> dict[str, Any]:
    if route.get("has_star_kwargs"):
        return {"status": "unsupported", "expr": None}
    kw_map = route.get("keywords") or {}
    if "response_model" not in kw_map:
        return {"status": "absent", "expr": None}
    val = kw_map["response_model"]
    if isinstance(val, ast.Constant) and val.value is None:
        return {"status": "explicit_none", "expr": "None"}
    # Accept Name, Attribute, generic Subscript (e.g. Page[PostResponse], list[ItemOut]), Union/BinOp.
    if isinstance(val, (ast.Name, ast.Attribute, ast.Subscript, ast.BinOp)):
        try:
            text = ast.unparse(val)
        except Exception:
            return {"status": "unsupported", "expr": None}
        return {"status": "present", "expr": text}
    return {"status": "unsupported", "expr": None}


def _has_typed_return_model(func_node: dict[str, Any] | None) -> bool:
    if func_node is None:
        return False
    returns = ((func_node.get("details") or {}).get("signature") or {}).get("returns")
    if not isinstance(returns, str) or not returns.strip():
        return False
    tree = _parse_expr(returns)
    if tree is None:
        return False
    if isinstance(tree, ast.Constant) and tree.value is None:
        return False
    if isinstance(tree, (ast.Name, ast.Attribute)):
        return (_expr_last_segment(tree) or "") not in _WEAK_RETURN_ANNOTATIONS
    if isinstance(tree, ast.Subscript):
        head = _expr_last_segment(tree.value) or ""
        if head in {"dict", "Dict", "Mapping"}:
            return False
        return True
    return False


def _evaluate_route_pair(
    base_routes: list[dict[str, Any]],
    head_routes: list[dict[str, Any]],
    head_fn: dict[str, Any] | None,
) -> tuple[str, dict[str, Any]]:
    """Return ``('hit' | 'ok' | 'unsupported', detail)``."""
    base_states = [_classify_response_model_kw(r) for r in base_routes]
    head_states = [_classify_response_model_kw(r) for r in head_routes]
    if any(s["status"] == "unsupported" for s in (*base_states, *head_states)):
        return "unsupported", {}

    base_present = [s["expr"] for s in base_states if s["status"] == "present"]
    head_present = [s["expr"] for s in head_states if s["status"] == "present"]
    head_explicit_none = any(s["status"] == "explicit_none" for s in head_states)

    if head_explicit_none and (base_present or not any(s["status"] == "explicit_none" for s in base_states)):
        if _is_non_serialized_response_endpoint(head_routes, head_fn):
            return "ok", {}
        if not base_present and _route_is_204_or_no_body_method(head_routes):
            return "ok", {}
        return "hit", {
            "removal_kind": "explicit_none",
            "base_response_models": base_present,
            "head_response_models": head_present,
        }
    if base_present and len(head_present) < len(base_present):
        # FastAPI allows replacing response_model=Model with -> Model return annotation,
        # unless response_model=None was explicitly specified.
        if not head_explicit_none and _has_typed_return_model(head_fn):
            return "ok", {}
        return "hit", {
            "removal_kind": "removed",
            "base_response_models": base_present,
            "head_response_models": head_present,
        }
    return "ok", {}


def _collect_response_model_removed(
    file_item: dict[str, Any],
    enabled: set[str],
) -> tuple[list[dict[str, Any]], list[dict[str, str]], dict[str, Any]]:
    if RESPONSE_MODEL_REMOVED_ID not in enabled:
        return [], [], {}
    path = _path(file_item)
    if _is_test_file(file_item, path):
        return [], [], {"examined": 0, "gaps": []}

    has_fa = file_imports_fastapi(file_item, "base") or file_imports_fastapi(file_item, "head")
    base_funcs = collect_side_functions(file_item, "base")
    head_funcs = collect_side_functions(file_item, "head")
    base_decs = module_file_decorators(file_item, "base")
    head_decs = module_file_decorators(file_item, "head")

    findings: list[dict[str, Any]] = []
    gaps: list[dict[str, str]] = []
    examined = 0
    handled_owners: set[str] = set()

    for qname in sorted(set(base_funcs) | set(head_funcs)):
        base_fn = base_funcs.get(qname)
        head_fn = head_funcs.get(qname)
        base_routes, b_unsup = (
            function_route_decorators(base_fn, base_decs, has_fastapi_import=has_fa)
            if base_fn is not None
            else ([], False)
        )
        head_routes, h_unsup = (
            function_route_decorators(head_fn, head_decs, has_fastapi_import=has_fa)
            if head_fn is not None
            else ([], False)
        )
        if not base_routes and not head_routes:
            continue
        handled_owners.add(qname)
        probe = head_fn or base_fn
        assert probe is not None
        if b_unsup or h_unsup:
            gaps.append({"path": path, "node_id": str(probe.get("node_id") or ""), "reason": _REASON_DETAILS})
            continue
        if head_fn is None or not head_routes:
            continue
        if not (_changed(head_fn) or (base_fn is not None and _changed(base_fn))):
            continue

        verdict, detail = _evaluate_route_pair(base_routes, head_routes, head_fn)
        if verdict == "unsupported":
            gaps.append({"path": path, "node_id": str(head_fn.get("node_id") or ""), "reason": _REASON_DETAILS})
            continue
        examined += 1
        if verdict == "hit":
            reason_label = "显式设为 None" if detail["removal_kind"] == "explicit_none" else "移除"
            findings.append(_finding(
                RESPONSE_MODEL_REMOVED_ID,
                f"FastAPI 路由 {qname} 的 response_model 被{reason_label}（base={detail['base_response_models']} → head={detail['head_response_models']}），可能失去出参字段裁剪与敏感字段过滤保护。",
                _base_evidence(
                    path,
                    head_fn,
                    impact_type="external_impact",
                    endpoint=qname,
                    **detail,
                ),
                "external_impact",
            ))

    # Decorator-only edits where the def line was untouched.
    changed_dec_owners: dict[str, dict[str, Any]] = {}
    for dec_node in _nodes(file_item, side="head", kind="decorator") + _nodes(file_item, side="base", kind="decorator"):
        if not _changed(dec_node):
            continue
        owner = str((dec_node.get("details") or {}).get("owner") or "")
        if owner and owner not in handled_owners:
            changed_dec_owners.setdefault(owner, dec_node)

    for owner, evidence_node in sorted(changed_dec_owners.items()):
        b_routes: list[dict[str, Any]] = []
        h_routes: list[dict[str, Any]] = []
        unsup = False
        for item in base_decs.get(owner) or []:
            parsed = parse_route_decorator(str(item.get("expression") or ""), has_fastapi_import=has_fa)
            if parsed["status"] == "route":
                b_routes.append(parsed)
            elif parsed["status"] == "unsupported":
                unsup = True
        for item in head_decs.get(owner) or []:
            parsed = parse_route_decorator(str(item.get("expression") or ""), has_fastapi_import=has_fa)
            if parsed["status"] == "route":
                h_routes.append(parsed)
            elif parsed["status"] == "unsupported":
                unsup = True
        if not b_routes and not h_routes:
            continue
        if unsup:
            gaps.append({"path": path, "node_id": str(evidence_node.get("node_id") or ""), "reason": _REASON_DETAILS})
            continue
        if not h_routes:
            continue
        verdict, detail = _evaluate_route_pair(b_routes, h_routes, None)
        if verdict == "unsupported":
            gaps.append({"path": path, "node_id": str(evidence_node.get("node_id") or ""), "reason": _REASON_DETAILS})
            continue
        examined += 1
        if verdict == "hit":
            reason_label = "显式设为 None" if detail["removal_kind"] == "explicit_none" else "移除"
            findings.append(_finding(
                RESPONSE_MODEL_REMOVED_ID,
                f"FastAPI 路由 {owner} 的 response_model 被{reason_label}（base={detail['base_response_models']} → head={detail['head_response_models']}），可能失去出参字段裁剪与敏感字段过滤保护。",
                _base_evidence(
                    path,
                    evidence_node,
                    impact_type="external_impact",
                    endpoint=owner,
                    **detail,
                ),
                "external_impact",
            ))

    return findings, gaps, {"examined": examined, "gaps": gaps}


FASTAPI_RESPONSE_MODEL_COLLECTORS = {
    RESPONSE_MODEL_REMOVED_ID: _collect_response_model_removed,
}
