"""FastAPI route contract change and blocking-call-in-async-route rules."""

from __future__ import annotations

from typing import Any

from ...core.base import (
    REASON_DETAILS as _REASON_DETAILS,
    base_evidence as _base_evidence,
    has_changed_lines as _changed,
    is_test_file as _is_test_file,
    make_finding as _finding,
    nodes_by_side as _nodes,
    record_path as _path,
)
from .common import (
    collect_side_functions,
    file_imports_fastapi,
    function_route_decorators,
    is_annotated_dep_alias_candidate,
    is_framework_injected_param,
    is_parameter_required,
    module_file_decorators,
    parse_route_decorator,
)


ROUTE_CONTRACT_ID = "api.fastapi_route_contract_changed"
BLOCKING_ASYNC_ID = "code.fastapi_blocking_call_in_async_route"

_REQUESTS_METHODS: frozenset[str] = frozenset({
    "get",
    "post",
    "put",
    "delete",
    "patch",
    "head",
    "options",
    "request",
})


def _route_signatures(routes: list[dict[str, Any]]) -> tuple[set[tuple[str | None, str]], bool]:
    """Return ``({(path, HTTP_METHOD), ...}, has_unsupported)``."""
    sigs: set[tuple[str | None, str]] = set()
    unsupported = False
    for route in routes:
        if route.get("has_star_args") or route.get("has_star_kwargs"):
            unsupported = True
            continue
        if route.get("path_status") == "dynamic" or route.get("methods_status") == "dynamic":
            unsupported = True
            continue
        path_val = route.get("path")
        for method in route.get("methods") or []:
            sigs.add((path_val, str(method)))
    return sigs, unsupported


def _external_parameters(func_node: dict[str, Any]) -> dict[str, dict[str, Any]]:
    sig = (func_node.get("details") or {}).get("signature") or {}
    out: dict[str, dict[str, Any]] = {}
    for param in sig.get("parameters") or []:
        if not isinstance(param, dict):
            continue
        if is_framework_injected_param(param):
            continue
        pname = str(param.get("name") or "")
        if not pname:
            continue
        out[pname] = {
            "required": is_parameter_required(param),
            "kind": str(param.get("kind") or ""),
            "raw": param,
        }
    return out


def _injected_parameter_names(func_node: dict[str, Any]) -> set[str]:
    sig = (func_node.get("details") or {}).get("signature") or {}
    names: set[str] = set()
    for param in sig.get("parameters") or []:
        if isinstance(param, dict) and is_framework_injected_param(param):
            pname = str(param.get("name") or "")
            if pname:
                names.add(pname)
    return names


def _collect_route_contract(
    file_item: dict[str, Any],
    enabled: set[str],
) -> tuple[list[dict[str, Any]], list[dict[str, str]], dict[str, Any]]:
    if ROUTE_CONTRACT_ID not in enabled:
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
        base_routes, base_unsup = (
            function_route_decorators(base_fn, base_decs, has_fastapi_import=has_fa)
            if base_fn is not None
            else ([], False)
        )
        head_routes, head_unsup = (
            function_route_decorators(head_fn, head_decs, has_fastapi_import=has_fa)
            if head_fn is not None
            else ([], False)
        )
        if not base_routes and not head_routes:
            if base_unsup or head_unsup:
                probe = head_fn or base_fn
                assert probe is not None
                gaps.append({"path": path, "node_id": str(probe.get("node_id") or ""), "reason": _REASON_DETAILS})
            continue

        handled_owners.add(qname)
        probe = head_fn or base_fn
        assert probe is not None
        if base_unsup or head_unsup:
            gaps.append({"path": path, "node_id": str(probe.get("node_id") or ""), "reason": _REASON_DETAILS})
            continue

        # Pure new route endpoint -> NotFound
        if base_fn is None or not base_routes:
            if head_fn is not None and _changed(head_fn):
                _, h_sig_unsup = _route_signatures(head_routes)
                if h_sig_unsup:
                    gaps.append({"path": path, "node_id": str(head_fn.get("node_id") or ""), "reason": _REASON_DETAILS})
                else:
                    examined += 1
            continue

        # Route endpoint removed completely or route decorator stripped
        if head_fn is None or not head_routes:
            if head_fn is None:
                # Guard against pure-deletion edits inside a surviving route body (head_lines == []).
                base_start = base_fn.get("start_line")
                base_changed = set(base_fn.get("changed_lines") or [])
                header_deleted = isinstance(base_start, int) and base_start in base_changed
                still_decorated_in_head = any(
                    parse_route_decorator(str(d.get("expression") or ""), has_fastapi_import=has_fa)["status"] == "route"
                    for d in (head_decs.get(qname) or [])
                )
                if not header_deleted or still_decorated_in_head:
                    examined += 1
                    continue
            if _changed(base_fn) or (head_fn is not None and _changed(head_fn)):
                base_sigs, b_sig_unsup = _route_signatures(base_routes)
                if b_sig_unsup:
                    gaps.append({"path": path, "node_id": str(probe.get("node_id") or ""), "reason": _REASON_DETAILS})
                    continue
                examined += 1
                findings.append(_finding(
                    ROUTE_CONTRACT_ID,
                    f"FastAPI 路由端点 {qname} 被删除或移除了路由装饰器（原契约 {sorted(base_sigs)}），可能破坏既有调用方。",
                    _base_evidence(
                        path,
                        probe,
                        impact_type="external_impact",
                        endpoint=qname,
                        change_kind="route_removed",
                        base_routes=[{"path": p, "method": m} for p, m in sorted(base_sigs)],
                    ),
                    "external_impact",
                ))
            continue

        if not (_changed(head_fn) or _changed(base_fn)):
            continue

        base_sigs, b_sig_unsup = _route_signatures(base_routes)
        head_sigs, h_sig_unsup = _route_signatures(head_routes)
        if b_sig_unsup or h_sig_unsup:
            gaps.append({"path": path, "node_id": str(head_fn.get("node_id") or ""), "reason": _REASON_DETAILS})
            continue

        examined += 1
        reasons: list[str] = []
        removed_routes = sorted(base_sigs - head_sigs)
        if removed_routes:
            reasons.append(f"路径/方法变更（丢失 {removed_routes}）")

        base_params = _external_parameters(base_fn)
        head_params = _external_parameters(head_fn)
        base_injected = _injected_parameter_names(base_fn)
        removed_params = sorted(set(base_params) - set(head_params))
        added_required = sorted(
            name for name, meta in head_params.items()
            if name not in base_params
            and meta["required"]
            and not (name in base_injected and is_annotated_dep_alias_candidate(meta["raw"]))
        )
        tightened_required = sorted(
            name for name, meta in head_params.items()
            if name in base_params and not base_params[name]["required"] and meta["required"]
        )
        if removed_params:
            reasons.append(f"删除既有参数 {removed_params}")
        if added_required:
            reasons.append(f"新增无默认必填参数 {added_required}")
        if tightened_required:
            reasons.append(f"既有可选参数收紧为必填 {tightened_required}")

        if reasons:
            findings.append(_finding(
                ROUTE_CONTRACT_ID,
                f"FastAPI 路由端点 {qname} 发生接口契约破坏性变更：{'；'.join(reasons)}。",
                _base_evidence(
                    path,
                    head_fn,
                    impact_type="external_impact",
                    endpoint=qname,
                    removed_routes=[{"path": p, "method": m} for p, m in removed_routes],
                    removed_parameters=removed_params,
                    added_required_parameters=added_required,
                    tightened_required_parameters=tightened_required,
                ),
                "external_impact",
            ))

    # Decorator-only edits where the function signature line itself did not change.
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
        base_sigs, b_unsup = _route_signatures(b_routes)
        head_sigs, h_unsup = _route_signatures(h_routes)
        if b_unsup or h_unsup:
            gaps.append({"path": path, "node_id": str(evidence_node.get("node_id") or ""), "reason": _REASON_DETAILS})
            continue
        examined += 1
        removed_routes = sorted(base_sigs - head_sigs)
        if removed_routes:
            findings.append(_finding(
                ROUTE_CONTRACT_ID,
                f"FastAPI 路由端点 {owner} 路径或 HTTP 方法发生破坏性变更（丢失 {removed_routes}）。",
                _base_evidence(
                    path,
                    evidence_node,
                    impact_type="external_impact",
                    endpoint=owner,
                    removed_routes=[{"path": p, "method": m} for p, m in removed_routes],
                ),
                "external_impact",
            ))

    return findings, gaps, {"examined": examined, "gaps": gaps}


def _classify_blocking_call(call_node: dict[str, Any]) -> str | None:
    """Return blocking-call category name when ``call_node`` is in the sync blocking closed set."""
    details = call_node.get("details") if isinstance(call_node.get("details"), dict) else {}
    callee = str(details.get("callee") or call_node.get("name") or "").strip()
    direct = details.get("direct_callee_name")
    attr = details.get("attribute_callee_name")

    if direct == "open":
        return "builtin.open"
    if details.get("is_path_open"):
        return "pathlib.Path.open"
    if attr == "sleep" and (callee == "time.sleep" or callee.endswith(".time.sleep")):
        return "time.sleep"
    if attr in _REQUESTS_METHODS and (callee.startswith("requests.") or ".requests." in callee):
        return f"requests.{attr}"
    if direct == "urlopen" or (attr == "urlopen" and "urllib" in callee):
        return "urllib.request.urlopen"
    return None


def _collect_blocking_in_async_route(
    file_item: dict[str, Any],
    enabled: set[str],
) -> tuple[list[dict[str, Any]], list[dict[str, str]], dict[str, Any]]:
    if BLOCKING_ASYNC_ID not in enabled:
        return [], [], {}
    path = _path(file_item)
    if _is_test_file(file_item, path):
        return [], [], {"examined": 0, "gaps": []}

    has_fa = file_imports_fastapi(file_item, "head") or file_imports_fastapi(file_item, "base")
    head_funcs = collect_side_functions(file_item, "head")
    head_decs = module_file_decorators(file_item, "head")

    async_route_qnames: set[str] = set()
    sync_route_qnames: set[str] = set()
    gaps: list[dict[str, str]] = []
    examined = 0

    for qname, fn in head_funcs.items():
        routes, unsup = function_route_decorators(fn, head_decs, has_fastapi_import=has_fa)
        if unsup and not routes:
            gaps.append({"path": path, "node_id": str(fn.get("node_id") or ""), "reason": _REASON_DETAILS})
            continue
        if not routes:
            continue
        if fn.get("kind") == "async_function":
            async_route_qnames.add(qname)
            if _changed(fn):
                examined += 1
        else:
            sync_route_qnames.add(qname)
            if _changed(fn):
                examined += 1

    if not async_route_qnames:
        return [], gaps, {"examined": examined, "gaps": gaps}

    findings: list[dict[str, Any]] = []
    for call_node in _nodes(file_item, side="head", kind="call"):
        if not _changed(call_node):
            continue
        details = call_node.get("details") if isinstance(call_node.get("details"), dict) else {}
        if details.get("enclosing_function_kind") != "async_function":
            continue
        qname = str(call_node.get("qualified_name") or "")
        if qname not in async_route_qnames:
            continue
        if call_node.get("source_segment_truncated"):
            gaps.append({"path": path, "node_id": str(call_node.get("node_id") or ""), "reason": _REASON_DETAILS})
            continue
        blocking_kind = _classify_blocking_call(call_node)
        if blocking_kind is None:
            continue
        findings.append(_finding(
            BLOCKING_ASYNC_ID,
            f"FastAPI 异步路由 {qname} 内存在同步阻塞调用 {blocking_kind}，会阻塞事件循环导致并发吞吐骤降。",
            _base_evidence(
                path,
                call_node,
                impact_type="pr_intrinsic_risk",
                endpoint=qname,
                blocking_call=blocking_kind,
            ),
            "pr_intrinsic_risk",
        ))
    return findings, gaps, {"examined": examined, "gaps": gaps}


FASTAPI_ROUTE_COLLECTORS = {
    ROUTE_CONTRACT_ID: _collect_route_contract,
    BLOCKING_ASYNC_ID: _collect_blocking_in_async_route,
}
