"""Django pack migration rules and destructive-migration GatekeeperHook."""

from __future__ import annotations

import ast
import re
from typing import Any

from ....ast.framework_bases import NATIVE_MODEL_BASES, classify_class_framework_bases
from ...core.base import (
    REASON_DETAILS as _REASON_DETAILS,
    REASON_FRAMEWORK as _REASON_FRAMEWORK,
    base_evidence as _base_evidence,
    callee_last_segment as _callee_last_segment,
    expr_last_segment as _expr_last_segment,
    has_changed_lines as _changed,
    is_migrations_path as _migrations_path,
    is_test_file as _is_test_file,
    last_segment as _last_segment,
    make_finding as _finding,
    nodes_by_side as _nodes,
    parse_expr as _parse_expr,
    parse_statement as _parse_statement,
    record_path as _path,
)


DESTRUCTIVE_RULE_ID = "data.django_destructive_migration"
NON_NULL_RULE_ID = "data.django_non_null_constraint_tightened"

_AUTO_PK_FIELDS = frozenset({"AutoField", "BigAutoField", "SmallAutoField"})
_SQUASHED_MIGRATION = re.compile(r"\breplaces\s*=\s*\[")
_MANY_TO_MANY_FIELD = re.compile(r"\bManyToManyField\b")
_DESTRUCTIVE = frozenset({"DeleteModel", "RemoveField"})
_RUN_OPS = frozenset({"RunSQL", "RunPython"})
_FIELD_SUFFIX = re.compile(r"Field$")
_MIGRATIONS_SEGMENT = re.compile(r"(?:^|/)migrations(?:/|$)", re.I)


IRREVERSIBLE_MIGRATION_ID = "data.django_irreversible_migration"
UNIQUE_CONSTRAINT_ADDED_ID = "data.django_unique_constraint_added"
CASCADE_DELETE_INTRODUCED_ID = "data.django_cascade_delete_introduced"

DJANGO_MIGRATION_EXTRA_RULE_IDS: frozenset[str] = frozenset({
    IRREVERSIBLE_MIGRATION_ID,
    UNIQUE_CONSTRAINT_ADDED_ID,
    CASCADE_DELETE_INTRODUCED_ID,
})

_SQUASHED_FILENAME_RE = re.compile(r"_squashed(?:_|\.)|\breplaces\s*=\s*\[", re.I)
_PROTECTED_ON_DELETE = frozenset({"PROTECT", "RESTRICT", "SET_NULL", "SET_DEFAULT", "DO_NOTHING"})
_RELATION_FIELD_CTORS = frozenset({"ForeignKey", "OneToOneField"})
_FIELD_CTOR_RE = re.compile(r"(?:Field|ForeignKey|OneToOneField)$")


def is_squashed_migration_file(file_item: dict[str, Any], path: str) -> bool:
    """True when ``path`` or AST metadata marks the migration as squashed."""
    normalized = path.replace("\\", "/")
    if _SQUASHED_FILENAME_RE.search(normalized):
        return True
    for node in _nodes(file_item, side="head"):
        kind = node.get("kind")
        details = node.get("details") if isinstance(node.get("details"), dict) else {}
        if kind == "module" and details.get("is_squashed_migration") is True:
            return True
        if kind == "field":
            qname = str(node.get("qualified_name") or "")
            if node.get("name") == "replaces" and (qname == "Migration.replaces" or qname.endswith(".replaces")):
                return True
        elif kind == "mutable_state":
            targets = details.get("binding_targets") or []
            if any(str(t) == "replaces" or str(t).endswith(".replaces") for t in targets):
                return True
    return False


def _parse_call(segment: str, *, truncated: bool) -> ast.Call | None:
    if truncated:
        return None
    tree = _parse_expr(segment)
    if isinstance(tree, ast.Call):
        return tree
    return None


def _call_has_unpacking(call: ast.Call) -> bool:
    return any(isinstance(arg, ast.Starred) for arg in call.args) or any(kw.arg is None for kw in call.keywords)


def _get_kw_or_pos(call: ast.Call, pos_index: int, kw_name: str) -> ast.AST | None:
    for kw in call.keywords:
        if kw.arg == kw_name:
            return kw.value
    if len(call.args) > pos_index:
        return call.args[pos_index]
    return None


def _is_none_const(node: ast.AST | None) -> bool:
    return isinstance(node, ast.Constant) and node.value is None


def _collect_irreversible_migration(
    file_item: dict[str, Any],
    enabled: set[str],
) -> tuple[list[dict[str, Any]], list[dict[str, str]], dict[str, Any]]:
    if IRREVERSIBLE_MIGRATION_ID not in enabled:
        return [], [], {}
    path = _path(file_item)
    findings: list[dict[str, Any]] = []
    gaps: list[dict[str, str]] = []
    examined = 0
    in_migrations = _migrations_path(path)
    squashed = in_migrations and is_squashed_migration_file(file_item, path)

    for node in _nodes(file_item, side="head", kind="call"):
        if not _changed(node):
            continue
        details = node.get("details") if isinstance(node.get("details"), dict) else {}
        segment_name = _callee_last_segment(
            details.get("direct_callee_name") or details.get("attribute_callee_name") or details.get("callee")
        )
        if segment_name not in {"RunPython", "RunSQL"}:
            continue
        node_id = str(node.get("node_id") or "")
        if not in_migrations:
            gaps.append({"path": path, "node_id": node_id, "reason": _REASON_FRAMEWORK})
            continue
        if squashed:
            examined += 1
            continue
        call = _parse_call(
            str(node.get("source_segment") or ""),
            truncated=bool(node.get("source_segment_truncated")),
        )
        if call is None or _call_has_unpacking(call):
            gaps.append({"path": path, "node_id": node_id, "reason": _REASON_DETAILS})
            continue

        reverse_kw = "reverse_code" if segment_name == "RunPython" else "reverse_sql"
        reverse_arg = _get_kw_or_pos(call, 1, reverse_kw)
        examined += 1
        if reverse_arg is not None and not _is_none_const(reverse_arg):
            continue
        findings.append(_finding(
            IRREVERSIBLE_MIGRATION_ID,
            f"数据迁移 {segment_name} 缺少有效的反向参数 {reverse_kw}（缺失或为 None），回滚时将触发 IrreversibleError。",
            _base_evidence(
                path,
                node,
                impact_type="external_impact",
                operation_name=segment_name,
                missing_parameter=reverse_kw,
            ),
            "external_impact",
        ))
    return findings, gaps, {"examined": examined, "gaps": gaps}


def _extract_bool_kw(call: ast.Call, kw_name: str) -> dict[str, Any]:
    if _call_has_unpacking(call):
        return {"status": "unsupported"}
    for kw in call.keywords:
        if kw.arg == kw_name:
            if isinstance(kw.value, ast.Constant) and isinstance(kw.value.value, bool):
                return {"status": "ready", "value": kw.value.value}
            return {"status": "unsupported"}
    return {"status": "ready", "value": False}


def _field_assign_call(segment: str, *, truncated: bool) -> ast.Call | None:
    if truncated:
        return None
    stmt = _parse_statement(segment)
    if isinstance(stmt, ast.Assign) and len(stmt.targets) == 1 and isinstance(stmt.value, ast.Call):
        return stmt.value
    if isinstance(stmt, ast.AnnAssign) and isinstance(stmt.value, ast.Call):
        return stmt.value
    return None


def _is_nonempty_unique_together_literal(node: ast.AST | None) -> str:
    if node is None or _is_none_const(node):
        return "empty"
    if isinstance(node, (ast.Set, ast.List, ast.Tuple)):
        return "non_empty" if node.elts else "empty"
    if isinstance(node, ast.Call) and _expr_last_segment(node.func) in {"set", "frozenset", "list", "tuple"}:
        if not node.args and not node.keywords:
            return "empty"
        if len(node.args) == 1 and isinstance(node.args[0], (ast.List, ast.Tuple, ast.Set)):
            return "non_empty" if node.args[0].elts else "empty"
    return "unsupported"


def _collect_unique_constraint_added(
    file_item: dict[str, Any],
    enabled: set[str],
) -> tuple[list[dict[str, Any]], list[dict[str, str]], dict[str, Any]]:
    if UNIQUE_CONSTRAINT_ADDED_ID not in enabled:
        return [], [], {}
    path = _path(file_item)
    findings: list[dict[str, Any]] = []
    gaps: list[dict[str, str]] = []
    examined = 0
    in_migrations = _migrations_path(path)
    squashed = in_migrations and is_squashed_migration_file(file_item, path)

    # 1. Migration operations: AddField/AlterField(unique=True), AddConstraint(UniqueConstraint), AlterUniqueTogether
    base_calls_by_key = {
        str(node.get("match_key") or ""): node
        for node in _nodes(file_item, side="base", kind="call")
    }
    for node in _nodes(file_item, side="head", kind="call"):
        if not _changed(node):
            continue
        details = node.get("details") if isinstance(node.get("details"), dict) else {}
        segment_name = _callee_last_segment(
            details.get("direct_callee_name") or details.get("attribute_callee_name") or details.get("callee")
        )
        node_id = str(node.get("node_id") or "")

        if segment_name in {"AddConstraint", "AlterUniqueTogether"}:
            if not in_migrations:
                gaps.append({"path": path, "node_id": node_id, "reason": _REASON_FRAMEWORK})
                continue
            if squashed:
                examined += 1
                continue
            call = _parse_call(
                str(node.get("source_segment") or ""),
                truncated=bool(node.get("source_segment_truncated")),
            )
            if call is None or _call_has_unpacking(call):
                gaps.append({"path": path, "node_id": node_id, "reason": _REASON_DETAILS})
                continue
            if segment_name == "AddConstraint":
                constraint_arg = _get_kw_or_pos(call, 1, "constraint")
                if not isinstance(constraint_arg, ast.Call):
                    gaps.append({"path": path, "node_id": node_id, "reason": _REASON_DETAILS})
                    continue
                cname = _expr_last_segment(constraint_arg.func)
                examined += 1
                if cname == "UniqueConstraint":
                    findings.append(_finding(
                        UNIQUE_CONSTRAINT_ADDED_ID,
                        "迁移操作 AddConstraint 对已有表新增 UniqueConstraint，历史重复数据会导致迁移失败并产生表锁风险。",
                        _base_evidence(
                            path,
                            node,
                            impact_type="external_impact",
                            operation_name="AddConstraint",
                            constraint_type="UniqueConstraint",
                        ),
                        "external_impact",
                    ))
            else:
                ut_arg = _get_kw_or_pos(call, 1, "unique_together")
                ut_state = _is_nonempty_unique_together_literal(ut_arg)
                if ut_state == "unsupported":
                    gaps.append({"path": path, "node_id": node_id, "reason": _REASON_DETAILS})
                    continue
                examined += 1
                if ut_state == "non_empty":
                    findings.append(_finding(
                        UNIQUE_CONSTRAINT_ADDED_ID,
                        "迁移操作 AlterUniqueTogether 对已有表新增复合唯一约束，历史重复数据可能导致迁移失败与锁表。",
                        _base_evidence(
                            path,
                            node,
                            impact_type="external_impact",
                            operation_name="AlterUniqueTogether",
                            constraint_type="unique_together",
                        ),
                        "external_impact",
                    ))
            continue

        if segment_name in {"AddField", "AlterField"}:
            if not in_migrations:
                gaps.append({"path": path, "node_id": node_id, "reason": _REASON_FRAMEWORK})
                continue
            if squashed or details.get("in_create_model") is True:
                examined += 1
                continue
            call = _parse_call(
                str(node.get("source_segment") or ""),
                truncated=bool(node.get("source_segment_truncated")),
            )
            if call is None or _call_has_unpacking(call):
                gaps.append({"path": path, "node_id": node_id, "reason": _REASON_DETAILS})
                continue
            field_arg = _get_kw_or_pos(call, 2, "field")
            if not isinstance(field_arg, ast.Call):
                gaps.append({"path": path, "node_id": node_id, "reason": _REASON_DETAILS})
                continue
            unique_state = _extract_bool_kw(field_arg, "unique")
            if unique_state["status"] != "ready":
                gaps.append({"path": path, "node_id": node_id, "reason": _REASON_DETAILS})
                continue
            if segment_name == "AlterField" and unique_state["value"] is True:
                base_call_node = base_calls_by_key.get(str(node.get("match_key") or ""))
                if base_call_node is not None:
                    base_call = _parse_call(
                        str(base_call_node.get("source_segment") or ""),
                        truncated=bool(base_call_node.get("source_segment_truncated")),
                    )
                    if base_call is not None:
                        base_field_arg = _get_kw_or_pos(base_call, 2, "field")
                        if isinstance(base_field_arg, ast.Call):
                            base_unique = _extract_bool_kw(base_field_arg, "unique")
                            if base_unique["status"] == "ready" and base_unique["value"] is True:
                                examined += 1
                                continue
            examined += 1
            if unique_state["value"] is True:
                findings.append(_finding(
                    UNIQUE_CONSTRAINT_ADDED_ID,
                    f"迁移操作 {segment_name} 对已有表字段设置 unique=True，需复核历史数据重复与锁表风险。",
                    _base_evidence(
                        path,
                        node,
                        impact_type="external_impact",
                        operation_name=segment_name,
                        constraint_type="unique_field",
                    ),
                    "external_impact",
                ))
            continue

        if segment_name == "CreateModel" and in_migrations:
            examined += 1

    # 2. Model file: existing model existing field adds unique=True
    if not in_migrations and not _is_test_file(file_item, path):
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
            owner = qname.rsplit(".", 1)[0]
            if owner.endswith(".Meta"):
                continue
            head_klass = head_classes.get(owner)
            if head_klass is None:
                continue
            head_call = _field_assign_call(
                str(node.get("source_segment") or ""),
                truncated=bool(node.get("source_segment_truncated")),
            )
            if head_call is None:
                continue
            ctor = _expr_last_segment(head_call.func)
            if not ctor or not _FIELD_CTOR_RE.search(ctor):
                continue
            status = classify_class_framework_bases(head_klass, NATIVE_MODEL_BASES)
            node_id = str(node.get("node_id") or "")
            if status["status"] == "framework":
                gaps.append({"path": path, "node_id": node_id, "reason": _REASON_FRAMEWORK})
                continue
            if status["status"] != "applicable":
                continue
            if owner not in base_classes or qname not in base_fields:
                examined += 1
                continue
            base_node = base_fields[qname]
            base_call = _field_assign_call(
                str(base_node.get("source_segment") or ""),
                truncated=bool(base_node.get("source_segment_truncated")),
            )
            if base_call is None:
                gaps.append({"path": path, "node_id": node_id, "reason": _REASON_DETAILS})
                continue
            base_unique = _extract_bool_kw(base_call, "unique")
            head_unique = _extract_bool_kw(head_call, "unique")
            if base_unique["status"] != "ready" or head_unique["status"] != "ready":
                gaps.append({"path": path, "node_id": node_id, "reason": _REASON_DETAILS})
                continue
            examined += 1
            if base_unique["value"] is False and head_unique["value"] is True:
                findings.append(_finding(
                    UNIQUE_CONSTRAINT_ADDED_ID,
                    f"模型已有字段 {qname} 新增 unique=True 约束，需确认历史数据无重复并评估锁表影响。",
                    _base_evidence(
                        path,
                        node,
                        impact_type="external_impact",
                        field_name=qname,
                        constraint_type="unique_field",
                    ),
                    "external_impact",
                ))

    return findings, gaps, {"examined": examined, "gaps": gaps}


def _extract_on_delete(call: ast.Call) -> dict[str, Any]:
    if _call_has_unpacking(call):
        return {"status": "unsupported"}
    on_delete_arg = _get_kw_or_pos(call, 1, "on_delete")
    if on_delete_arg is None:
        return {"status": "absent"}
    name = _expr_last_segment(on_delete_arg)
    if name is None:
        return {"status": "unsupported"}
    return {"status": "ready", "name": name}


def _collect_cascade_delete_introduced(
    file_item: dict[str, Any],
    enabled: set[str],
) -> tuple[list[dict[str, Any]], list[dict[str, str]], dict[str, Any]]:
    if CASCADE_DELETE_INTRODUCED_ID not in enabled:
        return [], [], {}
    path = _path(file_item)
    findings: list[dict[str, Any]] = []
    gaps: list[dict[str, str]] = []
    examined = 0
    in_migrations = _migrations_path(path)

    if not in_migrations:
        if _is_test_file(file_item, path):
            return findings, gaps, {"examined": examined, "gaps": gaps}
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
            head_call = _field_assign_call(
                str(node.get("source_segment") or ""),
                truncated=bool(node.get("source_segment_truncated")),
            )
            if head_call is None:
                continue
            ctor = _expr_last_segment(head_call.func)
            if ctor not in _RELATION_FIELD_CTORS:
                continue
            owner = qname.rsplit(".", 1)[0]
            head_klass = head_classes.get(owner)
            if head_klass is None:
                continue
            status = classify_class_framework_bases(head_klass, NATIVE_MODEL_BASES)
            node_id = str(node.get("node_id") or "")
            if status["status"] == "framework":
                gaps.append({"path": path, "node_id": node_id, "reason": _REASON_FRAMEWORK})
                continue
            if status["status"] != "applicable":
                continue
            if owner not in base_classes or qname not in base_fields:
                examined += 1
                continue
            base_node = base_fields[qname]
            base_call = _field_assign_call(
                str(base_node.get("source_segment") or ""),
                truncated=bool(base_node.get("source_segment_truncated")),
            )
            if base_call is None:
                gaps.append({"path": path, "node_id": node_id, "reason": _REASON_DETAILS})
                continue
            base_od = _extract_on_delete(base_call)
            head_od = _extract_on_delete(head_call)
            if base_od["status"] == "unsupported" or head_od["status"] == "unsupported":
                gaps.append({"path": path, "node_id": node_id, "reason": _REASON_DETAILS})
                continue
            examined += 1
            if (
                base_od["status"] == "ready"
                and head_od["status"] == "ready"
                and base_od["name"] in _PROTECTED_ON_DELETE
                and head_od["name"] == "CASCADE"
            ):
                findings.append(_finding(
                    CASCADE_DELETE_INTRODUCED_ID,
                    f"外键字段 {qname} 的 on_delete 从 {base_od['name']} 降级为 CASCADE，删除父记录将连带级联清除子表数据。",
                    _base_evidence(
                        path,
                        node,
                        impact_type="external_impact",
                        field_name=qname,
                        on_delete_before=base_od["name"],
                        on_delete_after="CASCADE",
                    ),
                    "external_impact",
                ))
    else:
        base_calls = {
            str(node.get("match_key") or ""): node
            for node in _nodes(file_item, side="base", kind="call")
        }
        for node in _nodes(file_item, side="head", kind="call"):
            if not _changed(node):
                continue
            details = node.get("details") if isinstance(node.get("details"), dict) else {}
            if _callee_last_segment(
                details.get("direct_callee_name") or details.get("attribute_callee_name") or details.get("callee")
            ) != "AlterField":
                continue
            base_node = base_calls.get(str(node.get("match_key") or ""))
            if base_node is None:
                continue
            node_id = str(node.get("node_id") or "")
            head_call = _parse_call(
                str(node.get("source_segment") or ""),
                truncated=bool(node.get("source_segment_truncated")),
            )
            base_call = _parse_call(
                str(base_node.get("source_segment") or ""),
                truncated=bool(base_node.get("source_segment_truncated")),
            )
            if head_call is None or base_call is None:
                gaps.append({"path": path, "node_id": node_id, "reason": _REASON_DETAILS})
                continue
            head_field = _get_kw_or_pos(head_call, 2, "field")
            base_field = _get_kw_or_pos(base_call, 2, "field")
            if not isinstance(head_field, ast.Call) or not isinstance(base_field, ast.Call):
                continue
            if _expr_last_segment(head_field.func) not in _RELATION_FIELD_CTORS:
                continue
            base_od = _extract_on_delete(base_field)
            head_od = _extract_on_delete(head_field)
            if base_od["status"] == "unsupported" or head_od["status"] == "unsupported":
                gaps.append({"path": path, "node_id": node_id, "reason": _REASON_DETAILS})
                continue
            examined += 1
            if (
                base_od["status"] == "ready"
                and head_od["status"] == "ready"
                and base_od["name"] in _PROTECTED_ON_DELETE
                and head_od["name"] == "CASCADE"
            ):
                findings.append(_finding(
                    CASCADE_DELETE_INTRODUCED_ID,
                    f"迁移 AlterField 将外键 on_delete 从 {base_od['name']} 降级为 CASCADE，需复核级联删除范围。",
                    _base_evidence(
                        path,
                        node,
                        impact_type="external_impact",
                        operation_name="AlterField",
                        on_delete_before=base_od["name"],
                        on_delete_after="CASCADE",
                    ),
                    "external_impact",
                ))
    return findings, gaps, {"examined": examined, "gaps": gaps}


DJANGO_MIGRATION_EXTRA_COLLECTORS = {
    IRREVERSIBLE_MIGRATION_ID: _collect_irreversible_migration,
    UNIQUE_CONSTRAINT_ADDED_ID: _collect_unique_constraint_added,
    CASCADE_DELETE_INTRODUCED_ID: _collect_cascade_delete_introduced,
}


def _is_squashed_migration(file_item: dict[str, Any], path: str) -> bool:
    return is_squashed_migration_file(file_item, path)


def _collect_destructive(file_item: dict[str, Any], enabled: set[str]) -> tuple[list, list, dict]:
    if DESTRUCTIVE_RULE_ID not in enabled:
        return [], [], {}
    path = _path(file_item)
    findings: list[dict[str, Any]] = []
    gaps: list[dict[str, str]] = []
    examined = 0
    in_migrations = _migrations_path(path)
    for node in _nodes(file_item, side="head", kind="call"):
        if not _changed(node):
            continue
        details = node.get("details") if isinstance(node.get("details"), dict) else {}
        segment = _callee_last_segment(
            details.get("direct_callee_name")
            or details.get("attribute_callee_name")
            or details.get("callee")
        )
        if segment is None:
            if in_migrations and (
                details.get("callee") or details.get("direct_callee_name") or node.get("source_segment_truncated")
            ):
                gaps.append({"path": path, "node_id": str(node.get("node_id") or ""), "reason": _REASON_DETAILS})
            continue
        if segment in _RUN_OPS:
            gaps.append({"path": path, "node_id": str(node.get("node_id") or ""), "reason": _REASON_FRAMEWORK})
            continue
        if segment in _DESTRUCTIVE:
            if not in_migrations:
                gaps.append({"path": path, "node_id": str(node.get("node_id") or ""), "reason": _REASON_FRAMEWORK})
                continue
            examined += 1
            findings.append(_finding(
                DESTRUCTIVE_RULE_ID,
                f"迁移调用 {segment}。此线索只标记破坏性迁移操作类名，不表示生产库已丢数据。",
                _base_evidence(
                    path, node,
                    impact_type="external_impact",
                    operation_name=segment,
                    callee=details.get("callee"),
                ),
                "external_impact",
            ))
        else:
            if in_migrations:
                examined += 1
    return findings, gaps, {"examined": examined, "gaps": gaps}


def _null_from_details(details: dict[str, Any]) -> Any:
    if "null_literal" in details:
        return details.get("null_literal")
    return None


def _has_default(details: dict[str, Any]) -> bool | None:
    if "has_default_keyword" in details:
        return bool(details.get("has_default_keyword"))
    return None


def _field_call_segment(node: dict[str, Any]) -> str:
    return str(node.get("source_segment") or "")


def _is_field_ctor(callee: str | None) -> bool:
    segment = _last_segment(callee)
    if segment is None:
        return False
    return bool(_FIELD_SUFFIX.search(segment)) or segment in {"ForeignKey", "OneToOneField", "ManyToManyField"}


def _null_state_from_segment(segment: str, *, truncated: bool, details: dict[str, Any]) -> dict[str, Any]:
    if truncated:
        return {"status": "unsupported"}
    has_default = _has_default(details)
    null_literal = _null_from_details(details)
    # Prefer structured fields when present; still require readable default presence.
    if has_default is None:
        # fall back to source text
        if "default=" in segment:
            has_default = True
        elif "**" in segment:
            return {"status": "unsupported"}
        else:
            has_default = False
    if null_literal == "unreadable":
        return {"status": "unsupported"}
    if null_literal is True:
        null_state = "true"
    elif null_literal is False:
        null_state = "false"
    elif "null=" not in segment:
        null_state = "absent"
    else:
        # present in text but structured value missing
        if re.search(r"null\s*=\s*True", segment):
            null_state = "true"
        elif re.search(r"null\s*=\s*False", segment):
            null_state = "false"
        else:
            return {"status": "unsupported"}
    return {"status": "ready", "null": null_state, "has_default": has_default}


def _migration_field_call_facts(segment: str) -> dict[str, Any]:
    """Parse migration AddField/AlterField call AST to inspect its ``field=`` constructor."""
    tree = _parse_expr(segment)
    if not isinstance(tree, ast.Call):
        return {"status": "fallback"}
    if any(kw.arg is None for kw in tree.keywords):
        return {"status": "unsupported"}
    field_expr: ast.AST | None = None
    for kw in tree.keywords:
        if kw.arg == "field":
            field_expr = kw.value
            break
    if field_expr is None and len(tree.args) >= 3:
        field_expr = tree.args[2]
    if not isinstance(field_expr, ast.Call):
        return {"status": "fallback"}
    if any(kw.arg is None for kw in field_expr.keywords):
        return {"status": "unsupported"}
    ctor_name = _expr_last_segment(field_expr.func)
    has_default = False
    null_state = "absent"
    auto_populated = ctor_name in _AUTO_PK_FIELDS
    for kw in field_expr.keywords:
        if kw.arg == "default":
            has_default = True
        elif kw.arg == "null":
            if isinstance(kw.value, ast.Constant) and isinstance(kw.value.value, bool):
                null_state = "true" if kw.value.value else "false"
            else:
                return {"status": "unsupported"}
        elif kw.arg in {"auto_now", "auto_now_add"}:
            if isinstance(kw.value, ast.Constant) and kw.value.value is True:
                auto_populated = True
    return {
        "status": "ready",
        "ctor_name": ctor_name,
        "has_default": has_default,
        "null_state": null_state,
        "auto_populated": auto_populated,
    }


def _collect_non_null(file_item: dict[str, Any], enabled: set[str]) -> tuple[list, list, dict]:
    if NON_NULL_RULE_ID not in enabled:
        return [], [], {}
    path = _path(file_item)
    findings: list[dict[str, Any]] = []
    gaps: list[dict[str, str]] = []
    examined = 0
    in_migrations = _migrations_path(path)

    # model field assignments
    base_fields = {
        str(node.get("qualified_name") or node.get("name")): node
        for node in _nodes(file_item, side="base", kind="field")
        if "." in str(node.get("qualified_name") or "")
    }
    for node in _nodes(file_item, side="head", kind="field"):
        if not _changed(node):
            continue
        qname = str(node.get("qualified_name") or node.get("name") or "")
        if "." not in qname:
            continue
        details = node.get("details") if isinstance(node.get("details"), dict) else {}
        segment = _field_call_segment(node)
        # only field constructors
        if "Field" not in segment and "ForeignKey" not in segment and "OneToOne" not in segment and "ManyToMany" not in segment:
            continue
        if _MANY_TO_MANY_FIELD.search(segment):
            examined += 1
            continue
        head_state = _null_state_from_segment(segment, truncated=bool(node.get("source_segment_truncated")), details=details)
        node_id = str(node.get("node_id") or "")
        if head_state["status"] != "ready":
            gaps.append({"path": path, "node_id": node_id, "reason": _REASON_DETAILS})
            continue
        base = base_fields.get(qname)
        if base is None:
            # new model field on possibly new model — CreateModel / new class body is NotFound
            examined += 1
            continue
        base_details = base.get("details") if isinstance(base.get("details"), dict) else {}
        base_state = _null_state_from_segment(
            str(base.get("source_segment") or ""),
            truncated=bool(base.get("source_segment_truncated")),
            details=base_details,
        )
        if base_state["status"] != "ready":
            gaps.append({"path": path, "node_id": node_id, "reason": _REASON_DETAILS})
            continue
        examined += 1
        tightened = base_state["null"] == "true" and head_state["null"] in {"false", "absent"}
        if tightened and not head_state["has_default"]:
            findings.append(_finding(
                NON_NULL_RULE_ID,
                f"字段 {qname} 的 null 约束收紧且未见 default=。此线索不表示迁移已失败。",
                _base_evidence(
                    path, node,
                    impact_type="external_impact",
                    field_name=qname,
                    null_before=base_state["null"],
                    null_after=head_state["null"],
                ),
                "external_impact",
            ))

    # migration AlterField / AddField
    is_squashed = in_migrations and _is_squashed_migration(file_item, path)
    for node in _nodes(file_item, side="head", kind="call"):
        if not _changed(node):
            continue
        details = node.get("details") if isinstance(node.get("details"), dict) else {}
        segment_name = _last_segment(details.get("callee") or details.get("direct_callee_name"))
        if segment_name not in {"AlterField", "AddField"}:
            continue
        if not in_migrations:
            gaps.append({"path": path, "node_id": str(node.get("node_id") or ""), "reason": _REASON_FRAMEWORK})
            continue
        segment = str(node.get("source_segment") or "")
        truncated = bool(node.get("source_segment_truncated"))
        if truncated:
            gaps.append({"path": path, "node_id": str(node.get("node_id") or ""), "reason": _REASON_DETAILS})
            continue
        if _MANY_TO_MANY_FIELD.search(segment):
            examined += 1
            continue

        parsed_field = _migration_field_call_facts(segment)
        if parsed_field["status"] == "unsupported":
            gaps.append({"path": path, "node_id": str(node.get("node_id") or ""), "reason": _REASON_DETAILS})
            continue
        if parsed_field["status"] == "ready":
            if parsed_field["ctor_name"] == "ManyToManyField":
                examined += 1
                continue
            has_default = bool(parsed_field["has_default"])
            null_true = parsed_field["null_state"] == "true"
            null_false = parsed_field["null_state"] == "false"
            auto_populated = bool(parsed_field["auto_populated"])
        else:
            has_default = "default=" in segment
            null_true = bool(re.search(r"null\s*=\s*True", segment))
            null_false = bool(re.search(r"null\s*=\s*False", segment))
            auto_populated = False

        examined += 1
        if segment_name == "AddField":
            if is_squashed or auto_populated:
                continue
            if not null_true and not has_default:
                findings.append(_finding(
                    NON_NULL_RULE_ID,
                    "迁移 AddField 未见 null=True 且未见 default=。此线索不表示迁移已失败。",
                    _base_evidence(path, node, impact_type="external_impact", operation_name="AddField"),
                    "external_impact",
                ))
            continue
        # AlterField: explicit null=False without default
        if null_false and not has_default and not auto_populated:
            findings.append(_finding(
                NON_NULL_RULE_ID,
                "迁移 AlterField 呈现 null 收紧且未见 default=。此线索不表示迁移已失败。",
                _base_evidence(path, node, impact_type="external_impact", operation_name="AlterField"),
                "external_impact",
            ))
    return findings, gaps, {"examined": examined, "gaps": gaps}


def _gk_callee_last_segment(details: dict[str, Any]) -> str | None:
    direct = details.get("direct_callee_name")
    if isinstance(direct, str) and direct.isidentifier():
        return direct
    callee = details.get("callee")
    if not isinstance(callee, str) or not callee.strip():
        return None
    text = callee.strip()
    if "(" in text:
        text = text.split("(", 1)[0].strip()
    segment = text.replace("\\", "/").rsplit(".", 1)[-1].strip()
    return segment if segment.isidentifier() else None


class DjangoDestructiveMigrationHook:
    """Structural GatekeeperHook for Django DeleteModel / RemoveField operations."""

    rule_id = DESTRUCTIVE_RULE_ID

    def detect(self, structure_or_report: dict[str, Any]) -> list[dict[str, str]]:
        hits: list[dict[str, str]] = []
        for file_item in structure_or_report.get("files") or []:
            if not isinstance(file_item, dict):
                continue
            path = str(file_item.get("path") or file_item.get("new_path") or file_item.get("old_path") or "")
            if not _MIGRATIONS_SEGMENT.search(path.replace("\\", "/")):
                continue
            for node in file_item.get("nodes") or []:
                if not isinstance(node, dict) or node.get("side") not in {None, "head"}:
                    continue
                if not node.get("changed_lines"):
                    continue
                if node.get("kind") != "call":
                    continue
                details = node.get("details") or {}
                segment = _gk_callee_last_segment(details if isinstance(details, dict) else {})
                if segment in _DESTRUCTIVE:
                    hits.append({
                        "rule_id": self.rule_id,
                        "path": path,
                        "node_id": str(node.get("node_id") or ""),
                        "operation": segment,
                    })
        return hits


DJANGO_MIGRATION_COLLECTORS = {
    DESTRUCTIVE_RULE_ID: _collect_destructive,
    NON_NULL_RULE_ID: _collect_non_null,
    **DJANGO_MIGRATION_EXTRA_COLLECTORS,
}
