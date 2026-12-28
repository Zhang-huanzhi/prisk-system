"""Pydantic validator and Field(...) constraint removal/weakening rule."""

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
    record_path as _path,
)
from .common import (
    class_header_untouched,
    class_member_names,
    classify_pydantic_class,
    collect_side_classes,
    extract_class_model_inventory,
)


VALIDATOR_WEAKENED_ID = "api.pydantic_validator_removed_or_weakened"

_LOWER_BOUND_KWS: frozenset[str] = frozenset({"min_length", "ge", "gt", "min_items", "min_digits"})
_UPPER_BOUND_KWS: frozenset[str] = frozenset({"max_length", "le", "lt", "max_items", "max_digits"})
_PATTERN_KWS: frozenset[str] = frozenset({"pattern", "regex"})
_ALL_CONSTRAINT_KWS: frozenset[str] = _LOWER_BOUND_KWS | _UPPER_BOUND_KWS | _PATTERN_KWS
_TRIVIAL_PATTERNS: frozenset[str] = frozenset({".*", ".+", "^.*$", "^.+$"})


def _numeric_literal(node: ast.AST) -> float | None:
    if isinstance(node, ast.Constant) and isinstance(node.value, (int, float)) and not isinstance(node.value, bool):
        return float(node.value)
    if isinstance(node, ast.UnaryOp) and isinstance(node.op, ast.USub):
        inner = _numeric_literal(node.operand)
        return -inner if inner is not None else None
    if isinstance(node, ast.UnaryOp) and isinstance(node.op, ast.UAdd):
        return _numeric_literal(node.operand)
    return None


def _extract_field_constraints(field_calls: list[ast.Call]) -> tuple[dict[str, Any], bool]:
    """Extract numeric/pattern constraints from ``Field(...)`` calls. Returns ``(constraints, unsupported)``."""
    constraints: dict[str, Any] = {}
    unsupported = False
    for fc in field_calls:
        if any(kw.arg is None for kw in fc.keywords):
            unsupported = True
            continue
        for kw in fc.keywords:
            if kw.arg not in _ALL_CONSTRAINT_KWS:
                continue
            if kw.arg in _PATTERN_KWS:
                if isinstance(kw.value, ast.Constant) and isinstance(kw.value.value, str):
                    constraints["pattern"] = kw.value.value
                elif isinstance(kw.value, ast.Constant) and kw.value.value is None:
                    continue
                else:
                    unsupported = True
            else:
                if isinstance(kw.value, ast.Constant) and kw.value.value is None:
                    continue
                num = _numeric_literal(kw.value)
                if num is None:
                    unsupported = True
                else:
                    constraints[kw.arg] = num
    return constraints, unsupported


def _collect_validator_weakened(
    file_item: dict[str, Any],
    enabled: set[str],
) -> tuple[list[dict[str, Any]], list[dict[str, str]], dict[str, Any]]:
    if VALIDATOR_WEAKENED_ID not in enabled:
        return [], [], {}
    path = _path(file_item)
    if _is_test_file(file_item, path):
        return [], [], {"examined": 0, "gaps": []}

    base_classes = collect_side_classes(file_item, "base")
    head_classes = collect_side_classes(file_item, "head")
    findings: list[dict[str, Any]] = []
    gaps: list[dict[str, str]] = []
    examined = 0

    for qname, head_cls in sorted(head_classes.items()):
        if not _changed(head_cls):
            continue
        status = classify_pydantic_class(head_cls, include_model=True, include_settings=True)
        node_id = str(head_cls.get("node_id") or "")
        if status["status"] == "framework":
            gaps.append({"path": path, "node_id": node_id, "reason": _REASON_FRAMEWORK})
            continue
        if status["status"] != "applicable":
            continue

        base_cls = base_classes.get(qname)
        if base_cls is None:
            examined += 1
            continue

        base_inv = extract_class_model_inventory(base_cls, file_item, "base")
        head_inv = extract_class_model_inventory(head_cls, file_item, "head")
        if base_inv["status"] != "ok" or head_inv["status"] != "ok":
            gaps.append({"path": path, "node_id": node_id, "reason": _REASON_DETAILS})
            continue

        weakened_reasons: list[str] = []
        has_unsupported = False

        # 1. Check validator decorator methods (@field_validator / @model_validator / @validator / @root_validator).
        base_vals = base_inv["validators"]
        head_vals = head_inv["validators"]
        head_members = set() if head_inv["complete"] else class_member_names(head_cls)
        for mname, b_val in sorted(base_vals.items()):
            h_val = head_vals.get(mname)
            if h_val is None:
                if not head_inv["complete"] and mname in head_members:
                    continue
                weakened_reasons.append(f"移除校验方法 @{b_val['decorator']} {mname}")
                continue
            if b_val["targets_status"] == "unsupported" or h_val["targets_status"] == "unsupported":
                has_unsupported = True
                continue
            dropped_targets = sorted(set(b_val["targets"]) - set(h_val["targets"]))
            if dropped_targets:
                weakened_reasons.append(f"校验方法 {mname} 移除覆盖字段 {dropped_targets}")

        # 2. Check Field(...) constraints on surviving fields.
        base_fields = base_inv["fields"]
        head_fields = head_inv["fields"]
        for fname in sorted(set(base_fields) & set(head_fields)):
            b_cons, b_unsup = _extract_field_constraints(base_fields[fname]["field_calls"])
            h_cons, h_unsup = _extract_field_constraints(head_fields[fname]["field_calls"])
            if b_unsup or h_unsup:
                has_unsupported = True
                continue
            for key, b_val in sorted(b_cons.items()):
                if key not in h_cons:
                    weakened_reasons.append(f"字段 {fname} 移除约束 {key}={b_val!r}")
                    continue
                h_val = h_cons[key]
                if key in _LOWER_BOUND_KWS and h_val < b_val:
                    weakened_reasons.append(f"字段 {fname} 下界约束放宽 {key}: {b_val:g} → {h_val:g}")
                elif key in _UPPER_BOUND_KWS and h_val > b_val:
                    weakened_reasons.append(f"字段 {fname} 上界约束放宽 {key}: {b_val:g} → {h_val:g}")
                elif key == "pattern" and h_val != b_val and h_val in _TRIVIAL_PATTERNS:
                    weakened_reasons.append(f"字段 {fname} 正则约束退化为通配 {b_val!r} → {h_val!r}")

        if has_unsupported and not weakened_reasons:
            gaps.append({"path": path, "node_id": node_id, "reason": _REASON_DETAILS})
            continue

        examined += 1
        if weakened_reasons:
            findings.append(_finding(
                VALIDATOR_WEAKENED_ID,
                f"Pydantic 模型 {qname} 的输入校验约束被移除或放宽：{'；'.join(weakened_reasons)}。",
                _base_evidence(
                    path,
                    head_cls,
                    impact_type="pr_intrinsic_risk",
                    model_name=qname,
                    weakened_constraints=weakened_reasons,
                ),
                "pr_intrinsic_risk",
            ))

    # Pure-deletion case: existing Pydantic model had a validator method deleted with zero lines added (head_lines == []).
    for qname in sorted(set(base_classes) - set(head_classes)):
        base_cls = base_classes[qname]
        if not _changed(base_cls) or not class_header_untouched(base_cls):
            continue
        status = classify_pydantic_class(base_cls, include_model=True, include_settings=True)
        node_id = str(base_cls.get("node_id") or "")
        if status["status"] == "framework":
            gaps.append({"path": path, "node_id": node_id, "reason": _REASON_FRAMEWORK})
            continue
        if status["status"] != "applicable":
            continue
        base_inv = extract_class_model_inventory(base_cls, file_item, "base")
        if base_inv["status"] != "ok":
            gaps.append({"path": path, "node_id": node_id, "reason": _REASON_DETAILS})
            continue
        removed_validators: list[str] = []
        for fn in _nodes(file_item, side="base", kinds={"function", "async_function"}):
            fn_qname = str(fn.get("qualified_name") or "")
            if not fn_qname.startswith(f"{qname}."):
                continue
            mname = fn_qname[len(qname) + 1:]
            if mname not in base_inv["validators"]:
                continue
            fn_start = fn.get("start_line")
            if isinstance(fn_start, int) and fn_start in set(fn.get("changed_lines") or []):
                val_meta = base_inv["validators"][mname]
                removed_validators.append(f"移除校验方法 @{val_meta['decorator']} {mname}")
        examined += 1
        if removed_validators:
            findings.append(_finding(
                VALIDATOR_WEAKENED_ID,
                f"Pydantic 模型 {qname} 的输入校验约束被移除或放宽：{'；'.join(removed_validators)}。",
                _base_evidence(
                    path,
                    base_cls,
                    impact_type="pr_intrinsic_risk",
                    model_name=qname,
                    weakened_constraints=removed_validators,
                ),
                "pr_intrinsic_risk",
            ))

    return findings, gaps, {"examined": examined, "gaps": gaps}


PYDANTIC_VALIDATOR_COLLECTORS = {
    VALIDATOR_WEAKENED_ID: _collect_validator_weakened,
}
