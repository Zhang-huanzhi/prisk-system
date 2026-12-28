"""Alembic migration rules and destructive-migration GatekeeperHook."""

from __future__ import annotations

import ast
import re
from typing import Any

from ...core.base import (
    REASON_DETAILS as _REASON_DETAILS,
    REASON_FRAMEWORK as _REASON_FRAMEWORK,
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


DESTRUCTIVE_RULE_ID = "data.alembic_destructive_migration"
IRREVERSIBLE_RULE_ID = "data.alembic_irreversible_migration"
NON_NULL_RULE_ID = "data.alembic_non_null_constraint_tightened"
RAW_SQL_OR_UNIQUE_RULE_ID = "data.alembic_raw_sql_or_unique_lock"

_ALEMBIC_MIGRATION_PATH_RE = re.compile(
    r"(?:^|/)(?:[a-z0-9_]+_)?(?:alembic|migrations|revisions)(?:/[^/]+)?/versions/[^/]+\.py$",
    re.I,
)

_DESTRUCTIVE_OPS: frozenset[str] = frozenset({"drop_table", "drop_column"})
_ALL_TRACKED_ALEMBIC_OPS: frozenset[str] = frozenset({
    "create_table",
    "drop_table",
    "add_column",
    "drop_column",
    "alter_column",
    "create_index",
    "drop_index",
    "create_unique_constraint",
    "create_foreign_key",
    "create_check_constraint",
    "create_primary_key",
    "drop_constraint",
    "rename_table",
    "execute",
    "bulk_insert",
    "batch_alter_table",
})


def is_alembic_migration_path(path: str) -> bool:
    """Match Alembic revision scripts under ``alembic/versions/`` or ``migrations/versions/``."""
    norm = path.replace("\\", "/")
    filename = norm.rsplit("/", 1)[-1].lower()
    if filename in {"__init__.py", "env.py"}:
        return False
    return bool(_ALEMBIC_MIGRATION_PATH_RE.search(norm))


def _file_imports_alembic(file_item: dict[str, Any], side: str | None = None) -> bool:
    sides = (side,) if side is not None else ("head", "base")
    for s in sides:
        for mod in _nodes(file_item, side=s, kind="module"):
            details = mod.get("details")
            if not isinstance(details, dict):
                continue
            for imp in details.get("imports") or []:
                text = str(imp).strip()
                if text == "alembic" or text.startswith("alembic."):
                    return True
    return False


def _is_upgrade_scope(node: dict[str, Any]) -> bool:
    qname = str(node.get("qualified_name") or "")
    return qname == "upgrade" or qname.startswith("upgrade.")


def _call_has_unpacking(call: ast.Call) -> bool:
    return any(isinstance(arg, ast.Starred) for arg in call.args) or any(kw.arg is None for kw in call.keywords)


def _kw_or_pos(call: ast.Call, pos: int, kw_name: str) -> ast.AST | None:
    for kw in call.keywords:
        if kw.arg == kw_name:
            return kw.value
    if len(call.args) > pos and not isinstance(call.args[pos], ast.Starred):
        return call.args[pos]
    return None


def _kw_only(call: ast.Call, kw_name: str) -> tuple[bool, ast.AST | None]:
    for kw in call.keywords:
        if kw.arg == kw_name:
            return True, kw.value
    return False, None


def _const_str(node: ast.AST | None) -> str | None:
    if isinstance(node, ast.Constant) and isinstance(node.value, str):
        return node.value
    return None


def _parse_bool_kw(call: ast.Call, kw_name: str, *, default: bool | None) -> str:
    present, val = _kw_only(call, kw_name)
    if not present:
        if default is None:
            return "absent"
        return "true" if default else "false"
    if isinstance(val, ast.Constant) and isinstance(val.value, bool):
        return "true" if val.value else "false"
    return "unsupported"


def _parse_with_header(segment: str) -> ast.With | None:
    tree = _parse_module(segment)
    if tree is not None and tree.body and isinstance(tree.body[0], ast.With):
        return tree.body[0]
    # Handle truncated multiline `with` block by parsing only its header line.
    lines = [line for line in segment.splitlines() if line.strip()]
    if not lines:
        return None
    header = lines[0].rstrip()
    if not header.endswith(":"):
        return None
    tree = _parse_module(f"{header}\n    pass\n")
    if tree is not None and tree.body and isinstance(tree.body[0], ast.With):
        return tree.body[0]
    return None


def _batch_alter_contexts(file_item: dict[str, Any]) -> list[dict[str, Any]]:
    """Collect ``with op.batch_alter_table(table) as alias:`` spans inside ``upgrade()``."""
    contexts: list[dict[str, Any]] = []
    for node in _nodes(file_item, side="head", kind="control_flow"):
        details = node.get("details") if isinstance(node.get("details"), dict) else {}
        if details.get("control_kind") != "with" or not _is_upgrade_scope(node):
            continue
        seg = node.get("source_segment")
        if not isinstance(seg, str) or "batch_alter_table" not in seg:
            continue
        with_stmt = _parse_with_header(seg)
        if with_stmt is None:
            continue
        for item in with_stmt.items:
            ctx = item.context_expr
            if not isinstance(ctx, ast.Call) or _expr_last_segment(ctx.func) != "batch_alter_table":
                continue
            alias = item.optional_vars.id if isinstance(item.optional_vars, ast.Name) else None
            if not alias:
                continue
            table_node = _kw_or_pos(ctx, 0, "table_name")
            table_name = _const_str(table_node)
            contexts.append({
                "alias": alias,
                "table_name": table_name,
                "table_dynamic": table_node is not None and table_name is None,
                "start_line": int(node.get("start_line") or 0),
                "end_line": int(node.get("end_line") or 0),
            })
    return contexts


def _matching_batch_context(node: dict[str, Any], receiver: str, contexts: list[dict[str, Any]]) -> dict[str, Any] | None:
    line = int(node.get("start_line") or 0)
    for ctx in contexts:
        if ctx["alias"] == receiver and ctx["start_line"] <= line <= ctx["end_line"]:
            return ctx
    return None


def _call_receiver_and_method(node: dict[str, Any]) -> tuple[str | None, str | None]:
    details = node.get("details") if isinstance(node.get("details"), dict) else {}
    callee = str(details.get("callee") or "").strip()
    attr = details.get("attribute_callee_name")
    if not isinstance(attr, str) or not attr:
        return None, None
    if "." not in callee:
        return None, attr
    receiver = callee.rsplit(".", 1)[0].strip()
    return receiver, attr


def _is_op_receiver(receiver: str | None) -> bool:
    if not receiver:
        return False
    return receiver == "op" or receiver.endswith(".op")


def _is_bind_execute_receiver(receiver: str | None) -> bool:
    if not receiver:
        return False
    compact = receiver.replace(" ", "")
    return compact in {"op.get_bind()", "alembic.op.get_bind()"} or compact.endswith(".op.get_bind()")


def _created_tables_in_upgrade(file_item: dict[str, Any]) -> set[str]:
    """Collect table names created by ``op.create_table(...)`` inside ``upgrade()``."""
    created: set[str] = set()
    for node in _nodes(file_item, side="head", kind="call"):
        if not _is_upgrade_scope(node):
            continue
        receiver, method = _call_receiver_and_method(node)
        if method != "create_table" or not _is_op_receiver(receiver):
            continue
        call = _parse_expr(str(node.get("source_segment") or ""))
        if isinstance(call, ast.Call):
            tbl = _const_str(_kw_or_pos(call, 0, "table_name"))
            if tbl:
                created.add(tbl)
    # Also scan untruncated `upgrade` function AST if available.
    for fn in _nodes(file_item, side="head", kind="function"):
        if fn.get("qualified_name") != "upgrade" or fn.get("source_segment_truncated"):
            continue
        tree = _parse_module(fn.get("source_segment") if isinstance(fn.get("source_segment"), str) else None)
        if tree is None:
            continue
        for sub in ast.walk(tree):
            if isinstance(sub, ast.Call) and _expr_last_segment(sub.func) == "create_table":
                tbl = _const_str(_kw_or_pos(sub, 0, "table_name"))
                if tbl:
                    created.add(tbl)
    return created


def _detect_destructive_in_file(
    file_item: dict[str, Any],
) -> tuple[list[dict[str, Any]], list[dict[str, str]], int]:
    """Shared deterministic detector for destructive Alembic operations in ``upgrade()``."""
    path = _path(file_item)
    if _is_test_file(file_item, path):
        return [], [], 0

    in_migrations = is_alembic_migration_path(path)
    has_alembic = _file_imports_alembic(file_item)
    batch_contexts = _batch_alter_contexts(file_item) if in_migrations else []

    hits: list[dict[str, Any]] = []
    gaps: list[dict[str, str]] = []
    examined = 0

    for node in _nodes(file_item, side="head", kind="call"):
        if not _changed(node):
            continue
        node_id = str(node.get("node_id") or "")
        receiver, method = _call_receiver_and_method(node)
        if method is None:
            continue

        if not in_migrations:
            if method in _DESTRUCTIVE_OPS and (_is_op_receiver(receiver) or has_alembic):
                gaps.append({"path": path, "node_id": node_id, "reason": _REASON_FRAMEWORK})
            continue

        # Inside an Alembic migration file: ONLY inspect upgrade() scope (never downgrade()).
        if not _is_upgrade_scope(node):
            continue

        is_op = _is_op_receiver(receiver)
        batch_ctx = _matching_batch_context(node, receiver or "", batch_contexts) if receiver else None
        if not is_op and batch_ctx is None:
            continue

        if node.get("source_segment_truncated") and method in _DESTRUCTIVE_OPS:
            gaps.append({"path": path, "node_id": node_id, "reason": _REASON_DETAILS})
            continue

        if method in _DESTRUCTIVE_OPS:
            if batch_ctx is not None and method == "drop_table":
                continue
            examined += 1
            hits.append({
                "node": node,
                "operation": method,
                "via_batch": batch_ctx is not None,
                "table_name": batch_ctx["table_name"] if batch_ctx is not None else None,
            })
        elif method in _ALL_TRACKED_ALEMBIC_OPS:
            examined += 1

    return hits, gaps, examined


def _collect_destructive(
    file_item: dict[str, Any],
    enabled: set[str],
) -> tuple[list[dict[str, Any]], list[dict[str, str]], dict[str, Any]]:
    if DESTRUCTIVE_RULE_ID not in enabled:
        return [], [], {}
    path = _path(file_item)
    hits, gaps, examined = _detect_destructive_in_file(file_item)
    findings: list[dict[str, Any]] = []
    for item in hits:
        op_name = item["operation"]
        via = "batch_alter_table" if item["via_batch"] else "op"
        findings.append(_finding(
            DESTRUCTIVE_RULE_ID,
            f"Alembic 迁移 upgrade() 包含破坏性操作 {via}.{op_name}，上线后可能导致数据不可逆丢失或旧版本服务查询失败。",
            _base_evidence(
                path,
                item["node"],
                impact_type="external_impact",
                operation_name=op_name,
                via_batch=item["via_batch"],
            ),
            "external_impact",
        ))
    return findings, gaps, {"examined": examined, "gaps": gaps}


class AlembicDestructiveMigrationHook:
    """Structural GatekeeperHook for Alembic ``op.drop_table`` / ``op.drop_column`` in ``upgrade()``."""

    rule_id = DESTRUCTIVE_RULE_ID

    def detect(self, structure_or_report: dict[str, Any]) -> list[dict[str, str]]:
        out: list[dict[str, str]] = []
        for file_item in structure_or_report.get("files") or []:
            if not isinstance(file_item, dict):
                continue
            if file_item.get("parse_status", {}).get("head") == "failed":
                continue
            path = _path(file_item)
            hits, _, _ = _detect_destructive_in_file(file_item)
            for item in hits:
                out.append({
                    "rule_id": self.rule_id,
                    "path": path,
                    "node_id": str(item["node"].get("node_id") or ""),
                    "operation": str(item["operation"]),
                })
        return out


def _function_body_kind_fallback(fn_node: dict[str, Any]) -> str | None:
    details = fn_node.get("details") if isinstance(fn_node.get("details"), dict) else {}
    recorded = details.get("body_kind")
    if isinstance(recorded, str) and recorded in {"pass_only", "not_implemented", "statements"}:
        return recorded
    if fn_node.get("source_segment_truncated"):
        return None
    tree = _parse_module(fn_node.get("source_segment") if isinstance(fn_node.get("source_segment"), str) else None)
    if tree is None or not tree.body or not isinstance(tree.body[0], (ast.FunctionDef, ast.AsyncFunctionDef)):
        return None
    stmts = list(tree.body[0].body)
    if (
        stmts
        and isinstance(stmts[0], ast.Expr)
        and isinstance(stmts[0].value, ast.Constant)
        and isinstance(stmts[0].value.value, str)
    ):
        stmts = stmts[1:]
    if not stmts:
        return "pass_only"
    if all(
        isinstance(s, ast.Pass)
        or (isinstance(s, ast.Expr) and isinstance(s.value, ast.Constant) and s.value.value is Ellipsis)
        or (isinstance(s, ast.Return) and (s.value is None or (isinstance(s.value, ast.Constant) and s.value.value is None)))
        for s in stmts
    ):
        return "pass_only"
    if len(stmts) == 1 and isinstance(stmts[0], ast.Raise) and stmts[0].exc is not None:
        exc = stmts[0].exc
        exc_name = _expr_last_segment(exc.func) if isinstance(exc, ast.Call) else _expr_last_segment(exc)
        if exc_name == "NotImplementedError":
            return "not_implemented"
    return "statements"


def _module_function_names(file_item: dict[str, Any]) -> set[str] | None:
    for mod in _nodes(file_item, side="head", kind="module"):
        details = mod.get("details") if isinstance(mod.get("details"), dict) else {}
        names = details.get("function_names")
        if isinstance(names, list):
            return {str(n) for n in names if isinstance(n, str)}
    return None


def _collect_irreversible(
    file_item: dict[str, Any],
    enabled: set[str],
) -> tuple[list[dict[str, Any]], list[dict[str, str]], dict[str, Any]]:
    if IRREVERSIBLE_RULE_ID not in enabled:
        return [], [], {}
    path = _path(file_item)
    if _is_test_file(file_item, path):
        return [], [], {"examined": 0, "gaps": []}

    in_migrations = is_alembic_migration_path(path)
    has_alembic = _file_imports_alembic(file_item)
    funcs = {
        str(fn.get("qualified_name") or fn.get("name") or ""): fn
        for fn in _nodes(file_item, side="head", kinds={"function", "async_function"})
    }
    upgrade_fn = funcs.get("upgrade")
    downgrade_fn = funcs.get("downgrade")

    findings: list[dict[str, Any]] = []
    gaps: list[dict[str, str]] = []
    examined = 0

    if not in_migrations:
        if has_alembic and downgrade_fn is not None and _changed(downgrade_fn):
            gaps.append({"path": path, "node_id": str(downgrade_fn.get("node_id") or ""), "reason": _REASON_FRAMEWORK})
        return findings, gaps, {"examined": examined, "gaps": gaps}

    # Check if this is an empty Alembic merge revision (both upgrade and downgrade are pass_only).
    upgrade_kind = _function_body_kind_fallback(upgrade_fn) if upgrade_fn is not None else None

    if downgrade_fn is not None and _changed(downgrade_fn):
        downgrade_kind = _function_body_kind_fallback(downgrade_fn)
        if downgrade_kind is None:
            gaps.append({"path": path, "node_id": str(downgrade_fn.get("node_id") or ""), "reason": _REASON_DETAILS})
            return findings, gaps, {"examined": examined, "gaps": gaps}
        examined += 1
        if downgrade_kind == "pass_only" and upgrade_kind == "pass_only":
            # Empty Alembic merge revision (no schema operations in either direction).
            return findings, gaps, {"examined": examined, "gaps": gaps}
        if downgrade_kind in {"pass_only", "not_implemented"}:
            reason_desc = "仅抛出 NotImplementedError" if downgrade_kind == "not_implemented" else "函数体为空/pass"
            findings.append(_finding(
                IRREVERSIBLE_RULE_ID,
                f"Alembic 迁移 downgrade() {reason_desc}，发布异常时无法通过标准降级脚本安全回滚。",
                _base_evidence(
                    path,
                    downgrade_fn,
                    impact_type="external_impact",
                    downgrade_body_kind=downgrade_kind,
                ),
                "external_impact",
            ))
        return findings, gaps, {"examined": examined, "gaps": gaps}

    # If upgrade() was added/changed and the migration file omits downgrade() altogether:
    if upgrade_fn is not None and _changed(upgrade_fn):
        mod_fns = _module_function_names(file_item)
        if mod_fns is not None and "downgrade" not in mod_fns:
            if upgrade_kind == "pass_only":
                examined += 1
            else:
                examined += 1
                findings.append(_finding(
                    IRREVERSIBLE_RULE_ID,
                    "Alembic 迁移定义了 upgrade() 但缺少 downgrade() 函数，无法执行标准回滚。",
                    _base_evidence(
                        path,
                        upgrade_fn,
                        impact_type="external_impact",
                        downgrade_body_kind="missing",
                    ),
                    "external_impact",
                ))
        else:
            examined += 1

    return findings, gaps, {"examined": examined, "gaps": gaps}


def _inspect_column_call_non_null(col_call: ast.Call) -> dict[str, Any]:
    if _call_has_unpacking(col_call):
        return {"status": "unsupported"}
    nullable = _parse_bool_kw(col_call, "nullable", default=True)
    primary_key = _parse_bool_kw(col_call, "primary_key", default=False)
    if nullable == "unsupported" or primary_key == "unsupported":
        return {"status": "unsupported"}
    sd_present, sd_val = _kw_only(col_call, "server_default")
    has_sd = sd_present and not (isinstance(sd_val, ast.Constant) and sd_val.value is None)
    return {
        "status": "ok",
        "nullable": nullable,
        "primary_key": primary_key,
        "has_server_default": has_sd,
    }


def _collect_non_null_tightened(
    file_item: dict[str, Any],
    enabled: set[str],
) -> tuple[list[dict[str, Any]], list[dict[str, str]], dict[str, Any]]:
    if NON_NULL_RULE_ID not in enabled:
        return [], [], {}
    path = _path(file_item)
    if _is_test_file(file_item, path):
        return [], [], {"examined": 0, "gaps": []}

    in_migrations = is_alembic_migration_path(path)
    has_alembic = _file_imports_alembic(file_item)
    batch_contexts = _batch_alter_contexts(file_item) if in_migrations else []
    created_tables = _created_tables_in_upgrade(file_item) if in_migrations else set()

    findings: list[dict[str, Any]] = []
    gaps: list[dict[str, str]] = []
    examined = 0

    for node in _nodes(file_item, side="head", kind="call"):
        if not _changed(node):
            continue
        node_id = str(node.get("node_id") or "")
        receiver, method = _call_receiver_and_method(node)
        if method is None:
            continue

        if not in_migrations:
            if method in {"alter_column", "add_column"} and (_is_op_receiver(receiver) or has_alembic):
                gaps.append({"path": path, "node_id": node_id, "reason": _REASON_FRAMEWORK})
            continue

        if not _is_upgrade_scope(node):
            continue

        is_op = _is_op_receiver(receiver)
        batch_ctx = _matching_batch_context(node, receiver or "", batch_contexts) if receiver else None
        if not is_op and batch_ctx is None:
            continue

        if method == "create_table":
            examined += 1
            continue
        if method not in {"alter_column", "add_column"}:
            continue

        if node.get("source_segment_truncated"):
            gaps.append({"path": path, "node_id": node_id, "reason": _REASON_DETAILS})
            continue
        call = _parse_expr(str(node.get("source_segment") or ""))
        if not isinstance(call, ast.Call) or _call_has_unpacking(call):
            gaps.append({"path": path, "node_id": node_id, "reason": _REASON_DETAILS})
            continue

        if batch_ctx is not None:
            table_name = batch_ctx["table_name"]
            table_dynamic = batch_ctx["table_dynamic"]
        else:
            tbl_node = _kw_or_pos(call, 0, "table_name")
            table_name = _const_str(tbl_node)
            table_dynamic = tbl_node is not None and table_name is None

        if table_name and table_name in created_tables:
            examined += 1
            continue
        if table_dynamic and created_tables:
            gaps.append({"path": path, "node_id": node_id, "reason": _REASON_DETAILS})
            continue

        if method == "alter_column":
            nullable = _parse_bool_kw(call, "nullable", default=None)
            existing_nullable = _parse_bool_kw(call, "existing_nullable", default=None)
            if nullable == "unsupported" or existing_nullable == "unsupported":
                gaps.append({"path": path, "node_id": node_id, "reason": _REASON_DETAILS})
                continue
            sd_present, sd_val = _kw_only(call, "server_default")
            has_sd = sd_present and not (isinstance(sd_val, ast.Constant) and sd_val.value is None)
            examined += 1
            if nullable == "false" and existing_nullable != "false" and not has_sd:
                findings.append(_finding(
                    NON_NULL_RULE_ID,
                    "Alembic 迁移 alter_column 将列收紧为 nullable=False 且未设置 server_default，存量 NULL 行会导致迁移失败。",
                    _base_evidence(
                        path,
                        node,
                        impact_type="external_impact",
                        operation_name="alter_column",
                        table_name=table_name,
                        via_batch=batch_ctx is not None,
                    ),
                    "external_impact",
                ))
            continue

        # method == "add_column"
        col_node = _kw_or_pos(call, 0, "column") if batch_ctx is not None else _kw_or_pos(call, 1, "column")
        if not isinstance(col_node, ast.Call) or _expr_last_segment(col_node.func) != "Column":
            gaps.append({"path": path, "node_id": node_id, "reason": _REASON_DETAILS})
            continue
        col_info = _inspect_column_call_non_null(col_node)
        if col_info["status"] != "ok":
            gaps.append({"path": path, "node_id": node_id, "reason": _REASON_DETAILS})
            continue
        examined += 1
        if col_info["nullable"] == "false" and col_info["primary_key"] != "true" and not col_info["has_server_default"]:
            findings.append(_finding(
                NON_NULL_RULE_ID,
                "Alembic 迁移 add_column 对已有表新增 nullable=False 列且未设置 server_default，存量数据行会导致迁移失败。",
                _base_evidence(
                    path,
                    node,
                    impact_type="external_impact",
                    operation_name="add_column",
                    table_name=table_name,
                    via_batch=batch_ctx is not None,
                ),
                "external_impact",
            ))

    return findings, gaps, {"examined": examined, "gaps": gaps}


def _collect_raw_sql_or_unique_lock(
    file_item: dict[str, Any],
    enabled: set[str],
) -> tuple[list[dict[str, Any]], list[dict[str, str]], dict[str, Any]]:
    if RAW_SQL_OR_UNIQUE_RULE_ID not in enabled:
        return [], [], {}
    path = _path(file_item)
    if _is_test_file(file_item, path):
        return [], [], {"examined": 0, "gaps": []}

    in_migrations = is_alembic_migration_path(path)
    has_alembic = _file_imports_alembic(file_item)
    batch_contexts = _batch_alter_contexts(file_item) if in_migrations else []
    created_tables = _created_tables_in_upgrade(file_item) if in_migrations else set()

    findings: list[dict[str, Any]] = []
    gaps: list[dict[str, str]] = []
    examined = 0

    for node in _nodes(file_item, side="head", kind="call"):
        if not _changed(node):
            continue
        node_id = str(node.get("node_id") or "")
        receiver, method = _call_receiver_and_method(node)
        if method is None:
            continue

        is_op = _is_op_receiver(receiver)
        is_bind_exec = method == "execute" and _is_bind_execute_receiver(receiver)
        batch_ctx = _matching_batch_context(node, receiver or "", batch_contexts) if (in_migrations and receiver) else None

        if not in_migrations:
            if method in {"execute", "create_unique_constraint", "create_index"} and (
                is_op or is_bind_exec or (has_alembic and method != "execute")
            ):
                gaps.append({"path": path, "node_id": node_id, "reason": _REASON_FRAMEWORK})
            continue

        if not _is_upgrade_scope(node):
            continue

        if not (is_op or is_bind_exec or batch_ctx is not None):
            continue

        if method == "create_table":
            examined += 1
            continue

        if method == "execute":
            examined += 1
            findings.append(_finding(
                RAW_SQL_OR_UNIQUE_RULE_ID,
                "Alembic 迁移 upgrade() 执行原生 SQL（op.execute），绕过类型化迁移原语且可能带来锁表、数据变更与回滚风险。",
                _base_evidence(
                    path,
                    node,
                    impact_type="external_impact",
                    operation_name="execute",
                    risk_kind="raw_sql",
                ),
                "external_impact",
            ))
            continue

        if method not in {"create_unique_constraint", "create_index"}:
            continue

        if node.get("source_segment_truncated"):
            gaps.append({"path": path, "node_id": node_id, "reason": _REASON_DETAILS})
            continue
        call = _parse_expr(str(node.get("source_segment") or ""))
        if not isinstance(call, ast.Call) or _call_has_unpacking(call):
            gaps.append({"path": path, "node_id": node_id, "reason": _REASON_DETAILS})
            continue

        if batch_ctx is not None:
            table_name = batch_ctx["table_name"]
            table_dynamic = batch_ctx["table_dynamic"]
        else:
            tbl_kw = "table_name"
            tbl_node = _kw_or_pos(call, 1, tbl_kw)
            table_name = _const_str(tbl_node)
            table_dynamic = tbl_node is not None and table_name is None

        if method == "create_unique_constraint":
            if table_name and table_name in created_tables:
                examined += 1
                continue
            if table_dynamic and created_tables:
                gaps.append({"path": path, "node_id": node_id, "reason": _REASON_DETAILS})
                continue
            examined += 1
            findings.append(_finding(
                RAW_SQL_OR_UNIQUE_RULE_ID,
                "Alembic 迁移对已有表执行 create_unique_constraint，存在历史重复数据导致迁移失败及表锁风险。",
                _base_evidence(
                    path,
                    node,
                    impact_type="external_impact",
                    operation_name="create_unique_constraint",
                    table_name=table_name,
                    risk_kind="unique_constraint",
                ),
                "external_impact",
            ))
            continue

        # method == "create_index"
        unique_state = _parse_bool_kw(call, "unique", default=False)
        if unique_state == "unsupported":
            gaps.append({"path": path, "node_id": node_id, "reason": _REASON_DETAILS})
            continue
        if table_name and table_name in created_tables:
            examined += 1
            continue
        if table_dynamic and created_tables and unique_state == "true":
            gaps.append({"path": path, "node_id": node_id, "reason": _REASON_DETAILS})
            continue
        examined += 1
        if unique_state == "true":
            findings.append(_finding(
                RAW_SQL_OR_UNIQUE_RULE_ID,
                "Alembic 迁移对已有表执行 create_index(..., unique=True)，存在历史重复数据冲突与写锁阻塞风险。",
                _base_evidence(
                    path,
                    node,
                    impact_type="external_impact",
                    operation_name="create_index",
                    table_name=table_name,
                    risk_kind="unique_index",
                ),
                "external_impact",
            ))

    return findings, gaps, {"examined": examined, "gaps": gaps}


ALEMBIC_MIGRATION_COLLECTORS = {
    DESTRUCTIVE_RULE_ID: _collect_destructive,
    IRREVERSIBLE_RULE_ID: _collect_irreversible,
    NON_NULL_RULE_ID: _collect_non_null_tightened,
    RAW_SQL_OR_UNIQUE_RULE_ID: _collect_raw_sql_or_unique_lock,
}
