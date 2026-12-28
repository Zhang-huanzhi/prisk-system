"""SQLAlchemy ORM constraint rules: non-null tightening, cascade delete, and unique constraints."""

from __future__ import annotations

from typing import Any

from ...core.base import (
    REASON_DETAILS as _REASON_DETAILS,
    REASON_FRAMEWORK as _REASON_FRAMEWORK,
    base_evidence as _base_evidence,
    has_changed_lines as _changed,
    is_test_file as _is_test_file,
    make_finding as _finding,
    record_path as _path,
)
from .common import (
    changed_field_nodes_for_class,
    class_header_untouched,
    classify_sqlalchemy_model,
    collect_side_classes,
    extract_model_inventory,
    is_alembic_version_path,
    is_protected_ondelete,
)


NON_NULL_TIGHTENED_ID = "data.sqlalchemy_non_null_tightened"
CASCADE_DELETE_ID = "data.sqlalchemy_cascade_delete_introduced"
UNIQUE_CONSTRAINT_ADDED_ID = "data.sqlalchemy_unique_constraint_added"


def _collect_non_null_tightened(
    file_item: dict[str, Any],
    enabled: set[str],
) -> tuple[list[dict[str, Any]], list[dict[str, str]], dict[str, Any]]:
    if NON_NULL_TIGHTENED_ID not in enabled:
        return [], [], {}
    path = _path(file_item)
    if _is_test_file(file_item, path) or is_alembic_version_path(path):
        return [], [], {"examined": 0, "gaps": []}

    base_classes = collect_side_classes(file_item, "base")
    head_classes = collect_side_classes(file_item, "head")
    findings: list[dict[str, Any]] = []
    gaps: list[dict[str, str]] = []
    examined = 0

    for qname, head_cls in sorted(head_classes.items()):
        if not _changed(head_cls):
            continue
        status = classify_sqlalchemy_model(head_cls, file_item, "head")
        node_id = str(head_cls.get("node_id") or "")
        if status["status"] == "framework":
            gaps.append({"path": path, "node_id": node_id, "reason": _REASON_FRAMEWORK})
            continue
        if status["status"] != "applicable":
            continue

        base_cls = base_classes.get(qname)
        if base_cls is None and not class_header_untouched(head_cls):
            # Brand-new ORM table class has no existing rows.
            examined += 1
            continue

        head_inv = extract_model_inventory(head_cls, file_item, "head")
        if head_inv["status"] != "ok":
            gaps.append({"path": path, "node_id": node_id, "reason": _REASON_DETAILS})
            continue
        head_cols = head_inv["columns"]
        changed_head_fields = changed_field_nodes_for_class(file_item, "head", qname)

        if base_cls is None:
            # Pure line additions inside an existing model class.
            base_cols: dict[str, dict[str, Any]] = {}
            candidate_names = sorted(name for name in changed_head_fields if name in head_cols)
        else:
            base_inv = extract_model_inventory(base_cls, file_item, "base")
            if base_inv["status"] != "ok":
                gaps.append({"path": path, "node_id": node_id, "reason": _REASON_DETAILS})
                continue
            base_cols = base_inv["columns"]
            if head_inv["complete"] and base_inv["complete"]:
                candidate_names = sorted(head_cols)
            else:
                candidate_names = sorted(name for name in changed_head_fields if name in head_cols)

        class_had_col_check = False
        for col_name in candidate_names:
            h_col = head_cols[col_name]
            b_col = base_cols.get(col_name)
            ev_node = changed_head_fields.get(col_name) or h_col.get("node") or head_cls
            ev_node_id = str(ev_node.get("node_id") or node_id)

            if b_col is not None and not (col_name in changed_head_fields or h_col != b_col):
                continue

            if (
                h_col["nullable"] == "unsupported"
                or h_col["has_server_default"] == "unsupported"
                or h_col["primary_key"] == "unsupported"
                or (b_col is not None and b_col["nullable"] == "unsupported")
            ):
                gaps.append({"path": path, "node_id": ev_node_id, "reason": _REASON_DETAILS})
                continue

            class_had_col_check = True
            examined += 1

            if h_col["primary_key"] == "true" or h_col["has_server_default"] is True:
                continue

            is_new_non_null = b_col is None and h_col["nullable"] == "false"
            is_tightened = b_col is not None and b_col["nullable"] == "true" and h_col["nullable"] == "false"
            if is_new_non_null or is_tightened:
                reason_text = "新增无 server_default 的非空列" if is_new_non_null else "将既有可空列收紧为非空且未配置 server_default"
                findings.append(_finding(
                    NON_NULL_TIGHTENED_ID,
                    f"SQLAlchemy 模型 {qname}.{col_name} {reason_text}，对已有数据表执行迁移时可能因历史 NULL 值失败。",
                    _base_evidence(
                        path,
                        ev_node,
                        impact_type="external_impact",
                        model_name=qname,
                        column_name=col_name,
                        change_kind="added_non_null" if is_new_non_null else "tightened_non_null",
                        nullable_before=b_col["nullable"] if b_col else "absent",
                        nullable_after=h_col["nullable"],
                    ),
                    "external_impact",
                ))
        if not class_had_col_check and not gaps:
            examined += 1

    return findings, gaps, {"examined": examined, "gaps": gaps}


def _collect_cascade_delete_introduced(
    file_item: dict[str, Any],
    enabled: set[str],
) -> tuple[list[dict[str, Any]], list[dict[str, str]], dict[str, Any]]:
    if CASCADE_DELETE_ID not in enabled:
        return [], [], {}
    path = _path(file_item)
    if _is_test_file(file_item, path) or is_alembic_version_path(path):
        return [], [], {"examined": 0, "gaps": []}

    base_classes = collect_side_classes(file_item, "base")
    head_classes = collect_side_classes(file_item, "head")
    findings: list[dict[str, Any]] = []
    gaps: list[dict[str, str]] = []
    examined = 0

    for qname, head_cls in sorted(head_classes.items()):
        if not _changed(head_cls):
            continue
        status = classify_sqlalchemy_model(head_cls, file_item, "head")
        node_id = str(head_cls.get("node_id") or "")
        if status["status"] == "framework":
            gaps.append({"path": path, "node_id": node_id, "reason": _REASON_FRAMEWORK})
            continue
        if status["status"] != "applicable":
            continue

        base_cls = base_classes.get(qname)
        if base_cls is None and not class_header_untouched(head_cls):
            # Brand-new ORM table class excluded to prevent noise on new child tables.
            examined += 1
            continue

        head_inv = extract_model_inventory(head_cls, file_item, "head")
        if head_inv["status"] != "ok":
            gaps.append({"path": path, "node_id": node_id, "reason": _REASON_DETAILS})
            continue
        head_cols = head_inv["columns"]
        changed_head_fields = changed_field_nodes_for_class(file_item, "head", qname)

        if base_cls is None:
            base_cols: dict[str, dict[str, Any]] = {}
            candidate_names = sorted(name for name in changed_head_fields if name in head_cols)
        else:
            base_inv = extract_model_inventory(base_cls, file_item, "base")
            if base_inv["status"] != "ok":
                gaps.append({"path": path, "node_id": node_id, "reason": _REASON_DETAILS})
                continue
            base_cols = base_inv["columns"]
            if head_inv["complete"] and base_inv["complete"]:
                candidate_names = sorted(head_cols)
            else:
                candidate_names = sorted(name for name in changed_head_fields if name in head_cols)

        class_had_fk_check = False
        for col_name in candidate_names:
            h_col = head_cols[col_name]
            b_col = base_cols.get(col_name)
            h_fks = h_col["foreign_keys"]
            b_fks = b_col["foreign_keys"] if b_col is not None else []
            if not h_fks:
                continue

            ev_node = changed_head_fields.get(col_name) or h_col.get("node") or head_cls
            ev_node_id = str(ev_node.get("node_id") or node_id)

            if any(fk["status"] != "ok" for fk in h_fks) or any(fk["status"] != "ok" for fk in b_fks):
                gaps.append({"path": path, "node_id": ev_node_id, "reason": _REASON_DETAILS})
                continue

            class_had_fk_check = True
            examined += 1

            head_has_cascade = any(fk["ondelete"] == "CASCADE" for fk in h_fks)
            if not head_has_cascade:
                continue
            base_had_cascade = any(fk["ondelete"] == "CASCADE" for fk in b_fks)
            if base_had_cascade:
                continue

            if b_col is None or not b_fks:
                change_kind = "added_cascade_fk"
                before_label = "absent"
                desc = "在既有模型新增 ondelete='CASCADE' 外键"
            else:
                if not any(is_protected_ondelete(fk["ondelete"]) for fk in b_fks):
                    continue
                change_kind = "downgraded_to_cascade"
                before_policies = [fk["ondelete"] or "DEFAULT(NO ACTION)" for fk in b_fks]
                before_label = ",".join(before_policies)
                desc = f"将外键 ondelete 策略由 {before_label} 降级为 CASCADE"

            findings.append(_finding(
                CASCADE_DELETE_ID,
                f"SQLAlchemy 模型 {qname}.{col_name} {desc}，删除父表记录时将级联清除子表数据。",
                _base_evidence(
                    path,
                    ev_node,
                    impact_type="external_impact",
                    model_name=qname,
                    column_name=col_name,
                    change_kind=change_kind,
                    ondelete_before=before_label,
                    ondelete_after="CASCADE",
                ),
                "external_impact",
            ))
        if not class_had_fk_check and not gaps:
            examined += 1

    return findings, gaps, {"examined": examined, "gaps": gaps}


def _collect_unique_constraint_added(
    file_item: dict[str, Any],
    enabled: set[str],
) -> tuple[list[dict[str, Any]], list[dict[str, str]], dict[str, Any]]:
    if UNIQUE_CONSTRAINT_ADDED_ID not in enabled:
        return [], [], {}
    path = _path(file_item)
    if _is_test_file(file_item, path) or is_alembic_version_path(path):
        return [], [], {"examined": 0, "gaps": []}

    base_classes = collect_side_classes(file_item, "base")
    head_classes = collect_side_classes(file_item, "head")
    findings: list[dict[str, Any]] = []
    gaps: list[dict[str, str]] = []
    examined = 0

    for qname, head_cls in sorted(head_classes.items()):
        if not _changed(head_cls):
            continue
        status = classify_sqlalchemy_model(head_cls, file_item, "head")
        node_id = str(head_cls.get("node_id") or "")
        if status["status"] == "framework":
            gaps.append({"path": path, "node_id": node_id, "reason": _REASON_FRAMEWORK})
            continue
        if status["status"] != "applicable":
            continue

        base_cls = base_classes.get(qname)
        if base_cls is None and not class_header_untouched(head_cls):
            examined += 1
            continue

        head_inv = extract_model_inventory(head_cls, file_item, "head")
        if head_inv["status"] != "ok":
            gaps.append({"path": path, "node_id": node_id, "reason": _REASON_DETAILS})
            continue
        head_cols = head_inv["columns"]
        changed_head_fields = changed_field_nodes_for_class(file_item, "head", qname)

        if base_cls is None:
            base_cols: dict[str, dict[str, Any]] = {}
            base_ta = {"status": "ok", "constraints": []}
            candidate_names = sorted(name for name in changed_head_fields if name in head_cols)
        else:
            base_inv = extract_model_inventory(base_cls, file_item, "base")
            if base_inv["status"] != "ok":
                gaps.append({"path": path, "node_id": node_id, "reason": _REASON_DETAILS})
                continue
            base_cols = base_inv["columns"]
            base_ta = base_inv["table_args"]
            if head_inv["complete"] and base_inv["complete"]:
                candidate_names = sorted(head_cols)
            else:
                candidate_names = sorted(name for name in changed_head_fields if name in head_cols)

        # 1. Column-level unique=True
        for col_name in candidate_names:
            h_col = head_cols[col_name]
            b_col = base_cols.get(col_name)
            ev_node = changed_head_fields.get(col_name) or h_col.get("node") or head_cls
            ev_node_id = str(ev_node.get("node_id") or node_id)

            if b_col is not None and not (col_name in changed_head_fields or h_col != b_col):
                continue
            if h_col["unique"] == "unsupported" or (b_col is not None and b_col["unique"] == "unsupported"):
                gaps.append({"path": path, "node_id": ev_node_id, "reason": _REASON_DETAILS})
                continue
            examined += 1
            if h_col["primary_key"] == "true":
                continue
            if h_col["unique"] == "true" and (b_col is None or b_col["unique"] == "false"):
                findings.append(_finding(
                    UNIQUE_CONSTRAINT_ADDED_ID,
                    f"SQLAlchemy 既有模型 {qname}.{col_name} 新增 unique=True 约束，需核查历史重复数据与建索引锁表风险。",
                    _base_evidence(
                        path,
                        ev_node,
                        impact_type="external_impact",
                        model_name=qname,
                        column_name=col_name,
                        constraint_type="unique_column",
                    ),
                    "external_impact",
                ))

        # 2. Table-level __table_args__ UniqueConstraint / Index(..., unique=True)
        head_ta = head_inv["table_args"]
        ta_touched = (
            "__table_args__" in changed_head_fields
            if base_cls is None
            else ("__table_args__" in changed_head_fields or head_ta != base_ta)
        )
        if ta_touched:
            ta_node = changed_head_fields.get("__table_args__") or head_cls
            ta_node_id = str(ta_node.get("node_id") or node_id)
            if head_ta["status"] != "ok" or base_ta["status"] != "ok":
                gaps.append({"path": path, "node_id": ta_node_id, "reason": _REASON_DETAILS})
            else:
                examined += 1
                base_set = set(base_ta["constraints"])
                added_constraints = [c for c in head_ta["constraints"] if c not in base_set]
                if added_constraints:
                    findings.append(_finding(
                        UNIQUE_CONSTRAINT_ADDED_ID,
                        f"SQLAlchemy 既有模型 {qname} 的 __table_args__ 新增唯一约束 {added_constraints}，可能导致迁移因历史重复数据失败或引发锁表。",
                        _base_evidence(
                            path,
                            ta_node,
                            impact_type="external_impact",
                            model_name=qname,
                            added_constraints=added_constraints,
                            constraint_type="table_args_unique",
                        ),
                        "external_impact",
                    ))
        elif not candidate_names:
            examined += 1

    return findings, gaps, {"examined": examined, "gaps": gaps}


SQLALCHEMY_CONSTRAINT_COLLECTORS = {
    NON_NULL_TIGHTENED_ID: _collect_non_null_tightened,
    CASCADE_DELETE_ID: _collect_cascade_delete_introduced,
    UNIQUE_CONSTRAINT_ADDED_ID: _collect_unique_constraint_added,
}
