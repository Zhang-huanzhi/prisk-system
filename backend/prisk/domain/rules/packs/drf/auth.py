"""DRF pack auth rules and AllowAny/empty permission_classes GatekeeperHook."""

from __future__ import annotations

import ast
import re
import textwrap
from typing import Any

from ....ast.framework_bases import (
    NATIVE_QUERYSET_VIEW_BASES,
    NATIVE_VIEWSET_BASES,
    classify_class_framework_bases,
)
from ...core.base import (
    REASON_DETAILS as _REASON_DETAILS,
    REASON_FRAMEWORK as _REASON_FRAMEWORK,
    base_evidence as _base_evidence,
    expr_last_segment as _expr_last_segment,
    has_changed_lines as _changed,
    is_test_file as _is_test_file,
    last_segment as _last_segment,
    make_finding as _finding,
    nodes_by_side as _nodes,
    parse_expr as _parse_expr,
    parse_module as _parse_module,
    parse_statement as _parse_statement,
    record_path as _path,
)


PERMISSION_RULE_ID = "auth.drf_permission_policy_downgrade"
DECORATOR_REMOVED_ID = "auth.drf_permission_decorator_removed"
QUERYSET_BYPASS_ID = "auth.drf_queryset_scope_tighten_bypassed"
AUTH_BYPASSED_ID = "auth.drf_authentication_bypassed"
THROTTLE_BYPASSED_ID = "auth.drf_throttle_bypassed"

_PERM_DECORATORS = frozenset({
    "permission_classes",
    "login_required",
    "permission_required",
    "user_passes_test",
    "staff_member_required",
})
_OBJECTS_ALL_TRAILING = frozenset({
    "select_related", "prefetch_related", "order_by", "only", "defer", "distinct", "using",
})
_ALLOW_ANY = re.compile(r"\bAllowAny\b")
_EMPTY_PERMISSION = re.compile(
    r"permission_classes\s*=\s*\[\s*\]|permission_classes\s*=\s*\(\s*\)|@permission_classes\(\s*\[\s*\]\s*\)|@permission_classes\(\s*\(\s*\)\s*\)"
)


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


def _permission_form(segment: str, *, truncated: bool) -> dict[str, Any]:
    if truncated:
        return {"status": "unsupported"}
    prepared = textwrap.dedent(segment).strip()
    if not prepared:
        return {"status": "unsupported"}
    # decorator form @permission_classes(...)
    expr = prepared[1:] if prepared.startswith("@") else prepared
    tree_stmt = _parse_statement(expr if "=" in expr else f"permission_classes = {expr}" if expr.startswith(("[", "(")) else expr)
    value = None
    if isinstance(tree_stmt, ast.Assign) and len(tree_stmt.targets) == 1:
        target = tree_stmt.targets[0]
        if isinstance(target, ast.Name) and target.id != "permission_classes":
            return {"status": "examined"}
        value = tree_stmt.value
    elif isinstance(tree_stmt, ast.AnnAssign) and isinstance(tree_stmt.target, ast.Name):
        if tree_stmt.target.id != "permission_classes":
            return {"status": "examined"}
        value = tree_stmt.value
    else:
        tree = _parse_expr(expr)
        if isinstance(tree, ast.Call) and _expr_last_segment(tree.func) == "permission_classes":
            if not tree.args:
                return {"status": "unsupported"}
            value = tree.args[0]
        elif isinstance(tree, (ast.List, ast.Tuple, ast.Name, ast.Attribute)):
            value = tree
        else:
            return {"status": "unsupported"}
    if value is None:
        return {"status": "unsupported"}
    if isinstance(value, (ast.List, ast.Tuple)) and not value.elts:
        return {"status": "downgrade", "form": "empty"}
    elements = value.elts if isinstance(value, (ast.List, ast.Tuple)) else [value]
    names: list[str] = []
    for element in elements:
        if isinstance(element, (ast.BitOr, ast.BitAnd, ast.UnaryOp)):
            return {"status": "framework"}
        name = _expr_last_segment(element)
        if name is None:
            return {"status": "unsupported"}
        names.append(name)
    if names == ["AllowAny"]:
        return {"status": "downgrade", "form": "AllowAny"}
    if any(name == "AllowAny" for name in names) and len(names) > 1:
        return {"status": "framework"}
    # unknown custom names are not AllowAny equivalents
    if names and all(name != "AllowAny" for name in names):
        # PublicRead etc. cannot be proven equal to AllowAny
        if any(name not in {"IsAuthenticated", "IsAdminUser", "IsAuthenticatedOrReadOnly", "DjangoModelPermissions", "DjangoObjectPermissions"} for name in names):
            # still not a downgrade form for this rule; examined unless it's a known non-AllowAny
            return {"status": "examined", "form": ",".join(names)}
        return {"status": "examined", "form": ",".join(names)}
    return {"status": "examined", "form": ",".join(names)}


def _collect_permission(file_item: dict[str, Any], enabled: set[str]) -> tuple[list, list, dict]:
    if PERMISSION_RULE_ID not in enabled:
        return [], [], {}
    path = _path(file_item)
    findings: list[dict[str, Any]] = []
    gaps: list[dict[str, str]] = []
    examined = 0

    def forms(side: str) -> dict[str, dict[str, Any]]:
        found: dict[str, dict[str, Any]] = {}
        for node in _nodes(file_item, side=side, kind="field"):
            name = str(node.get("name") or "")
            if name != "permission_classes":
                continue
            qname = str(node.get("qualified_name") or name)
            found[qname] = {"node": node, "segment": str(node.get("source_segment") or "")}
        for node in _nodes(file_item, side=side, kind="decorator"):
            details = node.get("details") if isinstance(node.get("details"), dict) else {}
            expression = str(details.get("expression") or node.get("source_segment") or "")
            dec_head = _last_segment(expression.split("(", 1)[0])
            owner = str(details.get("owner") or node.get("qualified_name") or "")
            if dec_head == "permission_classes":
                found[f"decorator:{owner}"] = {"node": node, "segment": expression}
            elif dec_head == "action":
                extracted = extract_action_keyword_expr(
                    expression,
                    "permission_classes",
                    truncated=bool(node.get("source_segment_truncated")),
                )
                if extracted["status"] == "found":
                    found[f"action:{owner}"] = {
                        "node": node,
                        "segment": f"permission_classes = {extracted['value_text']}",
                    }
                elif extracted["status"] == "unsupported" and "permission_classes" in expression:
                    found[f"action:{owner}"] = {"node": node, "segment": expression, "force_unsupported": True}
        return found

    base_forms = forms("base")
    head_forms = forms("head")
    for key, head in head_forms.items():
        node = head["node"]
        if not _changed(node):
            continue
        node_id = str(node.get("node_id") or "")
        if head.get("force_unsupported"):
            gaps.append({"path": path, "node_id": node_id, "reason": _REASON_DETAILS})
            continue
        truncated = bool(node.get("source_segment_truncated"))
        head_form = _permission_form(head["segment"], truncated=truncated)
        if head_form["status"] == "unsupported":
            gaps.append({"path": path, "node_id": node_id, "reason": _REASON_DETAILS})
            continue
        if head_form["status"] == "framework":
            gaps.append({"path": path, "node_id": node_id, "reason": _REASON_FRAMEWORK})
            continue
        examined += 1
        if head_form["status"] != "downgrade":
            continue
        base = base_forms.get(key)
        base_status = "absent"
        if base is not None:
            base_form = _permission_form(base["segment"], truncated=bool(base["node"].get("source_segment_truncated")))
            if base_form["status"] == "unsupported":
                gaps.append({"path": path, "node_id": node_id, "reason": _REASON_DETAILS})
                continue
            if base_form["status"] == "framework":
                gaps.append({"path": path, "node_id": node_id, "reason": _REASON_FRAMEWORK})
                continue
            if base_form.get("status") == "downgrade" and base_form.get("form") == head_form.get("form"):
                continue
            base_status = str(base_form.get("form") or base_form.get("status"))
        findings.append(_finding(
            PERMISSION_RULE_ID,
            f"permission_classes 变为 {head_form.get('form')}（base={base_status}）。此线索只表示显式降级声明，不表示请求已匿名可写。",
            _base_evidence(
                path, node,
                impact_type="external_impact",
                head_form=head_form.get("form"),
                base_form=base_status,
            ),
            "external_impact",
        ))
    return findings, gaps, {"examined": examined, "gaps": gaps}


def _decorator_name(expression: str) -> str | None:
    text = expression.strip()
    if text.startswith("@"):
        text = text[1:]
    return _last_segment(text.split("(", 1)[0])


def _file_has_permission_classes_assign(file_item: dict[str, Any]) -> bool:
    for node in _nodes(file_item, side="head", kind="field"):
        if str(node.get("name") or "") == "permission_classes":
            return True
    for node in _nodes(file_item, side="head", kind="function") + _nodes(file_item, side="head", kind="class"):
        segment = str(node.get("source_segment") or "")
        if re.search(r"\bpermission_classes\s*=", segment):
            return True
    return False


def _head_fully_visible(file_item: dict[str, Any]) -> bool:
    """True only when every head line is an added line.

    structure extraction keeps only nodes that intersect changed lines (structure._map_nodes),
    and detectors never receive the head source. The head module node spans
    1..line_count, so its changed_lines covering that range means no unchanged
    head line, and therefore no invisible node, exists.
    """
    parse_status = file_item.get("parse_status") if isinstance(file_item.get("parse_status"), dict) else {}
    if parse_status.get("head") != "ok":
        return False
    for node in _nodes(file_item, side="head", kind="module"):
        end_line = node.get("end_line")
        changed = node.get("changed_lines")
        if not isinstance(end_line, int) or not isinstance(changed, list):
            return False
        return set(range(1, end_line + 1)) <= {line for line in changed if isinstance(line, int)}
    return False


def _module_permission_classes_flag(file_item: dict[str, Any]) -> bool | None:
    """Read whole-file permission_classes assignment metadata from the head module node when recorded."""
    parse_status = file_item.get("parse_status") if isinstance(file_item.get("parse_status"), dict) else {}
    if parse_status.get("head") != "ok":
        return None
    for node in _nodes(file_item, side="head", kind="module"):
        details = node.get("details") if isinstance(node.get("details"), dict) else {}
        flag = details.get("has_permission_classes_assign")
        if isinstance(flag, bool):
            return flag
    return None


def _collect_decorator_removed(file_item: dict[str, Any], enabled: set[str]) -> tuple[list, list, dict]:
    if DECORATOR_REMOVED_ID not in enabled:
        return [], [], {}
    path = _path(file_item)
    findings: list[dict[str, Any]] = []
    gaps: list[dict[str, str]] = []
    examined = 0
    module_flag = _module_permission_classes_flag(file_item)
    if module_flag is not None:
        suppress = module_flag or _file_has_permission_classes_assign(file_item)
        fully_visible = True
    else:
        suppress = _file_has_permission_classes_assign(file_item)
        fully_visible = _head_fully_visible(file_item)
    head_owners = {
        str(node.get("qualified_name") or node.get("name") or "")
        for node in _nodes(file_item, side="head", kind="function") + _nodes(file_item, side="head", kind="class")
    }
    # An owner absent from head nodes may simply be unchanged (structure extraction only keeps
    # changed nodes). Treat it as removed only when its base node was deleted
    # line for line.
    removed_owners: set[str] = set()
    for node in _nodes(file_item, side="base", kind="function") + _nodes(file_item, side="base", kind="class"):
        name = str(node.get("qualified_name") or node.get("name") or "")
        start, end = node.get("start_line"), node.get("end_line")
        changed = node.get("changed_lines")
        if (
            name not in head_owners
            and isinstance(start, int)
            and isinstance(end, int)
            and isinstance(changed, list)
            and set(range(start, end + 1)) <= set(changed)
        ):
            removed_owners.add(name)
    for node in _nodes(file_item, side="base", kind="decorator"):
        if not _changed(node):
            continue
        details = node.get("details") if isinstance(node.get("details"), dict) else {}
        expression = str(details.get("expression") or node.get("source_segment") or "").strip()
        owner = str(details.get("owner") or "")
        node_id = str(node.get("node_id") or "")
        if owner and owner in removed_owners:
            continue
        if bool(node.get("source_segment_truncated")):
            gaps.append({"path": path, "node_id": node_id, "reason": _REASON_DETAILS})
            continue
        name = _decorator_name(expression)
        if name is None:
            gaps.append({"path": path, "node_id": node_id, "reason": _REASON_DETAILS})
            continue
        if name not in _PERM_DECORATORS:
            examined += 1
            continue
        still_present = False
        for head in _nodes(file_item, side="head", kind="decorator"):
            head_details = head.get("details") if isinstance(head.get("details"), dict) else {}
            if str(head_details.get("owner") or "") != owner:
                continue
            if str(head_details.get("expression") or head.get("source_segment") or "").strip() == expression:
                still_present = True
                break
        if still_present:
            examined += 1
            continue
        if suppress:
            gaps.append({"path": path, "node_id": node_id, "reason": _REASON_FRAMEWORK})
            continue
        if not fully_visible:
            # An unchanged `permission_classes = ...` elsewhere in head would be
            # invisible, so the card's same-file suppression cannot be ruled out.
            gaps.append({"path": path, "node_id": node_id, "reason": _REASON_DETAILS})
            continue
        examined += 1
        findings.append(_finding(
            DECORATOR_REMOVED_ID,
            f"所有者 {owner or 'unknown'} 移除装饰器 {expression}。此线索只表示声明消失，不表示请求已越权。",
            _base_evidence(
                path, node,
                impact_type="external_impact",
                owner=owner,
                decorator_expression=expression,
                decorator_name=name,
            ),
            "external_impact",
        ))
    return findings, gaps, {"examined": examined, "gaps": gaps}


def _is_objects_all_call(node: ast.AST) -> dict[str, Any]:
    current = node
    trailing: list[str] = []
    while isinstance(current, ast.Call):
        func = current.func
        if not isinstance(func, ast.Attribute):
            return {"status": "other"}
        trailing.append(func.attr)
        current = func.value
        if func.attr == "all":
            break
    else:
        return {"status": "other"}
    if not isinstance(current, ast.Attribute) or current.attr != "objects":
        return {"status": "other"}
    after_methods = list(reversed(trailing[:-1]))
    for method in after_methods:
        if method in {"filter", "exclude", "none"}:
            return {"status": "filtered"}
        if method not in _OBJECTS_ALL_TRAILING:
            return {"status": "framework", "method": method}
    return {"status": "objects_all"}


def _return_forms(segment: str, *, truncated: bool) -> dict[str, Any]:
    if truncated:
        return {"status": "unsupported"}
    tree = _parse_module(segment)
    if tree is None:
        return {"status": "unsupported"}
    returns: list[ast.AST] = []
    if len(tree.body) == 1 and isinstance(tree.body[0], (ast.FunctionDef, ast.AsyncFunctionDef)):
        for child in tree.body[0].body:
            if isinstance(child, ast.Return) and child.value is not None:
                returns.append(child.value)
            else:
                for sub in ast.walk(child):
                    if isinstance(sub, ast.Return) and sub.value is not None:
                        returns.append(sub.value)
    else:
        for sub in ast.walk(tree):
            if isinstance(sub, ast.Return) and sub.value is not None:
                returns.append(sub.value)
    if not returns:
        return {"status": "unsupported"}
    forms = [_is_objects_all_call(item) for item in returns]
    if any(item["status"] == "framework" for item in forms):
        return {"status": "framework"}
    if any(item["status"] == "objects_all" for item in forms):
        return {"status": "objects_all"}
    if any(item["status"] == "filtered" for item in forms):
        return {"status": "filtered"}
    return {"status": "other"}


def _has_super_get_queryset(segment: str, *, truncated: bool) -> bool | None:
    if truncated:
        return None
    tree = _parse_module(segment)
    if tree is None:
        return None
    for node in ast.walk(tree):
        if not isinstance(node, ast.Call):
            continue
        func = node.func
        if not isinstance(func, ast.Attribute) or func.attr != "get_queryset":
            continue
        try:
            text = ast.unparse(func.value)
        except Exception:
            return None
        if text.startswith("super"):
            return True
    return False


def _class_viewset_status(klass: dict[str, Any]) -> dict[str, Any]:
    return classify_class_framework_bases(klass, NATIVE_QUERYSET_VIEW_BASES)


def _collect_queryset_bypass(file_item: dict[str, Any], enabled: set[str]) -> tuple[list, list, dict]:
    if QUERYSET_BYPASS_ID not in enabled:
        return [], [], {}
    path = _path(file_item)
    if _is_test_file(file_item, path):
        return [], [], {"examined": 0, "gaps": []}
    findings: list[dict[str, Any]] = []
    gaps: list[dict[str, str]] = []
    examined = 0

    classes: dict[str, dict[str, Any]] = {}
    for side in ("base", "head"):
        for klass in _nodes(file_item, side=side, kind="class"):
            name = str(klass.get("qualified_name") or klass.get("name") or "")
            classes.setdefault(name, {})[side] = klass
    methods: dict[str, dict[str, Any]] = {}
    for side in ("base", "head"):
        for func in _nodes(file_item, side=side, kind="function"):
            qname = str(func.get("qualified_name") or "")
            if not qname.endswith(".get_queryset"):
                continue
            methods.setdefault(qname, {})[side] = func

    for qname, sides in methods.items():
        owner = qname.rsplit(".", 1)[0]
        head = sides.get("head")
        base = sides.get("base")
        if head is None or not _changed(head):
            continue
        klass = (classes.get(owner) or {}).get("head") or (classes.get(owner) or {}).get("base")
        if klass is None:
            gaps.append({"path": path, "node_id": str(head.get("node_id") or ""), "reason": _REASON_FRAMEWORK})
            continue
        status = _class_viewset_status(klass)
        node_id = str(head.get("node_id") or "")
        if status["status"] == "framework":
            gaps.append({"path": path, "node_id": node_id, "reason": _REASON_FRAMEWORK})
            continue
        if status["status"] != "applicable":
            continue
        head_form = _return_forms(
            str(head.get("source_segment") or ""),
            truncated=bool(head.get("source_segment_truncated")),
        )
        if head_form["status"] == "unsupported":
            gaps.append({"path": path, "node_id": node_id, "reason": _REASON_DETAILS})
            continue
        if head_form["status"] == "framework":
            gaps.append({"path": path, "node_id": node_id, "reason": _REASON_FRAMEWORK})
            continue
        base_form = None
        base_status = "absent"
        if base is not None:
            base_form = _return_forms(
                str(base.get("source_segment") or ""),
                truncated=bool(base.get("source_segment_truncated")),
            )
            if base_form["status"] == "unsupported":
                gaps.append({"path": path, "node_id": node_id, "reason": _REASON_DETAILS})
                continue
            if base_form["status"] == "framework":
                gaps.append({"path": path, "node_id": node_id, "reason": _REASON_FRAMEWORK})
                continue
            base_status = str(base_form.get("status"))
        super_removed = False
        if base is not None:
            base_super = _has_super_get_queryset(
                str(base.get("source_segment") or ""),
                truncated=bool(base.get("source_segment_truncated")),
            )
            head_super = _has_super_get_queryset(
                str(head.get("source_segment") or ""),
                truncated=bool(head.get("source_segment_truncated")),
            )
            if base_super is True and head_super is False:
                super_removed = True
            base_seg = str(base.get("source_segment") or "")
            head_seg = str(head.get("source_segment") or "")
            if "restrict_queryset" in base_seg and "restrict_queryset" not in head_seg:
                if head_form["status"] != "objects_all":
                    gaps.append({"path": path, "node_id": node_id, "reason": _REASON_FRAMEWORK})
                    continue
        if head_form["status"] != "objects_all":
            if super_removed:
                gaps.append({"path": path, "node_id": node_id, "reason": _REASON_FRAMEWORK})
                continue
            examined += 1
            continue
        if base_form is not None and base_form.get("status") == "objects_all":
            examined += 1
            continue
        examined += 1
        evidence_extra: dict[str, Any] = {
            "impact_type": "external_impact",
            "class_name": owner,
            "return_form": "objects_all",
            "base_method": base_status,
        }
        if super_removed:
            evidence_extra["super_removed"] = True
        matched_bases = status.get("bases") or set()
        subject_label = "ViewSet" if (matched_bases & NATIVE_VIEWSET_BASES) else "DRF 视图"
        findings.append(_finding(
            QUERYSET_BYPASS_ID,
            f"{subject_label} {owner} 的 get_queryset 返回未过滤 objects.all。此线索不表示行已对外可见。",
            _base_evidence(path, head, **evidence_extra),
            "external_impact",
        ))
    return findings, gaps, {"examined": examined, "gaps": gaps}


class DrfPermissionPolicyHook:
    """Structural GatekeeperHook for permission_classes / @permission_classes AllowAny or empty list."""

    rule_id = PERMISSION_RULE_ID

    def detect(self, structure_or_report: dict[str, Any]) -> list[dict[str, str]]:
        hits: list[dict[str, str]] = []
        for file_item in structure_or_report.get("files") or []:
            if not isinstance(file_item, dict):
                continue
            path = str(file_item.get("path") or file_item.get("new_path") or file_item.get("old_path") or "")
            for node in file_item.get("nodes") or []:
                if not isinstance(node, dict) or node.get("side") not in {None, "head"}:
                    continue
                if not node.get("changed_lines"):
                    continue
                segment_text = node.get("source_segment")
                if isinstance(segment_text, str) and (
                    _ALLOW_ANY.search(segment_text) or _EMPTY_PERMISSION.search(segment_text)
                ):
                    if "permission_classes" in segment_text or "@permission_classes" in segment_text:
                        hits.append({
                            "rule_id": self.rule_id,
                            "path": path,
                            "node_id": str(node.get("node_id") or ""),
                            "operation": "AllowAny_or_empty",
                        })
        return hits


DRF_AUTH_COLLECTORS = {
    PERMISSION_RULE_ID: _collect_permission,
    DECORATOR_REMOVED_ID: _collect_decorator_removed,
    QUERYSET_BYPASS_ID: _collect_queryset_bypass,
    AUTH_BYPASSED_ID: _collect_auth_bypassed,
    THROTTLE_BYPASSED_ID: _collect_throttle_bypassed,
}
