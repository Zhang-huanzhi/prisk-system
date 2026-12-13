"""DRF Auth expansion rules: authentication bypass, throttle bypass, and serializer read-only relaxation."""

from __future__ import annotations

import ast
import textwrap
from typing import Any

from ..ast.framework_bases import (
    NATIVE_SERIALIZER_BASES,
    classify_class_framework_bases,
)
from ..diff.path_classifier import classify_collaboration_path
from .base import (
    REASON_DETAILS as _REASON_DETAILS,
    REASON_FRAMEWORK as _REASON_FRAMEWORK,
    base_evidence as _base_evidence,
    expr_last_segment as _expr_last_segment,
    has_changed_lines as _changed,
    last_segment as _last_segment,
    make_finding as _finding,
    nodes_by_side as _nodes,
    parse_expr as _parse_expr,
    parse_statement as _parse_statement,
    record_path as _path,
)


AUTH_BYPASSED_ID = "auth.drf_authentication_bypassed"
THROTTLE_BYPASSED_ID = "auth.drf_throttle_bypassed"
SERIALIZER_READONLY_RELAXED_ID = "auth.drf_serializer_readonly_relaxed"

DRF_AUTH_EXTRA_RULE_IDS: frozenset[str] = frozenset({
    AUTH_BYPASSED_ID,
    THROTTLE_BYPASSED_ID,
    SERIALIZER_READONLY_RELAXED_ID,
})

_INHERENTLY_READ_ONLY_SERIALIZER_FIELDS: frozenset[str] = frozenset({
    "ReadOnlyField",
    "SerializerMethodField",
    "HiddenField",
})


def _is_test_file(file_item: dict[str, Any], path: str) -> bool:
    return file_item.get("role") == "test" or classify_collaboration_path(path) == "test"


def extract_action_keyword_expr(
    expression: str,
    keyword_name: str,
    *,
    truncated: bool,
) -> dict[str, Any]:
    """Inspect a ``@action(...)`` decorator expression for a specific keyword argument."""
    if truncated:
        return {"status": "unsupported"}
    tree = _parse_expr(expression)
    if tree is None:
        return {"status": "unsupported"}
    if not isinstance(tree, ast.Call) or _expr_last_segment(tree.func) != "action":
        return {"status": "other"}
    if any(kw.arg is None for kw in tree.keywords):
        return {"status": "unsupported"}
    for kw in tree.keywords:
        if kw.arg == keyword_name:
            try:
                text = ast.unparse(kw.value)
            except Exception:
                return {"status": "unsupported"}
            return {"status": "found", "value_ast": kw.value, "value_text": text}
    return {"status": "absent"}


def _classify_policy_list_ast(value: ast.AST | None) -> dict[str, Any]:
    if value is None:
        return {"status": "unsupported"}
    if isinstance(value, (ast.List, ast.Tuple)):
        if not value.elts:
            return {"status": "empty"}
        names: list[str] = []
        for element in value.elts:
            if isinstance(element, ast.Starred):
                return {"status": "unsupported"}
            name = _expr_last_segment(element)
            if name is None:
                return {"status": "unsupported"}
            names.append(name)
        return {"status": "non_empty", "names": names}
    return {"status": "unsupported"}


def _parse_policy_attr_or_decorator(
    segment: str,
    attr_name: str,
    *,
    truncated: bool,
) -> dict[str, Any]:
    if truncated:
        return {"status": "unsupported"}
    prepared = textwrap.dedent(segment).strip()
    if not prepared:
        return {"status": "unsupported"}
    expr = prepared[1:] if prepared.startswith("@") else prepared
    stmt = _parse_statement(expr)
    if isinstance(stmt, ast.Assign) and len(stmt.targets) == 1:
        target = stmt.targets[0]
        if isinstance(target, ast.Name) and target.id == attr_name:
            return _classify_policy_list_ast(stmt.value)
        return {"status": "other"}
    if isinstance(stmt, ast.AnnAssign) and isinstance(stmt.target, ast.Name):
        if stmt.target.id == attr_name:
            return _classify_policy_list_ast(stmt.value)
        return {"status": "other"}
    tree = _parse_expr(expr)
    if isinstance(tree, ast.Call) and _expr_last_segment(tree.func) == attr_name:
        if any(isinstance(arg, ast.Starred) for arg in tree.args) or any(kw.arg is None for kw in tree.keywords):
            return {"status": "unsupported"}
        if not tree.args:
            return {"status": "unsupported"}
        return _classify_policy_list_ast(tree.args[0])
    if isinstance(tree, (ast.List, ast.Tuple)):
        return _classify_policy_list_ast(tree)
    return {"status": "unsupported"}


def _collect_empty_policy(
    file_item: dict[str, Any],
    enabled: set[str],
    *,
    rule_id: str,
    attr_name: str,
    label: str,
) -> tuple[list[dict[str, Any]], list[dict[str, str]], dict[str, Any]]:
    if rule_id not in enabled:
        return [], [], {}
    path = _path(file_item)
    if _is_test_file(file_item, path):
        return [], [], {"examined": 0, "gaps": []}
    findings: list[dict[str, Any]] = []
    gaps: list[dict[str, str]] = []
    examined = 0

    def collect_forms(side: str) -> dict[str, dict[str, Any]]:
        found: dict[str, dict[str, Any]] = {}
        for node in _nodes(file_item, side=side, kind="field"):
            if str(node.get("name") or "") != attr_name:
                continue
            qname = str(node.get("qualified_name") or attr_name)
            found[f"field:{qname}"] = {
                "node": node,
                "surface": "class_attribute",
                "segment": str(node.get("source_segment") or ""),
            }
        for node in _nodes(file_item, side=side, kind="decorator"):
            details = node.get("details") if isinstance(node.get("details"), dict) else {}
            expression = str(details.get("expression") or node.get("source_segment") or "")
            dec_head = _last_segment(expression.split("(", 1)[0])
            owner = str(details.get("owner") or node.get("qualified_name") or "")
            if dec_head == attr_name:
                found[f"decorator:{owner}"] = {
                    "node": node,
                    "surface": "decorator",
                    "segment": expression,
                }
            elif dec_head == "action":
                extracted = extract_action_keyword_expr(
                    expression,
                    attr_name,
                    truncated=bool(node.get("source_segment_truncated")),
                )
                if extracted["status"] == "found":
                    found[f"action:{owner}"] = {
                        "node": node,
                        "surface": "action_decorator",
                        "segment": extracted["value_text"],
                    }
                elif extracted["status"] == "unsupported" and f"{attr_name}" in expression:
                    found[f"action:{owner}"] = {
                        "node": node,
                        "surface": "action_decorator",
                        "segment": expression,
                        "force_unsupported": True,
                    }
        return found

    base_forms = collect_forms("base")
    head_forms = collect_forms("head")

    for key, head in head_forms.items():
        node = head["node"]
        if not _changed(node):
            continue
        node_id = str(node.get("node_id") or "")
        if head.get("force_unsupported"):
            gaps.append({"path": path, "node_id": node_id, "reason": _REASON_DETAILS})
            continue
        head_classified = _parse_policy_attr_or_decorator(
            head["segment"],
            attr_name,
            truncated=bool(node.get("source_segment_truncated")),
        )
        if head_classified["status"] == "unsupported":
            gaps.append({"path": path, "node_id": node_id, "reason": _REASON_DETAILS})
            continue
        if head_classified["status"] == "other":
            continue

        base = base_forms.get(key)
        base_status = "absent"
        if base is not None:
            if base.get("force_unsupported"):
                gaps.append({"path": path, "node_id": node_id, "reason": _REASON_DETAILS})
                continue
            base_classified = _parse_policy_attr_or_decorator(
                base["segment"],
                attr_name,
                truncated=bool(base["node"].get("source_segment_truncated")),
            )
            if base_classified["status"] == "unsupported":
                gaps.append({"path": path, "node_id": node_id, "reason": _REASON_DETAILS})
                continue
            base_status = str(base_classified.get("status"))
            if base_classified["status"] == "empty" and head_classified["status"] == "empty":
                examined += 1
                continue

        examined += 1
        if head_classified["status"] != "empty":
            continue
        findings.append(_finding(
            rule_id,
            f"{attr_name} 被显式设为空列表/元组（{head['surface']}，base={base_status}），将跳过 DRF {label}管线。此线索不表示接口已被滥用。",
            _base_evidence(
                path,
                node,
                impact_type="external_impact",
                surface=head["surface"],
                attribute_name=attr_name,
                base_form=base_status,
                head_form="empty",
            ),
            "external_impact",
        ))
    return findings, gaps, {"examined": examined, "gaps": gaps}


def _collect_auth_bypassed(
    file_item: dict[str, Any],
    enabled: set[str],
) -> tuple[list[dict[str, Any]], list[dict[str, str]], dict[str, Any]]:
    return _collect_empty_policy(
        file_item,
        enabled,
        rule_id=AUTH_BYPASSED_ID,
        attr_name="authentication_classes",
        label="认证",
    )


def _collect_throttle_bypassed(
    file_item: dict[str, Any],
    enabled: set[str],
) -> tuple[list[dict[str, Any]], list[dict[str, str]], dict[str, Any]]:
    return _collect_empty_policy(
        file_item,
        enabled,
        rule_id=THROTTLE_BYPASSED_ID,
        attr_name="throttle_classes",
        label="限流",
    )


def _field_read_only_state(segment: str, *, truncated: bool) -> dict[str, Any]:
    if truncated:
        return {"status": "unsupported"}
    stmt = _parse_statement(segment)
    value = None
    if isinstance(stmt, ast.Assign) and len(stmt.targets) == 1:
        value = stmt.value
    elif isinstance(stmt, ast.AnnAssign):
        value = stmt.value
    if not isinstance(value, ast.Call):
        return {"status": "other"}
    if any(kw.arg is None for kw in value.keywords):
        return {"status": "unsupported"}
    for kw in value.keywords:
        if kw.arg == "read_only":
            if isinstance(kw.value, ast.Constant) and isinstance(kw.value.value, bool):
                return {"status": "ready", "read_only": kw.value.value}
            return {"status": "unsupported"}
    if _expr_last_segment(value.func) in _INHERENTLY_READ_ONLY_SERIALIZER_FIELDS:
        return {"status": "ready", "read_only": True}
    return {"status": "ready", "read_only": False}


def _parse_extra_kwargs_readonly(segment: str, *, truncated: bool) -> dict[str, Any]:
    if truncated:
        return {"status": "unsupported"}
    stmt = _parse_statement(segment)
    value = None
    if isinstance(stmt, ast.Assign) and len(stmt.targets) == 1:
        value = stmt.value
    elif isinstance(stmt, ast.AnnAssign):
        value = stmt.value
    if not isinstance(value, ast.Dict):
        return {"status": "unsupported"}
    readonly_fields: set[str] = set()
    for key, val in zip(value.keys, value.values):
        if key is None:
            return {"status": "unsupported"}
        if not (isinstance(key, ast.Constant) and isinstance(key.value, str)):
            return {"status": "unsupported"}
        if not isinstance(val, ast.Dict):
            return {"status": "unsupported"}
        for sub_k, sub_v in zip(val.keys, val.values):
            if sub_k is None:
                return {"status": "unsupported"}
            if isinstance(sub_k, ast.Constant) and sub_k.value == "read_only":
                if isinstance(sub_v, ast.Constant) and isinstance(sub_v.value, bool):
                    if sub_v.value is True:
                        readonly_fields.add(key.value)
                else:
                    return {"status": "unsupported"}
    return {"status": "ready", "readonly_fields": readonly_fields}


def _collect_serializer_readonly_relaxed(
    file_item: dict[str, Any],
    enabled: set[str],
) -> tuple[list[dict[str, Any]], list[dict[str, str]], dict[str, Any]]:
    if SERIALIZER_READONLY_RELAXED_ID not in enabled:
        return [], [], {}
    path = _path(file_item)
    findings: list[dict[str, Any]] = []
    gaps: list[dict[str, str]] = []
    examined = 0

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
    head_fields = {
        str(node.get("qualified_name") or ""): node
        for node in _nodes(file_item, side="head", kind="field")
    }

    # 1. Explicit serializer field: read_only=True -> False or omitted
    for qname, head_node in head_fields.items():
        if not _changed(head_node):
            continue
        if "." not in qname:
            continue
        details = head_node.get("details") if isinstance(head_node.get("details"), dict) else {}
        if details.get("meta_option"):
            continue
        base_node = base_fields.get(qname)
        if base_node is None:
            continue
        owner = qname.rsplit(".", 1)[0]
        head_klass = head_classes.get(owner)
        if head_klass is None or owner not in base_classes:
            continue
        status = classify_class_framework_bases(head_klass, NATIVE_SERIALIZER_BASES)
        node_id = str(head_node.get("node_id") or "")
        if status["status"] == "framework":
            gaps.append({"path": path, "node_id": node_id, "reason": _REASON_FRAMEWORK})
            continue
        if status["status"] != "applicable":
            continue

        base_ro = _field_read_only_state(
            str(base_node.get("source_segment") or ""),
            truncated=bool(base_node.get("source_segment_truncated")),
        )
        head_ro = _field_read_only_state(
            str(head_node.get("source_segment") or ""),
            truncated=bool(head_node.get("source_segment_truncated")),
        )
        if base_ro["status"] == "unsupported" or head_ro["status"] == "unsupported":
            gaps.append({"path": path, "node_id": node_id, "reason": _REASON_DETAILS})
            continue
        if base_ro["status"] != "ready" or head_ro["status"] != "ready":
            continue
        examined += 1
        if base_ro["read_only"] is True and head_ro["read_only"] is False:
            findings.append(_finding(
                SERIALIZER_READONLY_RELAXED_ID,
                f"序列化器 {owner} 字段 {head_node.get('name')} 撤销了 read_only=True 保护，客户端可能直接写入该字段。",
                _base_evidence(
                    path,
                    head_node,
                    impact_type="external_impact",
                    class_name=owner,
                    field_name=head_node.get("name"),
                    relaxation_surface="field_kwarg",
                ),
                "external_impact",
            ))

    # 2. Meta.read_only_fields & Meta.extra_kwargs
    for meta_owner, head_meta in head_classes.items():
        if not meta_owner.endswith(".Meta"):
            continue
        if meta_owner not in base_classes:
            continue
        parent = meta_owner.rsplit(".", 1)[0]
        parent_head = head_classes.get(parent)
        if parent_head is None or parent not in base_classes:
            continue
        status = classify_class_framework_bases(parent_head, NATIVE_SERIALIZER_BASES)
        if status["status"] == "framework":
            if _changed(head_meta) or _changed(parent_head):
                gaps.append({"path": path, "node_id": str(head_meta.get("node_id") or ""), "reason": _REASON_FRAMEWORK})
            continue
        if status["status"] != "applicable":
            continue

        # 2a. Meta.read_only_fields
        ro_key = f"{meta_owner}.read_only_fields"
        base_ro_node = base_fields.get(ro_key)
        head_ro_node = head_fields.get(ro_key)
        if base_ro_node is not None and (
            _changed(base_ro_node) or (head_ro_node is not None and _changed(head_ro_node))
        ):
            probe = head_ro_node or base_ro_node
            node_id = str(probe.get("node_id") or "")
            base_det = base_ro_node.get("details") if isinstance(base_ro_node.get("details"), dict) else {}
            head_det = (head_ro_node or {}).get("details") if isinstance((head_ro_node or {}).get("details"), dict) else {}
            if (
                bool(base_ro_node.get("source_segment_truncated"))
                or bool(head_ro_node and head_ro_node.get("source_segment_truncated"))
                or base_det.get("meta_list_readable") is False
                or (head_ro_node is not None and head_det.get("meta_list_readable") is False)
            ):
                gaps.append({"path": path, "node_id": node_id, "reason": _REASON_DETAILS})
            elif base_det.get("meta_list_kind") == "all":
                examined += 1
                if head_ro_node is None or head_det.get("meta_list_kind") != "all":
                    findings.append(_finding(
                        SERIALIZER_READONLY_RELAXED_ID,
                        f"序列化器 {parent} 的 Meta.read_only_fields 从 '__all__' 放宽，原有字段可能变为可写。",
                        _base_evidence(
                            path,
                            probe,
                            impact_type="external_impact",
                            class_name=parent,
                            field_name="__all__",
                            relaxation_surface="meta_read_only_fields",
                        ),
                        "external_impact",
                    ))
            else:
                base_members = set(base_det.get("meta_list_members") or [])
                head_members = (
                    set(head_det.get("meta_list_members") or [])
                    if head_ro_node is not None and head_det.get("meta_list_kind") != "all"
                    else (base_members if head_det.get("meta_list_kind") == "all" else set())
                )
                removed = sorted(base_members - head_members)
                if not removed:
                    examined += 1
                else:
                    for field_name in removed:
                        examined += 1
                        findings.append(_finding(
                            SERIALIZER_READONLY_RELAXED_ID,
                            f"序列化器 {parent} 的 Meta.read_only_fields 移除字段 {field_name}，该字段可能变为可写。",
                            _base_evidence(
                                path,
                                probe,
                                impact_type="external_impact",
                                class_name=parent,
                                field_name=field_name,
                                relaxation_surface="meta_read_only_fields",
                            ),
                            "external_impact",
                        ))

        # 2b. Meta.extra_kwargs
        ek_key = f"{meta_owner}.extra_kwargs"
        base_ek_node = base_fields.get(ek_key)
        head_ek_node = head_fields.get(ek_key)
        if base_ek_node is not None and (
            _changed(base_ek_node) or (head_ek_node is not None and _changed(head_ek_node))
        ):
            probe = head_ek_node or base_ek_node
            node_id = str(probe.get("node_id") or "")
            base_ek = _parse_extra_kwargs_readonly(
                str(base_ek_node.get("source_segment") or ""),
                truncated=bool(base_ek_node.get("source_segment_truncated")),
            )
            head_ek = (
                _parse_extra_kwargs_readonly(
                    str(head_ek_node.get("source_segment") or ""),
                    truncated=bool(head_ek_node.get("source_segment_truncated")),
                )
                if head_ek_node is not None
                else {"status": "ready", "readonly_fields": set()}
            )
            if base_ek["status"] != "ready" or head_ek["status"] != "ready":
                gaps.append({"path": path, "node_id": node_id, "reason": _REASON_DETAILS})
            else:
                removed_ek = sorted(base_ek["readonly_fields"] - head_ek["readonly_fields"])
                if not removed_ek:
                    examined += 1
                else:
                    for field_name in removed_ek:
                        examined += 1
                        findings.append(_finding(
                            SERIALIZER_READONLY_RELAXED_ID,
                            f"序列化器 {parent} 的 Meta.extra_kwargs 撤销字段 {field_name} 的 read_only=True 保护。",
                            _base_evidence(
                                path,
                                probe,
                                impact_type="external_impact",
                                class_name=parent,
                                field_name=field_name,
                                relaxation_surface="meta_extra_kwargs",
                            ),
                            "external_impact",
                        ))

    return findings, gaps, {"examined": examined, "gaps": gaps}


DRF_AUTH_EXTRA_COLLECTORS = {
    AUTH_BYPASSED_ID: _collect_auth_bypassed,
    THROTTLE_BYPASSED_ID: _collect_throttle_bypassed,
    SERIALIZER_READONLY_RELAXED_ID: _collect_serializer_readonly_relaxed,
}
