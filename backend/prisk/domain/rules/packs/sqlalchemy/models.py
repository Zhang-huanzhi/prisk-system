"""SQLAlchemy ORM model schema rule: column removed or renamed without preserving DB column name."""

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
    class_member_names,
    classify_sqlalchemy_model,
    collect_side_classes,
    extract_model_inventory,
    is_alembic_version_path,
)


COLUMN_REMOVED_OR_RENAMED_ID = "data.sqlalchemy_column_removed_or_renamed"


def _collect_column_removed_or_renamed(
    file_item: dict[str, Any],
    enabled: set[str],
) -> tuple[list[dict[str, Any]], list[dict[str, str]], dict[str, Any]]:
    if COLUMN_REMOVED_OR_RENAMED_ID not in enabled:
        return [], [], {}
    path = _path(file_item)
    if _is_test_file(file_item, path) or is_alembic_version_path(path):
        return [], [], {"examined": 0, "gaps": []}

    base_classes = collect_side_classes(file_item, "base")
    head_classes = collect_side_classes(file_item, "head")
    findings: list[dict[str, Any]] = []
    gaps: list[dict[str, str]] = []
    examined = 0

    # 1. Classes present in head (modified existing classes or brand-new classes)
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
        if base_cls is None:
            # Either brand-new model class or pure-addition edit (no columns removed).
            examined += 1
            continue

        base_inv = extract_model_inventory(base_cls, file_item, "base")
        head_inv = extract_model_inventory(head_cls, file_item, "head")
        if base_inv["status"] != "ok" or head_inv["status"] != "ok":
            gaps.append({"path": path, "node_id": node_id, "reason": _REASON_DETAILS})
            continue

        base_cols = base_inv["columns"]
        head_cols = head_inv["columns"]
        if any(col["db_name_status"] != "ok" for col in base_cols.values()) or any(
            col["db_name_status"] != "ok" for col in head_cols.values()
        ):
            gaps.append({"path": path, "node_id": node_id, "reason": _REASON_DETAILS})
            continue

        examined += 1
        head_effective_db_names = {col["effective_db_name"] for col in head_cols.values()}
        removed_attrs = sorted(set(base_cols) - set(head_cols))
        added_attrs = sorted(set(head_cols) - set(base_cols))

        if not head_inv["complete"]:
            changed_base_fields = changed_field_nodes_for_class(file_item, "base", qname)
            head_members = class_member_names(head_cls)
            removed_attrs = [
                attr for attr in removed_attrs
                if attr in changed_base_fields and attr not in head_members
            ]
        if not base_inv["complete"]:
            changed_head_fields = changed_field_nodes_for_class(file_item, "head", qname)
            base_members = class_member_names(base_cls)
            added_attrs = [
                attr for attr in added_attrs
                if attr in changed_head_fields and attr not in base_members
            ]

        unmapped_removed: list[str] = []
        for attr in removed_attrs:
            old_db_name = base_cols[attr]["effective_db_name"]
            if old_db_name not in head_effective_db_names:
                unmapped_removed.append(attr)

        db_name_changes: list[dict[str, str]] = []
        for attr in sorted(set(base_cols) & set(head_cols)):
            old_db = base_cols[attr]["effective_db_name"]
            new_db = head_cols[attr]["effective_db_name"]
            if old_db != new_db:
                db_name_changes.append({"attribute": attr, "before": old_db, "after": new_db})

        if unmapped_removed or db_name_changes:
            is_rename = bool(unmapped_removed and added_attrs)
            parts: list[str] = []
            if unmapped_removed:
                if is_rename:
                    parts.append(f"列属性改名或替换 {unmapped_removed} → {added_attrs} 且未保留显式原列名")
                else:
                    parts.append(f"删除既有列属性 {unmapped_removed}")
            if db_name_changes:
                desc = [f"{c['attribute']}: {c['before']} → {c['after']}" for c in db_name_changes]
                parts.append(f"显式数据库列名变更 ({', '.join(desc)})")
            findings.append(_finding(
                COLUMN_REMOVED_OR_RENAMED_ID,
                f"SQLAlchemy 模型 {qname} 发生破坏性列变更：{'；'.join(parts)}，可能导致 Alembic 生成删列迁移或引发线上查询异常。",
                _base_evidence(
                    path,
                    head_cls,
                    impact_type="external_impact",
                    model_name=qname,
                    removed_columns=unmapped_removed,
                    added_columns=added_attrs,
                    db_name_changes=db_name_changes,
                ),
                "external_impact",
            ))

    # 2. Pure-deletion case: existing model had column line(s) deleted with zero added lines.
    for qname in sorted(set(base_classes) - set(head_classes)):
        base_cls = base_classes[qname]
        if not _changed(base_cls) or not class_header_untouched(base_cls):
            continue
        status = classify_sqlalchemy_model(base_cls, file_item, "base")
        node_id = str(base_cls.get("node_id") or "")
        if status["status"] == "framework":
            gaps.append({"path": path, "node_id": node_id, "reason": _REASON_FRAMEWORK})
            continue
        if status["status"] != "applicable":
            continue
        base_inv = extract_model_inventory(base_cls, file_item, "base")
        if base_inv["status"] != "ok":
            gaps.append({"path": path, "node_id": node_id, "reason": _REASON_DETAILS})
            continue
        changed_base_fields = changed_field_nodes_for_class(file_item, "base", qname)
        deleted_cols = sorted(name for name in changed_base_fields if name in base_inv["columns"])
        examined += 1
        if deleted_cols:
            findings.append(_finding(
                COLUMN_REMOVED_OR_RENAMED_ID,
                f"SQLAlchemy 模型 {qname} 发生破坏性列变更：删除既有列属性 {deleted_cols}，可能导致 Alembic 生成删列迁移或引发查询异常。",
                _base_evidence(
                    path,
                    base_cls,
                    impact_type="external_impact",
                    model_name=qname,
                    removed_columns=deleted_cols,
                    added_columns=[],
                    db_name_changes=[],
                ),
                "external_impact",
            ))

    return findings, gaps, {"examined": examined, "gaps": gaps}


SQLALCHEMY_MODEL_COLLECTORS = {
    COLUMN_REMOVED_OR_RENAMED_ID: _collect_column_removed_or_renamed,
}
