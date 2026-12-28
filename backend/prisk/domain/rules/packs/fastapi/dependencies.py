"""FastAPI dependency rules: endpoint auth dependency removal (+ GatekeeperHook) and router dependencies weakening."""

from __future__ import annotations

import ast
from typing import Any

from ...core.base import (
    REASON_DETAILS as _REASON_DETAILS,
    REASON_FRAMEWORK as _REASON_FRAMEWORK,
    base_evidence as _base_evidence,
    has_changed_lines as _changed,
    is_test_file as _is_test_file,
    make_finding as _finding,
    nodes_by_side as _nodes,
    parse_expr as _parse_expr,
    record_path as _path,
)
from .common import (
    classify_auth_dependency,
    classify_auth_type_alias,
    collect_side_functions,
    extract_decorator_dependencies,
    extract_dependency_list_ast,
    extract_parameter_dependencies,
    file_imports_fastapi,
    function_route_decorators,
    is_annotated_dep_alias_candidate,
    module_file_decorators,
    parse_route_decorator,
)


AUTH_DEP_REMOVED_ID = "auth.fastapi_auth_dependency_removed"
ROUTER_DEPS_WEAKENED_ID = "auth.fastapi_router_dependencies_weakened"


def _endpoint_auth_summary(
    func_node: dict[str, Any] | None,
    routes: list[dict[str, Any]],
) -> dict[str, Any]:
    strict_auth: list[dict[str, Any]] = []
    optional_auth: list[dict[str, Any]] = []
    param_auth_map: dict[str, dict[str, Any]] = {}
    unsupported = False

    for route in routes:
        dec_deps, dec_unsup = extract_decorator_dependencies(route)
        if dec_unsup:
            unsupported = True
        for dep in dec_deps:
            classified = classify_auth_dependency(dep)
            if classified["is_auth"]:
                entry = {"surface": "route_decorator", "target": classified["target"], "optional": classified["is_optional"]}
                (optional_auth if classified["is_optional"] else strict_auth).append(entry)

    if func_node is not None:
        sig = (func_node.get("details") or {}).get("signature") or {}
        for param in sig.get("parameters") or []:
            if not isinstance(param, dict):
                continue
            pname = str(param.get("name") or "")
            pdeps, punsup = extract_parameter_dependencies(param)
            if punsup:
                unsupported = True
            for dep in pdeps:
                classified = classify_auth_dependency(dep, param_name=pname)
                if classified["is_auth"]:
                    entry = {
                        "surface": "parameter",
                        "param_name": pname,
                        "target": classified["target"],
                        "optional": classified["is_optional"],
                    }
                    param_auth_map[pname] = entry
                    (optional_auth if classified["is_optional"] else strict_auth).append(entry)

    return {
        "strict": strict_auth,
        "optional": optional_auth,
        "param_auth": param_auth_map,
        "unsupported": unsupported,
    }


def _detect_auth_dep_removals_in_file(file_item: dict[str, Any]) -> tuple[list[dict[str, Any]], list[dict[str, str]], int]:
    """Core deterministic detector shared by the rule collector and GatekeeperHook."""
    path = _path(file_item)
    if _is_test_file(file_item, path):
        return [], [], 0

    base_has_fa = file_imports_fastapi(file_item, "base")
    head_has_fa = file_imports_fastapi(file_item, "head")
    has_fa = base_has_fa or head_has_fa

    base_funcs = collect_side_functions(file_item, "base")
    head_funcs = collect_side_functions(file_item, "head")
    base_decs_by_owner = module_file_decorators(file_item, "base")
    head_decs_by_owner = module_file_decorators(file_item, "head")

    hits: list[dict[str, Any]] = []
    gaps: list[dict[str, str]] = []
    examined = 0
    handled_owners: set[str] = set()

    # 1. Inspect modified functions present in both base and head.
    for qname in sorted(set(base_funcs) & set(head_funcs)):
        base_fn = base_funcs[qname]
        head_fn = head_funcs[qname]
        base_routes, base_unsup = function_route_decorators(base_fn, base_decs_by_owner, has_fastapi_import=has_fa)
        head_routes, head_unsup = function_route_decorators(head_fn, head_decs_by_owner, has_fastapi_import=has_fa)
        if not base_routes and not head_routes:
            if base_unsup or head_unsup:
                gaps.append({"path": path, "node_id": str(head_fn.get("node_id") or ""), "reason": _REASON_DETAILS})
            continue
        handled_owners.add(qname)
        if base_unsup or head_unsup:
            gaps.append({"path": path, "node_id": str(head_fn.get("node_id") or ""), "reason": _REASON_DETAILS})
            continue
        if not (_changed(head_fn) or _changed(base_fn)):
            continue

        base_summary = _endpoint_auth_summary(base_fn, base_routes)
        head_summary = _endpoint_auth_summary(head_fn, head_routes)
        if base_summary["unsupported"] or head_summary["unsupported"]:
            gaps.append({"path": path, "node_id": str(head_fn.get("node_id") or ""), "reason": _REASON_DETAILS})
            continue

        base_strict = list(base_summary["strict"])
        head_strict = list(head_summary["strict"])
        head_optional = list(head_summary["optional"])
        if not base_strict:
            examined += 1
            continue

        # Reconcile FastAPI Annotated type-alias refactoring (including renamed parameters such as
        # `backoffice_user=Depends(...)` -> `auth_subject: AdminUser` or `current_user: CurrentUser`).
        head_raw_params = {
            str(p.get("name") or ""): p
            for p in (((head_fn.get("details") or {}).get("signature") or {}).get("parameters") or [])
            if isinstance(p, dict) and p.get("name")
        }
        unresolved_alias = False
        reconciled_param_names: set[str] = set()
        for pname, head_param in head_raw_params.items():
            if pname in head_summary["param_auth"] or not is_annotated_dep_alias_candidate(head_param):
                continue
            alias_info = classify_auth_type_alias(head_param)
            if alias_info["is_auth"]:
                reconciled_param_names.add(pname)
                entry = {
                    "surface": "parameter_alias",
                    "param_name": pname,
                    "target": alias_info["target"],
                    "optional": alias_info["is_optional"],
                }
                if alias_info["is_optional"]:
                    head_optional.append(entry)
                else:
                    head_strict.append(entry)
        for pname, base_entry in base_summary["param_auth"].items():
            if base_entry["optional"] or pname in head_summary["param_auth"] or pname in reconciled_param_names:
                continue
            head_param = head_raw_params.get(pname)
            if head_param is not None and is_annotated_dep_alias_candidate(head_param):
                unresolved_alias = True

        if unresolved_alias and len(head_strict) < len(base_strict):
            gaps.append({"path": path, "node_id": str(head_fn.get("node_id") or ""), "reason": _REASON_FRAMEWORK})
            continue

        examined += 1
        downgraded_optional = (
            len(head_strict) < len(base_strict)
            and len(head_optional) > len(base_summary["optional"])
        )
        if len(head_strict) < len(base_strict):
            removed_targets = [item["target"] for item in base_strict]
            remaining_targets = [item["target"] for item in head_strict]
            kind = "downgraded_to_optional" if downgraded_optional else "removed"
            hits.append({
                "node": head_fn,
                "owner": qname,
                "kind": kind,
                "base_auth_deps": removed_targets,
                "head_auth_deps": remaining_targets,
            })

    # 2. Inspect pure newly-added route functions so valid new routes count as examined NotFound.
    for qname in sorted(set(head_funcs) - set(base_funcs)):
        head_fn = head_funcs[qname]
        head_routes, head_unsup = function_route_decorators(head_fn, head_decs_by_owner, has_fastapi_import=has_fa)
        if head_routes:
            handled_owners.add(qname)
            if head_unsup:
                gaps.append({"path": path, "node_id": str(head_fn.get("node_id") or ""), "reason": _REASON_DETAILS})
            else:
                head_summary = _endpoint_auth_summary(head_fn, head_routes)
                if head_summary["unsupported"]:
                    gaps.append({"path": path, "node_id": str(head_fn.get("node_id") or ""), "reason": _REASON_DETAILS})
                else:
                    examined += 1

    # 3. Inspect decorator-only edits (decorator line changed while `def` line was untouched).
    changed_dec_owners: dict[str, dict[str, Any]] = {}
    for dec_node in _nodes(file_item, side="head", kind="decorator"):
        if not _changed(dec_node):
            continue
        owner = str((dec_node.get("details") or {}).get("owner") or "")
        if owner and owner not in handled_owners:
            changed_dec_owners.setdefault(owner, dec_node)
    for dec_node in _nodes(file_item, side="base", kind="decorator"):
        if not _changed(dec_node):
            continue
        owner = str((dec_node.get("details") or {}).get("owner") or "")
        if owner and owner not in handled_owners:
            changed_dec_owners.setdefault(owner, dec_node)

    for owner, evidence_node in sorted(changed_dec_owners.items()):
        base_decs = base_decs_by_owner.get(owner) or []
        head_decs = head_decs_by_owner.get(owner) or []
        base_routes: list[dict[str, Any]] = []
        head_routes: list[dict[str, Any]] = []
        unsupported = False
        for item in base_decs:
            parsed = parse_route_decorator(str(item.get("expression") or ""), has_fastapi_import=has_fa)
            if parsed["status"] == "route":
                base_routes.append(parsed)
            elif parsed["status"] == "unsupported":
                unsupported = True
        for item in head_decs:
            parsed = parse_route_decorator(str(item.get("expression") or ""), has_fastapi_import=has_fa)
            if parsed["status"] == "route":
                head_routes.append(parsed)
            elif parsed["status"] == "unsupported":
                unsupported = True
        if not base_routes and not head_routes:
            if unsupported:
                gaps.append({"path": path, "node_id": str(evidence_node.get("node_id") or ""), "reason": _REASON_DETAILS})
            continue
        if unsupported:
            gaps.append({"path": path, "node_id": str(evidence_node.get("node_id") or ""), "reason": _REASON_DETAILS})
            continue
        if not head_routes:
            # Whole route endpoint deleted: tracked by route contract rule, not surviving auth-removal Gatekeeper.
            continue

        base_summary = _endpoint_auth_summary(None, base_routes)
        head_summary = _endpoint_auth_summary(None, head_routes)
        if base_summary["unsupported"] or head_summary["unsupported"]:
            gaps.append({"path": path, "node_id": str(evidence_node.get("node_id") or ""), "reason": _REASON_DETAILS})
            continue

        examined += 1
        if base_summary["strict"] and len(head_summary["strict"]) < len(base_summary["strict"]):
            hits.append({
                "node": evidence_node,
                "owner": owner,
                "kind": "decorator_dependency_removed",
                "base_auth_deps": [item["target"] for item in base_summary["strict"]],
                "head_auth_deps": [item["target"] for item in head_summary["strict"]],
            })

    return hits, gaps, examined


def _collect_auth_dep_removed(
    file_item: dict[str, Any],
    enabled: set[str],
) -> tuple[list[dict[str, Any]], list[dict[str, str]], dict[str, Any]]:
    if AUTH_DEP_REMOVED_ID not in enabled:
        return [], [], {}
    path = _path(file_item)
    hits, gaps, examined = _detect_auth_dep_removals_in_file(file_item)
    findings: list[dict[str, Any]] = []
    for item in hits:
        detail = "降级为可选鉴权依赖" if item["kind"] == "downgraded_to_optional" else "移除了鉴权/权限依赖"
        findings.append(_finding(
            AUTH_DEP_REMOVED_ID,
            f"FastAPI 端点 {item['owner']} {detail}（base={item['base_auth_deps']} → head={item['head_auth_deps']}）。此线索需人工复核路由组或中间件是否另有鉴权兜底。",
            _base_evidence(
                path,
                item["node"],
                impact_type="external_impact",
                endpoint=item["owner"],
                removal_kind=item["kind"],
                base_auth_deps=item["base_auth_deps"],
                head_auth_deps=item["head_auth_deps"],
            ),
            "external_impact",
        ))
    return findings, gaps, {"examined": examined, "gaps": gaps}


class FastapiAuthDependencyRemovedHook:
    """Structural GatekeeperHook for FastAPI endpoint auth dependency removal."""

    rule_id = AUTH_DEP_REMOVED_ID

    def detect(self, structure_or_report: dict[str, Any]) -> list[dict[str, str]]:
        out: list[dict[str, str]] = []
        for file_item in structure_or_report.get("files") or []:
            if not isinstance(file_item, dict):
                continue
            if file_item.get("parse_status", {}).get("head") == "failed":
                continue
            path = _path(file_item)
            hits, _, _ = _detect_auth_dep_removals_in_file(file_item)
            for item in hits:
                out.append({
                    "rule_id": self.rule_id,
                    "path": path,
                    "node_id": str(item["node"].get("node_id") or ""),
                    "operation": str(item["kind"]),
                })
        return out


def _extract_router_dep_calls(file_item: dict[str, Any], side: str) -> dict[str, list[dict[str, Any]]]:
    """Collect ``APIRouter(...)`` and ``include_router(...)`` calls with parsed dependency lists."""
    grouped: dict[str, list[dict[str, Any]]] = {}
    for node in _nodes(file_item, side=side, kind="call"):
        details = node.get("details") if isinstance(node.get("details"), dict) else {}
        last = details.get("attribute_callee_name") or details.get("direct_callee_name")
        if last not in {"APIRouter", "include_router"}:
            continue
        segment = str(node.get("source_segment") or "")
        truncated = bool(node.get("source_segment_truncated"))
        if truncated:
            key = f"{last}:{node.get('qualified_name') or '<module>'}"
            grouped.setdefault(key, []).append({"node": node, "callee": last, "status": "unsupported", "deps": []})
            continue
        tree = _parse_expr(segment)
        if not isinstance(tree, ast.Call):
            key = f"{last}:{node.get('qualified_name') or '<module>'}"
            grouped.setdefault(key, []).append({"node": node, "callee": last, "status": "unsupported", "deps": []})
            continue
        has_star_kwargs = any(kw.arg is None for kw in tree.keywords)
        dep_kw = next((kw.value for kw in tree.keywords if kw.arg == "dependencies"), None)

        # Build a stable pairing key (for include_router include target router expr; for APIRouter include scope/prefix).
        identity = str(node.get("qualified_name") or "<module>")
        if last == "include_router":
            router_arg = next((kw.value for kw in tree.keywords if kw.arg == "router"), None)
            if router_arg is None and tree.args and not isinstance(tree.args[0], ast.Starred):
                router_arg = tree.args[0]
            if router_arg is not None:
                try:
                    identity = f"{identity}:{ast.unparse(router_arg)}"
                except Exception:
                    pass
        else:
            prefix_arg = next((kw.value for kw in tree.keywords if kw.arg == "prefix"), None)
            if isinstance(prefix_arg, ast.Constant) and isinstance(prefix_arg.value, str):
                identity = f"{identity}:{prefix_arg.value}"

        key = f"{last}:{identity}"
        if has_star_kwargs:
            grouped.setdefault(key, []).append({"node": node, "callee": last, "status": "unsupported", "deps": []})
            continue
        if dep_kw is None:
            grouped.setdefault(key, []).append({"node": node, "callee": last, "status": "absent", "deps": []})
            continue
        deps, unsup = extract_dependency_list_ast(dep_kw)
        if unsup:
            grouped.setdefault(key, []).append({"node": node, "callee": last, "status": "unsupported", "deps": []})
            continue
        dep_targets = [str(d.get("target_expr") or d.get("target") or d.get("wrapper")) for d in deps]
        grouped.setdefault(key, []).append({"node": node, "callee": last, "status": "ok", "deps": dep_targets})
    return grouped


def _collect_router_deps_weakened(
    file_item: dict[str, Any],
    enabled: set[str],
) -> tuple[list[dict[str, Any]], list[dict[str, str]], dict[str, Any]]:
    if ROUTER_DEPS_WEAKENED_ID not in enabled:
        return [], [], {}
    path = _path(file_item)
    if _is_test_file(file_item, path):
        return [], [], {"examined": 0, "gaps": []}

    base_calls = _extract_router_dep_calls(file_item, "base")
    head_calls = _extract_router_dep_calls(file_item, "head")
    findings: list[dict[str, Any]] = []
    gaps: list[dict[str, str]] = []
    examined = 0

    for key in sorted(set(base_calls) | set(head_calls)):
        b_list = base_calls.get(key) or []
        h_list = head_calls.get(key) or []
        pairs = max(len(b_list), len(h_list))
        for idx in range(pairs):
            b_item = b_list[idx] if idx < len(b_list) else None
            h_item = h_list[idx] if idx < len(h_list) else None
            if h_item is None:
                # Pure-deletion case inside multiline APIRouter(...)/include_router(...) call (head_lines == []).
                if b_item is not None and b_item["status"] == "ok" and b_item["deps"]:
                    b_node = b_item["node"]
                    b_start = b_node.get("start_line")
                    b_changed = set(b_node.get("changed_lines") or [])
                    if isinstance(b_start, int) and b_start not in b_changed:
                        b_end = b_node.get("end_line") or b_start
                        deleted_dep_call = any(
                            _changed(c)
                            and (c.get("details") or {}).get("direct_callee_name") in {"Depends", "Security"}
                            and b_start <= int(c.get("start_line") or 0) <= int(b_end)
                            for c in _nodes(file_item, side="base", kind="call")
                        )
                        if deleted_dep_call:
                            examined += 1
                            findings.append(_finding(
                                ROUTER_DEPS_WEAKENED_ID,
                                f"{b_item['callee']} 的路由级 dependencies 被缩减或清空（base={b_item['deps']}），可能削弱该路由组下所有端点的统一守卫。",
                                _base_evidence(
                                    path,
                                    b_node,
                                    impact_type="external_impact",
                                    callee=b_item["callee"],
                                    base_dependencies=b_item["deps"],
                                    head_dependencies=[],
                                ),
                                "external_impact",
                            ))
                continue
            node = h_item["node"]
            if not _changed(node) and not (b_item and _changed(b_item["node"])):
                continue
            if h_item["status"] == "unsupported" or (b_item and b_item["status"] == "unsupported"):
                gaps.append({"path": path, "node_id": str(node.get("node_id") or ""), "reason": _REASON_DETAILS})
                continue
            examined += 1
            if b_item is None or not b_item["deps"]:
                continue
            base_deps = b_item["deps"]
            head_deps = h_item["deps"]
            if len(head_deps) < len(base_deps) or (set(base_deps) - set(head_deps) and not (set(head_deps) - set(base_deps))):
                findings.append(_finding(
                    ROUTER_DEPS_WEAKENED_ID,
                    f"{h_item['callee']} 的路由级 dependencies 被缩减或清空（base={base_deps} → head={head_deps}），可能削弱该路由组下所有端点的统一守卫。",
                    _base_evidence(
                        path,
                        node,
                        impact_type="external_impact",
                        callee=h_item["callee"],
                        base_dependencies=base_deps,
                        head_dependencies=head_deps,
                    ),
                    "external_impact",
                ))
    return findings, gaps, {"examined": examined, "gaps": gaps}


FASTAPI_DEPENDENCY_COLLECTORS = {
    AUTH_DEP_REMOVED_ID: _collect_auth_dep_removed,
    ROUTER_DEPS_WEAKENED_ID: _collect_router_deps_weakened,
}
