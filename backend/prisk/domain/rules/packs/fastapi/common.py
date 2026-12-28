"""Shared FastAPI route, decorator, and Depends/Security AST helpers."""

from __future__ import annotations

import ast
import re
from typing import Any

from ...core.base import (
    expr_last_segment as _expr_last_segment,
    nodes_by_side as _nodes,
    parse_expr as _parse_expr,
)


ROUTE_HTTP_METHODS: frozenset[str] = frozenset({
    "get",
    "post",
    "put",
    "delete",
    "patch",
    "options",
    "head",
    "trace",
    "api_route",
    "websocket",
})

_ROUTER_RECEIVER_HINTS: frozenset[str] = frozenset({
    "app",
    "router",
    "api",
    "api_router",
    "sub_router",
    "routes",
    "endpoints",
    "v1",
    "v2",
})

_DEPENDENCY_WRAPPERS: frozenset[str] = frozenset({"Depends", "Security"})

_FRAMEWORK_INJECTED_TYPES: frozenset[str] = frozenset({
    "Request",
    "Response",
    "WebSocket",
    "BackgroundTasks",
    "HTTPConnection",
    "HTTPAuthorizationCredentials",
    "SecurityScopes",
})

_PARAM_MARKER_CALLS: frozenset[str] = frozenset({
    "Query",
    "Path",
    "Body",
    "Header",
    "Cookie",
    "Form",
    "File",
})

_AUTH_SINGLE_TOKENS: frozenset[str] = frozenset({
    "auth",
    "authn",
    "authz",
    "authenticate",
    "authenticated",
    "authorization",
    "authorize",
    "authorized",
    "permission",
    "permissions",
    "perm",
    "perms",
    "role",
    "roles",
    "scope",
    "scopes",
    "csrf",
    "token",
    "jwt",
    "oauth",
    "oauth2",
    "bearer",
    "apikey",
    "superuser",
    "admin",
    "staff",
    "login",
    "principal",
    "guard",
    "acl",
    "rbac",
    "signature",
})

_AUTH_TOKEN_PAIRS: frozenset[tuple[str, str]] = frozenset({
    ("current", "user"),
    ("active", "user"),
    ("verified", "user"),
    ("authenticated", "user"),
    ("api", "key"),
    ("auth", "session"),
    ("user", "session"),
    ("login", "session"),
    ("session", "user"),
    ("session", "auth"),
})

_REQUIRE_NON_AUTH_TARGETS: frozenset[str] = frozenset({
    "db",
    "database",
    "conn",
    "connection",
    "engine",
    "pool",
    "redis",
    "cache",
    "client",
    "http",
    "logger",
    "settings",
    "config",
    "pagination",
    "page",
    "limit",
    "offset",
})

_OPTIONAL_TOKENS: frozenset[str] = frozenset({"optional", "maybe", "nullable", "anonymous", "anon"})

_PRIMITIVE_PARAM_TYPES: frozenset[str] = frozenset({
    "str",
    "int",
    "float",
    "bool",
    "bytes",
    "None",
    "Any",
    "object",
    "list",
    "List",
    "dict",
    "Dict",
    "set",
    "Set",
    "tuple",
    "Tuple",
    "Sequence",
    "Mapping",
    "UUID",
    "UUID4",
    "Decimal",
    "date",
    "datetime",
    "time",
    "timedelta",
    "UploadFile",
    "EmailStr",
    "HttpUrl",
    "AnyUrl",
})

_CAMEL_RE = re.compile(r"[A-Z]?[a-z0-9]+|[A-Z]+(?=[A-Z][a-z]|\d|\b)")


def module_imports(file_item: dict[str, Any], side: str) -> set[str]:
    for node in _nodes(file_item, side=side, kind="module"):
        details = node.get("details")
        if isinstance(details, dict) and isinstance(details.get("imports"), list):
            return {str(item) for item in details["imports"] if isinstance(item, str)}
    return set()


def file_imports_fastapi(file_item: dict[str, Any], side: str) -> bool:
    for mod in module_imports(file_item, side):
        if mod == "fastapi" or mod.startswith("fastapi."):
            return True
    return False


def file_imports_fastapi_or_starlette(file_item: dict[str, Any], side: str) -> bool:
    for mod in module_imports(file_item, side):
        if mod in {"fastapi", "starlette"} or mod.startswith(("fastapi.", "starlette.")):
            return True
    return False


def is_annotated_dep_alias_candidate(param: dict[str, Any]) -> bool:
    """True when ``param`` has no default and a non-primitive PascalCase type annotation (possible imported Annotated Depends alias)."""
    if param.get("has_default"):
        return False
    ann = param.get("annotated_base") or param.get("annotation")
    if not isinstance(ann, str) or not ann.strip():
        return False
    ann_ast = _parse_expr(ann)
    if ann_ast is None:
        return False
    # Reject explicit Optional[...] or T | None unions (those denote nullable values, not strict aliases).
    if isinstance(ann_ast, ast.BinOp) and isinstance(ann_ast.op, ast.BitOr):
        return False
    if isinstance(ann_ast, ast.Subscript):
        head = _expr_last_segment(ann_ast.value)
        if head in {"Optional", "Union", "list", "List", "dict", "Dict", "set", "Set", "tuple", "Tuple"}:
            return False
        seg = head
    elif isinstance(ann_ast, (ast.Name, ast.Attribute)):
        seg = _expr_last_segment(ann_ast)
    else:
        return False
    if not seg or not seg[0].isupper() or seg in _PRIMITIVE_PARAM_TYPES:
        return False
    return True


def classify_auth_type_alias(param: dict[str, Any]) -> dict[str, Any]:
    """Classify a custom PascalCase annotation (e.g. ``CurrentUser``, ``auth.TiersWriteAuth``) for auth semantics."""
    ann = str(param.get("annotated_base") or param.get("annotation") or "").strip()
    tokens = split_identifier_tokens(ann)
    token_set = set(tokens)
    is_optional = bool(token_set & _OPTIONAL_TOKENS)
    if token_set & _AUTH_SINGLE_TOKENS:
        return {"is_auth": True, "is_optional": is_optional, "target": ann}
    for first, second in _AUTH_TOKEN_PAIRS:
        if first in token_set and second in token_set:
            return {"is_auth": True, "is_optional": is_optional, "target": ann}
    return {"is_auth": False, "is_optional": is_optional, "target": ann}


def module_file_decorators(file_item: dict[str, Any], side: str) -> dict[str, list[dict[str, Any]]]:
    """Return all decorator summaries in ``file_item`` grouped by owner qualified_name."""
    grouped: dict[str, list[dict[str, Any]]] = {}
    for node in _nodes(file_item, side=side, kind="module"):
        details = node.get("details")
        if not isinstance(details, dict):
            continue
        items = details.get("file_decorators")
        if not isinstance(items, list):
            continue
        for item in items:
            if isinstance(item, dict) and item.get("owner"):
                grouped.setdefault(str(item["owner"]), []).append(item)
    return grouped


def split_identifier_tokens(text: str | None) -> list[str]:
    if not isinstance(text, str) or not text.strip():
        return []
    tokens: list[str] = []
    for part in re.split(r"[^A-Za-z0-9]+", text):
        if not part:
            continue
        for sub in _CAMEL_RE.findall(part):
            tokens.append(sub.lower())
    return tokens


def parse_route_decorator(
    expression: str,
    *,
    has_fastapi_import: bool = False,
    truncated: bool = False,
) -> dict[str, Any]:
    """Classify a decorator expression as a FastAPI route decorator, non-route, or unsupported."""
    if truncated:
        return {"status": "unsupported"}
    expr = expression.strip().lstrip("@")
    if not expr:
        return {"status": "other"}
    tree = _parse_expr(expr)
    if tree is None:
        return {"status": "unsupported"}
    if not isinstance(tree, ast.Call) or not isinstance(tree.func, ast.Attribute):
        return {"status": "other"}
    method = tree.func.attr
    if method not in ROUTE_HTTP_METHODS:
        return {"status": "other"}

    receiver_seg = (_expr_last_segment(tree.func.value) or "").lower()
    receiver_looks_router = (
        receiver_seg in _ROUTER_RECEIVER_HINTS
        or receiver_seg.endswith("router")
        or receiver_seg.endswith("app")
        or receiver_seg.endswith("api")
    )

    path_node: ast.expr | None = None
    for kw in tree.keywords:
        if kw.arg == "path":
            path_node = kw.value
            break
    if path_node is None and tree.args and not isinstance(tree.args[0], ast.Starred):
        path_node = tree.args[0]

    path_is_str_literal = isinstance(path_node, ast.Constant) and isinstance(path_node.value, str)
    has_route_kw = any(
        kw.arg in {"response_model", "dependencies", "status_code", "tags", "methods", "path"}
        for kw in tree.keywords
    )
    if not (has_fastapi_import or receiver_looks_router or path_is_str_literal or has_route_kw):
        return {"status": "other"}

    has_star_args = any(isinstance(arg, ast.Starred) for arg in tree.args)
    has_star_kwargs = any(kw.arg is None for kw in tree.keywords)

    path_status = "missing"
    path_value: str | None = None
    if path_node is not None:
        if path_is_str_literal:
            path_status = "str"
            path_value = str(path_node.value)
        else:
            path_status = "dynamic"

    methods_status = "ok"
    methods_set: set[str] = set()
    if method == "api_route":
        methods_kw = next((kw.value for kw in tree.keywords if kw.arg == "methods"), None)
        if methods_kw is None:
            methods_set = {"GET"}
        elif isinstance(methods_kw, (ast.List, ast.Tuple, ast.Set)):
            for elem in methods_kw.elts:
                if isinstance(elem, ast.Constant) and isinstance(elem.value, str):
                    methods_set.add(elem.value.upper())
                else:
                    methods_status = "dynamic"
                    break
        else:
            methods_status = "dynamic"
    else:
        methods_set = {method.upper()}

    kw_map: dict[str, ast.expr] = {kw.arg: kw.value for kw in tree.keywords if kw.arg is not None}

    return {
        "status": "route",
        "method": method,
        "methods_status": methods_status,
        "methods": sorted(methods_set),
        "path_status": path_status,
        "path": path_value,
        "has_star_args": has_star_args,
        "has_star_kwargs": has_star_kwargs,
        "keywords": kw_map,
        "expression": expr,
    }


def extract_dependency_call(node: ast.AST | None) -> dict[str, Any] | None:
    """Parse ``Depends(target)`` or ``Security(target, scopes=...)`` into structured metadata."""
    if not isinstance(node, ast.Call):
        return None
    wrapper = _expr_last_segment(node.func)
    if wrapper not in _DEPENDENCY_WRAPPERS:
        return None
    if any(isinstance(arg, ast.Starred) for arg in node.args) or any(kw.arg is None for kw in node.keywords):
        return {"wrapper": wrapper, "status": "unsupported", "target": None, "target_expr": None}
    target_node: ast.expr | None = None
    if node.args:
        target_node = node.args[0]
    else:
        for kw in node.keywords:
            if kw.arg == "dependency":
                target_node = kw.value
                break
    if target_node is None:
        return {"wrapper": wrapper, "status": "implicit", "target": None, "target_expr": None}
    try:
        target_expr = ast.unparse(target_node)
    except Exception:
        return {"wrapper": wrapper, "status": "unsupported", "target": None, "target_expr": None}
    target_name = _extract_callable_target_name(target_node)
    return {
        "wrapper": wrapper,
        "status": "ok",
        "target": target_name or target_expr,
        "target_expr": target_expr,
    }


def _extract_callable_target_name(node: ast.expr) -> str | None:
    if isinstance(node, (ast.Name, ast.Attribute)):
        return _expr_last_segment(node)
    if isinstance(node, ast.Call):
        return _extract_callable_target_name(node.func)
    return None


def classify_auth_dependency(dep: dict[str, Any], *, param_name: str | None = None) -> dict[str, Any]:
    """Determine whether a parsed ``Depends``/``Security`` call is an auth/permission/CSRF guard."""
    wrapper = str(dep.get("wrapper") or "")
    target = str(dep.get("target") or "")
    target_expr = str(dep.get("target_expr") or "")
    tokens = split_identifier_tokens(target) + split_identifier_tokens(target_expr)
    token_set = set(tokens)
    param_tokens = set(split_identifier_tokens(param_name)) if param_name else set()

    is_optional = bool(token_set & _OPTIONAL_TOKENS)

    if wrapper == "Security":
        return {"is_auth": True, "is_optional": is_optional, "target": target or wrapper}

    if token_set & _AUTH_SINGLE_TOKENS:
        return {"is_auth": True, "is_optional": is_optional, "target": target}

    for first, second in _AUTH_TOKEN_PAIRS:
        if first in token_set and second in token_set:
            return {"is_auth": True, "is_optional": is_optional, "target": target}

    if "require" in token_set:
        other_tokens = token_set - {"require", "required", "get", "check", "validate", "verify", "dep", "dependency"}
        if other_tokens and not other_tokens.issubset(_REQUIRE_NON_AUTH_TARGETS):
            return {"is_auth": True, "is_optional": is_optional, "target": target}

    if "verify" in token_set or "validate" in token_set:
        if token_set & {"user", "access", "header", "cookie", "key", "origin", "referer", "signature"}:
            return {"is_auth": True, "is_optional": is_optional, "target": target}

    # Explicit parameter-name fallback only when target itself is implicit (e.g. `current_user: User = Depends()`).
    if dep.get("status") == "implicit" and param_tokens:
        if param_tokens & _AUTH_SINGLE_TOKENS or any(
            a in param_tokens and b in param_tokens for a, b in _AUTH_TOKEN_PAIRS
        ):
            return {"is_auth": True, "is_optional": bool(param_tokens & _OPTIONAL_TOKENS), "target": param_name or "Depends()"}

    return {"is_auth": False, "is_optional": is_optional, "target": target}


def extract_parameter_dependencies(param: dict[str, Any]) -> tuple[list[dict[str, Any]], bool]:
    """Return ``(deps, has_unsupported)`` extracted from a signature parameter dict."""
    deps: list[dict[str, Any]] = []
    unsupported = False

    default_expr = param.get("default_expr")
    if isinstance(default_expr, str) and default_expr.strip():
        default_ast = _parse_expr(default_expr)
        if default_ast is not None:
            dep = extract_dependency_call(default_ast)
            if dep is not None:
                if dep["status"] == "unsupported":
                    unsupported = True
                else:
                    deps.append(dep)

    for meta in param.get("annotated_metadata") or []:
        if not isinstance(meta, dict):
            continue
        expr = meta.get("expr")
        if not isinstance(expr, str) or not expr.strip():
            continue
        meta_ast = _parse_expr(expr)
        if meta_ast is None:
            continue
        dep = extract_dependency_call(meta_ast)
        if dep is not None:
            if dep["status"] == "unsupported":
                unsupported = True
            else:
                deps.append(dep)

    return deps, unsupported


def extract_decorator_dependencies(route_info: dict[str, Any]) -> tuple[list[dict[str, Any]], bool]:
    """Extract ``Depends(...)`` / ``Security(...)`` entries from ``dependencies=[...]`` kwarg."""
    kw_map = route_info.get("keywords") or {}
    if route_info.get("has_star_kwargs"):
        return [], True
    dep_node = kw_map.get("dependencies")
    if dep_node is None:
        return [], False
    return extract_dependency_list_ast(dep_node)


def extract_dependency_list_ast(dep_node: ast.AST | None) -> tuple[list[dict[str, Any]], bool]:
    """Parse a static list/tuple of ``Depends(...)`` / ``Security(...)`` calls."""
    if dep_node is None:
        return [], False
    if not isinstance(dep_node, (ast.List, ast.Tuple)):
        return [], True
    deps: list[dict[str, Any]] = []
    for elem in dep_node.elts:
        if isinstance(elem, ast.Starred):
            return [], True
        dep = extract_dependency_call(elem)
        if dep is None or dep.get("status") == "unsupported":
            return [], True
        deps.append(dep)
    return deps, False


def is_framework_injected_param(param: dict[str, Any]) -> bool:
    """True for non-API parameters injected by FastAPI (Request, Response, Depends, etc.)."""
    name = str(param.get("name") or "")
    if name in {"self", "cls"}:
        return True
    deps, _ = extract_parameter_dependencies(param)
    if deps:
        return True
    ann = param.get("annotated_base") or param.get("annotation")
    if isinstance(ann, str) and ann.strip():
        ann_ast = _parse_expr(ann)
        if ann_ast is not None:
            base_seg = _annotation_core_segment(ann_ast)
            if base_seg in _FRAMEWORK_INJECTED_TYPES:
                return True
    return False


def _annotation_core_segment(node: ast.AST) -> str | None:
    if isinstance(node, (ast.Name, ast.Attribute)):
        return _expr_last_segment(node)
    if isinstance(node, ast.Subscript):
        head = _expr_last_segment(node.value)
        if head == "Optional":
            return _annotation_core_segment(node.slice)
        return head
    if isinstance(node, ast.BinOp) and isinstance(node.op, ast.BitOr):
        left = _annotation_core_segment(node.left)
        if left and left != "None":
            return left
        return _annotation_core_segment(node.right)
    return None


def is_parameter_required(param: dict[str, Any]) -> bool:
    """Determine whether a FastAPI endpoint parameter is required."""
    kind = str(param.get("kind") or "")
    if kind in {"vararg", "kwarg"}:
        return False
    if not param.get("has_default"):
        # Check Annotated[T, Query(default=...)] metadata for explicit default.
        for meta in param.get("annotated_metadata") or []:
            if not isinstance(meta, dict):
                continue
            expr = meta.get("expr")
            if isinstance(expr, str):
                marker = _parse_param_marker_required(expr)
                if marker is not None:
                    return marker
        return True

    default_expr = param.get("default_expr")
    if isinstance(default_expr, str):
        marker = _parse_param_marker_required(default_expr)
        if marker is not None:
            return marker
    return False


def _parse_param_marker_required(expr: str) -> bool | None:
    tree = _parse_expr(expr)
    if not isinstance(tree, ast.Call):
        return None
    if _expr_last_segment(tree.func) not in _PARAM_MARKER_CALLS:
        return None
    for kw in tree.keywords:
        if kw.arg == "default_factory":
            return False
        if kw.arg == "default":
            if isinstance(kw.value, ast.Constant) and kw.value.value is Ellipsis:
                return True
            return False
    if tree.args:
        first = tree.args[0]
        if isinstance(first, ast.Constant) and first.value is Ellipsis:
            return True
        return False
    return True


def collect_side_functions(file_item: dict[str, Any], side: str) -> dict[str, dict[str, Any]]:
    """Collect function and async_function nodes indexed by qualified_name."""
    out: dict[str, dict[str, Any]] = {}
    for node in _nodes(file_item, side=side, kinds={"function", "async_function"}):
        qname = str(node.get("qualified_name") or node.get("name") or "")
        if qname:
            out[qname] = node
    return out


def function_route_decorators(
    func_node: dict[str, Any],
    file_decs_by_owner: dict[str, list[dict[str, Any]]],
    *,
    has_fastapi_import: bool,
) -> tuple[list[dict[str, Any]], bool]:
    """Return parsed FastAPI route decorators for ``func_node`` plus an unsupported flag."""
    qname = str(func_node.get("qualified_name") or func_node.get("name") or "")
    details = func_node.get("details") if isinstance(func_node.get("details"), dict) else {}
    raw_exprs: list[str] = []
    if isinstance(details.get("decorators"), list):
        raw_exprs = [str(e) for e in details["decorators"] if isinstance(e, str)]
    elif qname in file_decs_by_owner:
        raw_exprs = [str(item.get("expression") or "") for item in file_decs_by_owner[qname]]

    routes: list[dict[str, Any]] = []
    unsupported = False
    for expr in raw_exprs:
        parsed = parse_route_decorator(expr, has_fastapi_import=has_fastapi_import)
        if parsed["status"] == "route":
            routes.append(parsed)
        elif parsed["status"] == "unsupported":
            unsupported = True
    return routes, unsupported
