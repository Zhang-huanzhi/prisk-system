"""SQLAlchemy raw SQL rule: dynamic SQL interpolation vs static/ORM queries."""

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
from .common import file_imports_sqlalchemy, is_alembic_version_path


RAW_SQL_EXECUTION_ID = "data.sqlalchemy_raw_sql_execution"

_TEXT_QUALIFIED_PREFIXES: tuple[str, ...] = ("sa.text", "sqlalchemy.text", "sql.text")
_EXECUTE_METHODS: frozenset[str] = frozenset({"execute", "scalar", "scalars"})


def _is_string_constant(node: ast.AST | None) -> bool:
    return isinstance(node, ast.Constant) and isinstance(node.value, str)


def _contains_string_literal_or_fstring(node: ast.AST) -> bool:
    if _is_string_constant(node) or isinstance(node, ast.JoinedStr):
        return True
    if isinstance(node, ast.BinOp) and isinstance(node.op, (ast.Add, ast.Mod)):
        return _contains_string_literal_or_fstring(node.left) or _contains_string_literal_or_fstring(node.right)
    if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute):
        if node.func.attr in {"format", "join"} and _contains_string_literal_or_fstring(node.func.value):
            return True
    return False


def _classify_sql_arg(expr: ast.AST | None) -> tuple[str, str | None]:
    """Classify a SQL argument AST expression as ``('static' | 'dynamic' | 'opaque', construct_kind)``."""
    if expr is None:
        return "opaque", None
    if _is_string_constant(expr):
        return "static", "string_literal"
    if isinstance(expr, ast.JoinedStr):
        return "dynamic", "f_string"
    if isinstance(expr, ast.BinOp):
        if isinstance(expr.op, ast.Add):
            left_cls, _ = _classify_sql_arg(expr.left)
            right_cls, _ = _classify_sql_arg(expr.right)
            if left_cls == "static" and right_cls == "static":
                return "static", "constant_concat"
            return "dynamic", "string_concat"
        if isinstance(expr.op, ast.Mod):
            return "dynamic", "percent_format"
    if isinstance(expr, ast.Call) and isinstance(expr.func, ast.Attribute):
        if expr.func.attr == "format":
            return "dynamic", "str_format"
        if expr.func.attr == "join" and _is_string_constant(expr.func.value):
            return "dynamic", "str_join"
    return "opaque", None


def _is_text_call(node: ast.AST) -> bool:
    return isinstance(node, ast.Call) and _expr_last_segment(node.func) == "text"


def _call_has_unpacking(call: ast.Call) -> bool:
    return any(isinstance(arg, ast.Starred) for arg in call.args) or any(kw.arg is None for kw in call.keywords)


def _arg_or_kw(call: ast.Call, pos: int, kw_name: str) -> ast.AST | None:
    for kw in call.keywords:
        if kw.arg == kw_name:
            return kw.value
    if len(call.args) > pos:
        return call.args[pos]
    return None


def _text_bound_to_sqlalchemy(file_item: dict[str, Any], has_sa: bool) -> bool:
    """True when bare ``text(...)`` in ``head`` resolves to a SQLAlchemy import rather than another library (e.g. tagflow)."""
    if not has_sa:
        return False
    for mod in _nodes(file_item, side="head", kind="module"):
        details = mod.get("details")
        if not isinstance(details, dict):
            continue
        sym_map = details.get("imported_symbols")
        if not isinstance(sym_map, dict):
            return True  # Legacy snapshot without symbol map falls back to module-level import signal.
        bound = sym_map.get("text")
        if isinstance(bound, str):
            return bound == "sqlalchemy.text" or bound.startswith("sqlalchemy.")
        if any(str(v).startswith("sqlalchemy.") and str(v).endswith(".*") for v in sym_map.values()):
            return True
        return False
    return has_sa


def _collect_raw_sql_execution(
    file_item: dict[str, Any],
    enabled: set[str],
) -> tuple[list[dict[str, Any]], list[dict[str, str]], dict[str, Any]]:
    if RAW_SQL_EXECUTION_ID not in enabled:
        return [], [], {}
    path = _path(file_item)
    if _is_test_file(file_item, path) or is_alembic_version_path(path):
        return [], [], {"examined": 0, "gaps": []}

    has_sa = file_imports_sqlalchemy(file_item)
    has_sa_text = _text_bound_to_sqlalchemy(file_item, has_sa)
    findings: list[dict[str, Any]] = []
    gaps: list[dict[str, str]] = []
    examined = 0

    for node in _nodes(file_item, side="head", kind="call"):
        if not _changed(node):
            continue
        details = node.get("details") if isinstance(node.get("details"), dict) else {}
        callee = str(details.get("callee") or "").strip()
        direct = details.get("direct_callee_name")
        attr = details.get("attribute_callee_name")
        last = attr or direct
        node_id = str(node.get("node_id") or "")

        is_text_surface = last == "text" and (
            (direct == "text" and has_sa_text)
            or any(callee == prefix or callee.endswith(f".{prefix}") for prefix in _TEXT_QUALIFIED_PREFIXES)
            or (has_sa and attr == "text" and callee in {"sa.text", "sqlalchemy.text", "sql.text"})
        )
        is_driver_surface = last == "exec_driver_sql"
        is_exec_surface = last in _EXECUTE_METHODS and attr is not None

        if not (is_text_surface or is_driver_surface or is_exec_surface):
            continue

        truncated = bool(node.get("source_segment_truncated"))
        segment = str(node.get("source_segment") or "")
        if truncated:
            if is_text_surface or is_driver_surface or has_sa:
                gaps.append({"path": path, "node_id": node_id, "reason": _REASON_DETAILS})
            continue
        call = _parse_expr(segment)
        if not isinstance(call, ast.Call):
            if is_text_surface or is_driver_surface:
                gaps.append({"path": path, "node_id": node_id, "reason": _REASON_DETAILS})
            continue

        if is_text_surface or is_driver_surface:
            if _call_has_unpacking(call):
                gaps.append({"path": path, "node_id": node_id, "reason": _REASON_DETAILS})
                continue
            kw_name = "text" if is_text_surface else "statement"
            arg0 = _arg_or_kw(call, 0, kw_name)
            if arg0 is None:
                gaps.append({"path": path, "node_id": node_id, "reason": _REASON_DETAILS})
                continue
            cls_kind, construct = _classify_sql_arg(arg0)
            if cls_kind == "opaque":
                gaps.append({"path": path, "node_id": node_id, "reason": _REASON_DETAILS})
                continue
            examined += 1
            if cls_kind == "dynamic":
                findings.append(_finding(
                    RAW_SQL_EXECUTION_ID,
                    f"SQLAlchemy 原生 SQL 调用 {callee} 使用动态字符串构造（{construct}），存在 SQL 注入风险。",
                    _base_evidence(
                        path,
                        node,
                        impact_type="pr_intrinsic_risk",
                        callee=callee,
                        sql_construct=construct,
                    ),
                    "pr_intrinsic_risk",
                ))
            continue

        # Surface 3: session/conn.execute(...) / scalar(...) / scalars(...)
        if _call_has_unpacking(call):
            if has_sa:
                gaps.append({"path": path, "node_id": node_id, "reason": _REASON_DETAILS})
            continue
        arg0 = _arg_or_kw(call, 0, "statement")
        if arg0 is None or _is_text_call(arg0):
            # Wrapped text(...) is handled on its own call node to prevent duplicate findings.
            if has_sa:
                examined += 1
            continue
        if _contains_string_literal_or_fstring(arg0):
            cls_kind, construct = _classify_sql_arg(arg0)
            examined += 1
            if cls_kind == "dynamic":
                findings.append(_finding(
                    RAW_SQL_EXECUTION_ID,
                    f"SQLAlchemy 执行调用 {callee} 直接传入动态拼接 SQL 字符串（{construct}），存在 SQL 注入风险。",
                    _base_evidence(
                        path,
                        node,
                        impact_type="pr_intrinsic_risk",
                        callee=callee,
                        sql_construct=construct,
                    ),
                    "pr_intrinsic_risk",
                ))
        elif has_sa:
            # Standard SQLAlchemy 2.0 ORM query (e.g. session.execute(select(User)) or session.execute(stmt))
            examined += 1

    return findings, gaps, {"examined": examined, "gaps": gaps}


SQLALCHEMY_QUERY_COLLECTORS = {
    RAW_SQL_EXECUTION_ID: _collect_raw_sql_execution,
}
