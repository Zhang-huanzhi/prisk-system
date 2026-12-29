"""Python pack quality & maintainability rules (7 smell-trace rules + mutable default argument)."""

from __future__ import annotations

import ast
import re
import textwrap
from typing import Any

from ....ast.extractor import (
    container_kind as _container_kind,
    exception_type_names as _exception_type_names,
    expr_text as _expr_text,
    literal_facts as _literal_facts,
)
from ....ast.framework_bases import (
    DJANGO_DECLARATIVE_CLASS_ATTRS,
    MIGRATION_DECLARATIVE_ATTRS,
    MODULE_DECLARATIVE_CONTAINER_NAMES,
    NATIVE_PYDANTIC_MODEL_BASES,
    NATIVE_PYDANTIC_SETTINGS_BASES,
    classify_class_framework_bases,
)
from ....diff.path_classifier import classify_collaboration_path
from ...core.base import (
    REASON_DETAILS as _REASON_DETAILS,
    base_evidence as _batch_evidence,
    has_changed_lines as _batch_changed,
    is_migrations_path as _is_migrations_path,
    lookup_rule_meta as _lookup_rule_meta,
    make_finding as _batch_finding,
    nodes_by_side as _batch_nodes,
    record_path as _batch_path,
)


MUTABLE_DEFAULT_ID = "code.mutable_default_argument"

SMELL_TRACE_RULE_IDS: frozenset[str] = frozenset({
    "code.swallowed_exception",
    "code.bare_exception",
    "code.dynamic_execution",
    "code.unmanaged_open",
    "code.deep_control_flow",
    "code.hardcoded_secret",
    "code.global_mutable_state",
})


BROAD_HANDLER_NAMES = ("bare", "BaseException")
DYNAMIC_CALLEES = ("eval", "exec")
OPEN_CALLEE = "open"
CONTROL_FLOW_DEPTH_THRESHOLD = 4
CONTROL_FLOW_KINDS = frozenset({"if", "for", "async_for", "while", "with", "async_with", "try", "try_star"})
# Card constants. These are not runtime configuration.
CREDENTIAL_BINDING_NAMES = frozenset({
    "password",
    "passwd",
    "secret",
    "token",
    "api_key",
    "apikey",
    "access_key",
    "private_key",
    "client_secret",
    "auth_token",
    "secret_key",
})
SECRET_PLACEHOLDERS = frozenset({
    "password",
    "passwd",
    "secret",
    "token",
    "changeme",
    "placeholder",
    "example",
    "xxx",
    "redacted",
    "todo",
    "test",
    "dummy",
    "none",
    "null",
    "default",
    "fixme",
    "sample",
    "your-secret",
    "your_secret",
})
SECRET_LITERAL_MIN_LENGTH = 8
BINDING_FORMS = frozenset({
    "name_assignment",
    "attribute_assignment",
    "keyword_argument",
    "parameter_default",
})
MUTABLE_VALUE_KINDS = frozenset({
    "list_display",
    "dict_display",
    "set_display",
    "list_call",
    "dict_call",
    "set_call",
})
_BINDING_FORM_LABELS = {
    "name_assignment": "直接名称赋值",
    "attribute_assignment": "属性赋值",
    "keyword_argument": "关键字参数",
    "parameter_default": "参数默认值",
}


_IDENTIFIER = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*$")
_MISSING = object()
_SWALLOWED_MESSAGE = (
    "异常处理分支的处理体只有 pass。"
    "此线索只要求复核是否有意忽略异常，不判断故障是否发生。"
)


def _broad_names(names: list[str]) -> list[str]:
    found: list[str] = []
    for name in names:
        if name in BROAD_HANDLER_NAMES and name not in found:
            found.append(name)
    return found


def _bare_message(broad: list[str]) -> str:
    if broad == ["bare"]:
        return (
            "捕获形式为裸 except:。"
            "裸 except 等价于捕获 BaseException，会捕获 KeyboardInterrupt 和 SystemExit。"
            "此线索只要求复核，不判断缺陷。"
        )
    if broad == ["Exception"]:
        return (
            "捕获形式为 Exception。"
            "except Exception 不会捕获 KeyboardInterrupt 和 SystemExit。"
            "此线索只要求复核，不判断缺陷。"
        )
    if broad == ["BaseException"]:
        return (
            "捕获形式为 BaseException。"
            "except BaseException 会捕获 KeyboardInterrupt 和 SystemExit。"
            "此线索只要求复核，不判断缺陷。"
        )
    shown = "、".join(broad)
    return (
        f"捕获形式包含 {shown}。"
        "同一异常分支只生成一条线索；裸 except 与 BaseException 会捕获 KeyboardInterrupt 和 SystemExit。"
        "except Exception 不是本规则的 Hit。此线索只要求复核，不判断缺陷。"
    )


def _dynamic_message(name: str) -> str:
    return (
        f"直接调用 {name}。"
        "此线索只报告函数位置上的直接名称，不判断输入是否不可信，也不表示代码已经执行。"
        "compile 不在本规则范围内。"
    )


def _open_message(*, form: str = "direct_open") -> str:
    if form == "path_open":
        lead = "调用 Path(...).open，且该调用不是 with 或 async with 的上下文表达式。"
    else:
        lead = "直接调用 open，且该调用不是 with 或 async with 的上下文表达式。"
    return (
        lead
        + "此线索只要求复核资源关闭路径，不判断泄漏已经发生。"
        + "io.open、builtins.open 以及接收者不是 Path(...) 调用的属性 open 不在本规则 Hit 内。"
    )


def _secret_message(name: str, form: str, length: int) -> str:
    label = _BINDING_FORM_LABELS.get(form, form)
    return (
        f"绑定 {name}（{label}）的值是长度为 {length} 的 str 字面量。"
        "此线索只要求复核它是示例、测试夹具还是仓库中的字面量，不表示秘密已经确认，也不表示存在漏洞。"
    )


def _mutable_message(form: str, targets: list[str]) -> str:
    shown = "、".join(targets) if targets else "未命名绑定"
    if form == "global_statement":
        return (
            f"函数体内的 global 语句声明了 {shown}。"
            "此线索只表示重新绑定模块级名字，不要求随后的值是可变对象，也不判断已经发生串扰。"
        )
    return (
        f"模块或类体把 {shown} 绑定到可变容器。"
        "此线索只要求复核共享状态，不判断缓存是否有意设计，也不判断已经发生串扰。"
    )


def _depth_message(
    kind: str,
    depth: int,
    basis: str,
    threshold: int = CONTROL_FLOW_DEPTH_THRESHOLD,
    *,
    qualified_name: str | None = None,
    over_depth_node_count: int = 1,
) -> str:
    basis_text = "记录的嵌套深度" if basis == "recorded" else "源码切片内的深度下界"
    threshold_desc = (
        f"默认阈值 {CONTROL_FLOW_DEPTH_THRESHOLD}"
        if threshold == CONTROL_FLOW_DEPTH_THRESHOLD
        else f"配置阈值 {threshold}"
    )
    if over_depth_node_count > 1:
        scope_label = (
            f"作用域 {qualified_name}"
            if qualified_name and qualified_name != "<module>"
            else "当前模块"
        )
        lead = (
            f"{scope_label} 存在 {over_depth_node_count} 处超限控制流嵌套，"
            f"最深位于控制流 {kind}（{basis_text}为 {depth}，超过{threshold_desc}）。"
        )
    else:
        lead = f"控制流 {kind} 的{basis_text}为 {depth}，超过{threshold_desc}。"
    return (
        lead
        + "计入深度的语句是 if、for、async for、while、with、async with 和 try。"
        + "此线索只要求复核可读性，不判断缺陷。"
    )


def _slice_record(node: dict[str, Any] | None, *, missing_reason: str) -> dict[str, Any]:
    if node is None:
        return {"status": "unavailable", "reason": missing_reason, "source_segment": None}
    segment = node.get("source_segment")
    if isinstance(segment, str) and segment:
        return {"status": "available", "source_segment": segment}
    return {"status": "unavailable", "reason": "source_missing", "source_segment": None}


def _paired_before(file_item: dict[str, Any], node: dict[str, Any]) -> dict[str, Any] | None:
    node_id = node.get("node_id")
    for change in file_item.get("structural_changes") or []:
        after = change.get("after") or {}
        if node_id and (change.get("node_id") == node_id or after.get("node_id") == node_id):
            before = change.get("before")
            return before if isinstance(before, dict) else None
    match_key = node.get("match_key")
    if not match_key:
        return None
    for candidate in file_item.get("nodes") or []:
        if candidate.get("side") == "base" and candidate.get("match_key") == match_key:
            return candidate
    return None


def _handler_from_segment(segment: str) -> dict[str, Any] | None:
    """Recover handler semantics from a complete ExceptHandler source slice."""
    dedented = textwrap.dedent(segment).strip("\n")
    if not dedented.lstrip().startswith("except"):
        return None
    try:
        tree = ast.parse("try:\n    pass\n" + dedented + "\n")
    except SyntaxError:
        return None
    if len(tree.body) != 1:
        return None
    statement = tree.body[0]
    if isinstance(statement, ast.Try):
        ordinary = True
        handlers = statement.handlers
    elif isinstance(statement, ast.TryStar):
        ordinary = False
        handlers = statement.handlers
    else:
        return None
    if len(handlers) != 1:
        return None
    handler = handlers[0]
    return {
        "handler_type_names": _exception_type_names(handler.type),
        "handler_body_is_single_pass": len(handler.body) == 1 and isinstance(handler.body[0], ast.Pass),
        "ordinary_handler": ordinary,
    }


def _call_name_from_segment(segment: str) -> str | None | object:
    try:
        tree = ast.parse(textwrap.dedent(segment).strip())
    except SyntaxError:
        return _MISSING
    calls = [node for node in ast.walk(tree) if isinstance(node, ast.Call)]
    if len(calls) != 1:
        return _MISSING
    func = calls[0].func
    if isinstance(func, ast.Name):
        return func.id
    return None


def _resolve_handler(node: dict[str, Any]) -> tuple[dict[str, Any] | None, bool]:
    details = node.get("details") or {}
    required = ("handler_type_names", "handler_body_is_single_pass", "ordinary_handler")
    if all(key in details for key in required):
        names = details.get("handler_type_names")
        single_pass = details.get("handler_body_is_single_pass")
        ordinary = details.get("ordinary_handler")
        if isinstance(names, list) and isinstance(single_pass, bool) and isinstance(ordinary, bool):
            return details, True
        return None, False
    if node.get("source_segment_truncated"):
        return None, False
    segment = node.get("source_segment")
    if isinstance(segment, str) and segment.strip():
        recovered = _handler_from_segment(segment)
        if recovered is not None:
            return recovered, True
    return None, False


def _segment_control_depth(segment: str) -> tuple[str, int] | None:
    """Return the root kind and the deepest counted depth inside one statement."""
    try:
        tree = ast.parse(textwrap.dedent(segment).strip())
    except SyntaxError:
        return None
    if len(tree.body) != 1:
        return None
    statement = tree.body[0]
    kind = _control_statement_kind(statement)
    if kind is None:
        return None
    return kind, _max_control_depth(statement, 0)


def _control_statement_kind(statement: ast.AST) -> str | None:
    if isinstance(statement, ast.If):
        return "if"
    if isinstance(statement, ast.For):
        return "for"
    if isinstance(statement, ast.AsyncFor):
        return "async_for"
    if isinstance(statement, ast.While):
        return "while"
    if isinstance(statement, ast.With):
        return "with"
    if isinstance(statement, ast.AsyncWith):
        return "async_with"
    if isinstance(statement, ast.Try):
        return "try"
    if isinstance(statement, ast.TryStar):
        return "try_star"
    return None


def _max_control_depth(statement: ast.AST, depth: int) -> int:
    if isinstance(statement, ast.If):
        return _max_if_depth(statement, depth, elif_chain=False)
    kind = _control_statement_kind(statement)
    if kind is not None:
        return _max_block_depth(statement, depth)
    if isinstance(statement, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
        return _max_statement_depth(statement.body, 0)
    if isinstance(statement, ast.Match):
        best = depth
        for case in statement.cases:
            best = max(best, _max_statement_depth(case.body, depth))
        return best
    return depth


def _max_statement_depth(statements: list[ast.stmt], depth: int) -> int:
    best = depth
    for statement in statements:
        best = max(best, _max_control_depth(statement, depth))
    return best


def _max_if_depth(statement: ast.If, depth: int, *, elif_chain: bool) -> int:
    local = depth if elif_chain else depth + 1
    best = _max_statement_depth(statement.body, local)
    if len(statement.orelse) == 1 and isinstance(statement.orelse[0], ast.If):
        best = max(best, _max_if_depth(statement.orelse[0], local, elif_chain=True))
    else:
        best = max(best, _max_statement_depth(statement.orelse, local))
    return best


def _max_block_depth(statement: ast.AST, depth: int) -> int:
    local = depth + 1
    bodies: list[list[ast.stmt]] = []
    if isinstance(statement, (ast.For, ast.AsyncFor, ast.While, ast.With, ast.AsyncWith)):
        bodies.append(statement.body)
    if isinstance(statement, (ast.For, ast.AsyncFor, ast.While)):
        bodies.append(statement.orelse)
    if isinstance(statement, (ast.Try, ast.TryStar)):
        bodies.extend([statement.body, statement.orelse, statement.finalbody])
        bodies.extend(handler.body for handler in statement.handlers)
    best = local
    for body in bodies:
        best = max(best, _max_statement_depth(body, local))
    return best


def _resolve_direct_callee(node: dict[str, Any]) -> tuple[str | None, bool]:
    details = node.get("details") or {}
    if "direct_callee_name" in details:
        name = details.get("direct_callee_name")
        return (name if isinstance(name, str) else None), True
    if "callee" in details and isinstance(details.get("callee"), str) and details["callee"].strip():
        callee = details["callee"].strip()
        if _IDENTIFIER.fullmatch(callee):
            return callee, True
        return None, True
    if node.get("source_segment_truncated"):
        return None, False
    segment = node.get("source_segment")
    if isinstance(segment, str) and segment.strip():
        recovered = _call_name_from_segment(segment)
        if recovered is not _MISSING:
            return recovered if isinstance(recovered, str) else None, True
    return None, False


def _resolve_with_context(node: dict[str, Any]) -> tuple[bool | None, bool]:
    details = node.get("details") or {}
    if "used_as_with_context" not in details:
        return None, False
    flag = details.get("used_as_with_context")
    if isinstance(flag, bool):
        return flag, True
    return None, False


def _path_open_from_segment(segment: str) -> bool | None:
    """True when segment is Path(...).open(...) or pathlib.Path(...).open(...)."""
    try:
        tree = ast.parse(textwrap.dedent(segment).strip())
    except SyntaxError:
        return None
    calls = [node for node in ast.walk(tree) if isinstance(node, ast.Call)]
    if len(calls) != 1:
        return None
    func = calls[0].func
    if not isinstance(func, ast.Attribute) or func.attr != "open":
        return False
    receiver = func.value
    if not isinstance(receiver, ast.Call):
        return False
    if isinstance(receiver.func, ast.Name):
        return receiver.func.id == "Path"
    if isinstance(receiver.func, ast.Attribute):
        return receiver.func.attr == "Path"
    return False


_OUT_OF_SCOPE_OPEN_RECEIVERS = frozenset({"io", "builtins"})


def _resolve_open_form(node: dict[str, Any]) -> tuple[str | None, bool, str | None]:
    """Return (form, evaluable, gap_reason).

    form is "direct_open", "path_open", or None when not an open this rule covers as Hit.
    gap_reason is set when a name-receiver attribute open cannot prove Path.
    io.open / builtins.open stay out of scope without a framework gap.
    """
    details = node.get("details") or {}
    if details.get("is_path_open") is True or (
        details.get("attribute_callee_name") == "open" and details.get("receiver_last_segment") == "Path"
    ):
        return "path_open", True, None
    if details.get("attribute_callee_name") == "open":
        receiver = details.get("receiver_last_segment")
        if receiver in _OUT_OF_SCOPE_OPEN_RECEIVERS:
            return None, True, None
        return None, True, "missing_framework_context"
    if "direct_callee_name" in details:
        name = details.get("direct_callee_name")
        if name == OPEN_CALLEE:
            return "direct_open", True, None
        return None, True, None
    name, evaluable = _resolve_direct_callee(node)
    if not evaluable:
        if node.get("source_segment_truncated"):
            return None, False, None
        segment = node.get("source_segment")
        if isinstance(segment, str) and segment.strip():
            path_open = _path_open_from_segment(segment)
            if path_open is True:
                return "path_open", True, None
            if path_open is False:
                try:
                    tree = ast.parse(textwrap.dedent(segment).strip())
                    calls = [item for item in ast.walk(tree) if isinstance(item, ast.Call)]
                    if len(calls) == 1 and isinstance(calls[0].func, ast.Attribute) and calls[0].func.attr == "open":
                        receiver = calls[0].func.value
                        if isinstance(receiver, ast.Name) and receiver.id in _OUT_OF_SCOPE_OPEN_RECEIVERS:
                            return None, True, None
                        return None, True, "missing_framework_context"
                except SyntaxError:
                    return None, False, None
        return None, False, None
    if name == OPEN_CALLEE:
        return "direct_open", True, None
    return None, True, None


def _resolve_control_flow(node: dict[str, Any]) -> tuple[str | None, int | None, str | None, bool]:
    details = node.get("details") or {}
    kind = details.get("control_kind")
    depth = details.get("nesting_depth")
    if kind in CONTROL_FLOW_KINDS and isinstance(depth, int) and not isinstance(depth, bool) and depth >= 1:
        return str(kind), depth, "recorded", True
    if node.get("source_segment_truncated"):
        return None, None, None, False
    segment = node.get("source_segment")
    if isinstance(segment, str) and segment.strip():
        recovered = _segment_control_depth(segment)
        if recovered is not None:
            relative_kind, relative_depth = recovered
            if relative_depth > CONTROL_FLOW_DEPTH_THRESHOLD:
                return relative_kind, relative_depth, "segment_lower_bound", True
            return None, None, None, False
    return None, None, None, False


def _change_type(file_item: dict[str, Any], node_id: str | None) -> str:
    for change in file_item.get("structural_changes", []):
        after = change.get("after") or {}
        if node_id and (change.get("node_id") == node_id or after.get("node_id") == node_id):
            return str(change.get("type") or "added_line_overlap")
    return "added_line_overlap"


def _evidence(
    path: str,
    file_item: dict[str, Any],
    node: dict[str, Any],
    **details: Any,
) -> dict[str, Any]:
    after = _slice_record(node, missing_reason="source_missing")
    before = _slice_record(_paired_before(file_item, node), missing_reason="no_base_node")
    evidence = {
        "path": path,
        "node_id": node.get("node_id"),
        "node_kind": node.get("kind"),
        "structural_change_type": _change_type(file_item, node.get("node_id")),
        "lines": sorted(set(node.get("changed_lines", []))),
        "qualified_name": node.get("qualified_name"),
        "start_line": node.get("start_line"),
        "end_line": node.get("end_line"),
        "impact_type": "pr_intrinsic_risk",
        "source_segment": after["source_segment"],
        "source_status": after["status"],
        "before": before,
        "after": after,
    }
    evidence.update(details)
    return evidence


def _finding(rule_id: str, message: str, evidence: dict[str, Any]) -> dict[str, Any]:
    rule = _lookup_rule_meta(rule_id)
    return {
        "rule_id": rule_id,
        "severity": rule["severity"],
        "confidence": "structural",
        "message": message,
        "impact_type": "pr_intrinsic_risk",
        "evidence": [evidence],
        "suggested_action": rule["suggested_action"],
    }


def _head_nodes(file_item: dict[str, Any]) -> list[dict[str, Any]]:
    if file_item.get("parse_status", {}).get("head") == "failed":
        return []
    return [
        node
        for node in file_item.get("nodes", [])
        if node.get("side") == "head" and node.get("changed_lines")
    ]


def _handler_findings(
    path: str,
    file_item: dict[str, Any],
    node: dict[str, Any],
    enabled: set[str],
) -> tuple[list[dict[str, Any]], bool]:
    if node.get("kind") != "except_handler":
        return [], True
    if not enabled.intersection({"code.swallowed_exception", "code.bare_exception"}):
        return [], True
    details, evaluable = _resolve_handler(node)
    if not evaluable or details is None:
        return [], False
    if details.get("ordinary_handler") is not True:
        return [], True
    findings: list[dict[str, Any]] = []
    names = [str(name) for name in details.get("handler_type_names", [])]
    if "code.swallowed_exception" in enabled and details.get("handler_body_is_single_pass") is True:
        findings.append(
            _finding(
                "code.swallowed_exception",
                _SWALLOWED_MESSAGE,
                _evidence(path, file_item, node, handler_body_is_single_pass=True),
            )
        )
    broad = _broad_names(names)
    if "code.bare_exception" in enabled and broad:
        findings.append(
            _finding(
                "code.bare_exception",
                _bare_message(broad),
                _evidence(path, file_item, node, capture_form=",".join(broad), handler_type_names=names),
            )
        )
    return findings, True


def _call_findings(
    path: str,
    file_item: dict[str, Any],
    node: dict[str, Any],
    enabled: set[str],
) -> tuple[list[dict[str, Any]], bool, str | None]:
    if node.get("kind") != "call":
        return [], True, None
    want_dynamic = "code.dynamic_execution" in enabled
    want_open = "code.unmanaged_open" in enabled
    if not want_dynamic and not want_open:
        return [], True, None
    findings: list[dict[str, Any]] = []
    open_gap: str | None = None
    if want_open:
        form, open_evaluable, gap_reason = _resolve_open_form(node)
        if not open_evaluable:
            return [], False, None
        if gap_reason:
            open_gap = gap_reason
        elif form in {"direct_open", "path_open"}:
            used_as_with_context, context_known = _resolve_with_context(node)
            if not context_known:
                return [], False, None
            if used_as_with_context is False:
                findings.append(
                    _finding(
                        "code.unmanaged_open",
                        _open_message(form=form),
                        _evidence(
                            path,
                            file_item,
                            node,
                            callee_name=OPEN_CALLEE,
                            open_form=form,
                            used_as_with_context=False,
                        ),
                    )
                )
    if want_dynamic:
        name, evaluable = _resolve_direct_callee(node)
        if not evaluable:
            return findings, False, open_gap
        if name in DYNAMIC_CALLEES:
            findings.append(
                _finding(
                    "code.dynamic_execution",
                    _dynamic_message(str(name)),
                    _evidence(path, file_item, node, callee_name=name),
                )
            )
    return findings, True, open_gap


def _control_findings(
    path: str,
    file_item: dict[str, Any],
    node: dict[str, Any],
    enabled: set[str],
    max_depth: int = CONTROL_FLOW_DEPTH_THRESHOLD,
) -> tuple[list[dict[str, Any]], bool]:
    if node.get("kind") != "control_flow" or "code.deep_control_flow" not in enabled:
        return [], True
    details = node.get("details") or {}
    # An elif (or lone if inside else:) shares its parent if's nesting depth and
    # changed_lines span; skip emitting a duplicate finding for the sibling branch.
    if details.get("is_elif") is True:
        return [], True
    kind, depth, basis, evaluable = _resolve_control_flow(node)
    if not evaluable or kind is None or depth is None or basis is None:
        return [], False
    if depth <= max_depth:
        return [], True
    return [
        _finding(
            "code.deep_control_flow",
            _depth_message(kind, depth, basis, threshold=max_depth),
            _evidence(
                path,
                file_item,
                node,
                control_kind=kind,
                nesting_depth=depth,
                depth_threshold=max_depth,
                nesting_depth_basis=basis,
                over_depth_node_count=1,
            ),
        )
    ], True


def _credential_name(name: str) -> bool:
    return name.casefold() in CREDENTIAL_BINDING_NAMES


def _placeholder_value(text: str) -> bool:
    return text.casefold() in SECRET_PLACEHOLDERS


def _secret_qualifies(facts: dict[str, Any], min_length: int = SECRET_LITERAL_MIN_LENGTH) -> bool:
    text = facts.get("literal_text")
    length = facts.get("literal_length")
    return (
        facts.get("literal_kind") == "str"
        and isinstance(text, str)
        and isinstance(length, int)
        and not isinstance(length, bool)
        and length >= min_length
        and len(text) == length
        and not _placeholder_value(text)
    )


def _value_preview(text: str) -> str:
    return f"{text[:2]}…{text[-2:]}"


def _prepared_segment(segment: str) -> str:
    return textwrap.dedent(segment).strip("\n")


def _one_statement(segment: str) -> ast.stmt | None:
    prepared = _prepared_segment(segment)
    if not prepared.strip():
        return None
    try:
        tree = ast.parse(prepared)
    except SyntaxError:
        return None
    if len(tree.body) != 1:
        return None
    return tree.body[0]


def _one_expression(segment: str) -> ast.expr | None:
    prepared = _prepared_segment(segment)
    if not prepared.strip():
        return None
    try:
        expression = ast.parse(prepared, mode="eval")
    except SyntaxError:
        return None
    body = expression.body
    return body if isinstance(body, ast.expr) else None


def _value_facts(source: str, value: ast.AST) -> dict[str, Any]:
    return _literal_facts(value, _expr_text(source, value))


def _assignment_bindings(statement: ast.Assign | ast.AnnAssign, source: str) -> list[tuple[str, str, dict[str, Any]]]:
    if statement.value is None:
        return []
    facts = _value_facts(source, statement.value)
    targets = statement.targets if isinstance(statement, ast.Assign) else [statement.target]
    bindings: list[tuple[str, str, dict[str, Any]]] = []
    for target in targets:
        if isinstance(target, ast.Name):
            bindings.append((target.id, "name_assignment", facts))
        elif isinstance(target, ast.Attribute):
            bindings.append((target.attr, "attribute_assignment", facts))
    return bindings


def _assignment_labels(statement: ast.Assign | ast.AnnAssign, source: str) -> list[str]:
    targets = statement.targets if isinstance(statement, ast.Assign) else [statement.target]
    return [text for target in targets if (text := _expr_text(source, target))]


def _call_keyword_facts(call: ast.Call, source: str) -> dict[str, dict[str, Any]]:
    facts: dict[str, dict[str, Any]] = {}
    for keyword in call.keywords:
        if isinstance(keyword.arg, str):
            facts[keyword.arg] = _value_facts(source, keyword.value)
    return facts


def _keywords_from_segment(segment: str) -> dict[str, dict[str, Any]] | None:
    prepared = _prepared_segment(segment)
    expression = _one_expression(prepared)
    if isinstance(expression, ast.Call):
        return _call_keyword_facts(expression, prepared)
    wrapped_source = f"_({prepared})"
    wrapped = _one_expression(wrapped_source)
    if isinstance(wrapped, ast.Call):
        return _call_keyword_facts(wrapped, wrapped_source)
    return None


def _parameter_defaults(function: ast.FunctionDef | ast.AsyncFunctionDef, source: str) -> list[tuple[str, dict[str, Any], int, int]]:
    args = function.args
    positional = list(getattr(args, "posonlyargs", [])) + list(args.args)
    offset = len(positional) - len(args.defaults)
    found: list[tuple[str, dict[str, Any], int, int]] = []
    for index, default in enumerate(args.defaults):
        parameter = positional[offset + index]
        end_line = getattr(default, "end_lineno", None) or default.lineno
        found.append((parameter.arg, _value_facts(source, default), parameter.lineno, end_line))
    for parameter, default in zip(args.kwonlyargs, args.kw_defaults):
        if default is None:
            continue
        end_line = getattr(default, "end_lineno", None) or default.lineno
        found.append((parameter.arg, _value_facts(source, default), parameter.lineno, end_line))
    return found


def _recorded_literal(details: dict[str, Any]) -> dict[str, Any] | None:
    kind = details.get("literal_kind")
    if kind == "str":
        text = details.get("literal_text")
        length = details.get("literal_length")
        if isinstance(text, str) and isinstance(length, int) and not isinstance(length, bool) and len(text) == length:
            return {"literal_kind": "str", "literal_length": length, "literal_text": text}
        return None
    if kind in {"bytes", "implicit_str_concat", "non_literal"}:
        return {"literal_kind": kind, "literal_length": None, "literal_text": None}
    return None


def _recover_literal_bindings(segment: str | None, truncated: bool) -> list[tuple[str, str, dict[str, Any]]] | None:
    if truncated or not isinstance(segment, str) or not segment.strip():
        return None
    statement = _one_statement(segment)
    prepared = _prepared_segment(segment)
    if isinstance(statement, (ast.Assign, ast.AnnAssign)):
        return _assignment_bindings(statement, prepared)
    keywords = _keywords_from_segment(segment)
    parameter_text = f"def _({prepared}):\n    pass\n"
    parameter_statement = _one_statement(parameter_text)
    defaults = None
    if isinstance(parameter_statement, (ast.FunctionDef, ast.AsyncFunctionDef)):
        defaults = _parameter_defaults(parameter_statement, parameter_text)
    # A bare name=value slice is both a keyword and a default. The form is not known.
    if keywords is not None and defaults is not None:
        return None
    if keywords is not None:
        return [(name, "keyword_argument", facts) for name, facts in keywords.items()]
    if defaults is not None:
        return [(name, "parameter_default", facts) for name, _facts, _start, _end in (
            (item[0], item[1], item[2], item[3]) for item in defaults
        )]
    return None


def _line_overlap(origin: int, lineno: int, end_lineno: int | None, changed_lines: set[int]) -> list[int]:
    start = origin + lineno - 1
    end = origin + (end_lineno or lineno) - 1
    return sorted(line for line in changed_lines if start <= line <= end)


def _narrow_node(node: dict[str, Any], start_line: int, end_line: int, changed_lines: list[int], segment: str | None) -> dict[str, Any]:
    narrowed = dict(node)
    narrowed["start_line"] = start_line
    narrowed["end_line"] = end_line
    narrowed["changed_lines"] = changed_lines
    if segment:
        narrowed["source_segment"] = segment
        narrowed.pop("source_segment_truncated", None)
    return narrowed


def _secret_from_parts(
    path: str,
    file_item: dict[str, Any],
    node: dict[str, Any],
    bindings: list[tuple[str, str, dict[str, Any]]],
    min_length: int = SECRET_LITERAL_MIN_LENGTH,
) -> list[dict[str, Any]]:
    findings: list[dict[str, Any]] = []
    for name, form, facts in bindings:
        if not _credential_name(name) or not _secret_qualifies(facts, min_length=min_length):
            continue
        text = str(facts["literal_text"])
        findings.append(
            _finding(
                "code.hardcoded_secret",
                _secret_message(name, form, int(facts["literal_length"])),
                _evidence(
                    path,
                    file_item,
                    node,
                    binding_name=name,
                    binding_form=form,
                    value_length=int(facts["literal_length"]),
                    value_preview=_value_preview(text),
                ),
            )
        )
    return findings


def _mutable_finding(
    path: str,
    file_item: dict[str, Any],
    node: dict[str, Any],
    form: str,
    targets: list[str],
    value_kind: str | None = None,
) -> dict[str, Any]:
    details: dict[str, Any] = {"mutable_state_form": form, "binding_targets": targets}
    if value_kind is not None:
        details["value_kind"] = value_kind
    return _finding(
        "code.global_mutable_state",
        _mutable_message(form, targets),
        _evidence(path, file_item, node, **details),
    )


def _scan_legacy_function(node: dict[str, Any], min_length: int = SECRET_LITERAL_MIN_LENGTH) -> dict[str, list[dict[str, Any]]] | None:
    """Recover globals, nested class containers, and credential bindings from one function slice."""
    if node.get("source_segment_truncated"):
        return None
    segment = node.get("source_segment")
    origin = node.get("start_line")
    if not isinstance(segment, str) or not segment.strip() or not isinstance(origin, int):
        return None
    prepared = _prepared_segment(segment)
    statement = _one_statement(segment)
    if not isinstance(statement, (ast.FunctionDef, ast.AsyncFunctionDef)):
        return None
    changed = {int(line) for line in node.get("changed_lines") or []}
    secrets: list[dict[str, Any]] = []
    mutables: list[dict[str, Any]] = []

    def add_secret(name: str, form: str, facts: dict[str, Any], lineno: int, end_lineno: int | None, source_segment: str | None) -> None:
        lines = _line_overlap(origin, lineno, end_lineno, changed)
        if not lines or not _credential_name(name) or not _secret_qualifies(facts, min_length=min_length):
            return
        secrets.append({
            "name": name,
            "form": form,
            "facts": facts,
            "start_line": origin + lineno - 1,
            "end_line": origin + (end_lineno or lineno) - 1,
            "lines": lines,
            "segment": source_segment,
        })

    def add_mutable(form: str, targets: list[str], lineno: int, end_lineno: int | None, value_kind: str | None, source_segment: str | None) -> None:
        lines = _line_overlap(origin, lineno, end_lineno, changed)
        if not lines or not targets:
            return
        mutables.append({
            "form": form,
            "targets": targets,
            "value_kind": value_kind,
            "start_line": origin + lineno - 1,
            "end_line": origin + (end_lineno or lineno) - 1,
            "lines": lines,
            "segment": source_segment,
        })

    def walk(statements: list[ast.stmt], scope: str) -> None:
        for item in statements:
            if isinstance(item, ast.Global) and scope == "function":
                add_mutable("global_statement", list(item.names), item.lineno, item.end_lineno, None, ast.get_source_segment(prepared, item))
            elif isinstance(item, (ast.FunctionDef, ast.AsyncFunctionDef)):
                for name, facts, lineno, end_lineno in _parameter_defaults(item, prepared):
                    add_secret(name, "parameter_default", facts, lineno, end_lineno, ast.get_source_segment(prepared, item.args))
                walk(item.body, "function")
            elif isinstance(item, ast.ClassDef):
                walk(item.body, "class")
            elif isinstance(item, (ast.Assign, ast.AnnAssign)):
                if item.value is not None and scope == "class":
                    kind = _container_kind(item.value)
                    if kind is not None:
                        add_mutable(
                            "mutable_binding",
                            _assignment_labels(item, prepared),
                            item.lineno,
                            item.end_lineno,
                            kind,
                            ast.get_source_segment(prepared, item),
                        )
                if item.value is not None:
                    segment_text = ast.get_source_segment(prepared, item)
                    for name, form, facts in _assignment_bindings(item, prepared):
                        add_secret(name, form, facts, item.lineno, item.end_lineno, segment_text)
            elif isinstance(item, ast.If):
                walk(item.body, scope)
                walk(item.orelse, scope)
            elif isinstance(item, (ast.For, ast.AsyncFor, ast.While)):
                walk(item.body, scope)
                walk(item.orelse, scope)
            elif isinstance(item, (ast.With, ast.AsyncWith)):
                walk(item.body, scope)
            elif isinstance(item, (ast.Try, ast.TryStar)):
                walk(item.body, scope)
                for handler in item.handlers:
                    walk(handler.body, scope)
                walk(item.orelse, scope)
                walk(item.finalbody, scope)
            elif isinstance(item, ast.Match):
                for case in item.cases:
                    walk(case.body, scope)

    for name, facts, lineno, end_lineno in _parameter_defaults(statement, prepared):
        add_secret(name, "parameter_default", facts, lineno, end_lineno, ast.get_source_segment(prepared, statement.args))
    walk(statement.body, "function")
    return {"secrets": secrets, "mutables": mutables}


def _legacy_function_findings(
    path: str,
    file_item: dict[str, Any],
    node: dict[str, Any],
    *,
    secrets: bool,
    mutables: bool,
    min_length: int = SECRET_LITERAL_MIN_LENGTH,
) -> tuple[list[dict[str, Any]], bool]:
    scanned = _scan_legacy_function(node, min_length=min_length)
    if scanned is None:
        return [], False
    findings: list[dict[str, Any]] = []
    if secrets:
        for item in scanned["secrets"]:
            narrowed = _narrow_node(node, item["start_line"], item["end_line"], item["lines"], item["segment"])
            findings.extend(_secret_from_parts(path, file_item, narrowed, [(item["name"], item["form"], item["facts"])], min_length=min_length))
    if mutables:
        for item in scanned["mutables"]:
            narrowed = _narrow_node(node, item["start_line"], item["end_line"], item["lines"], item["segment"])
            findings.append(_mutable_finding(path, file_item, narrowed, item["form"], item["targets"], item["value_kind"]))
    return findings, True


def _group_legacy_fields(file_item: dict[str, Any]) -> dict[tuple[Any, ...], list[dict[str, Any]]]:
    groups: dict[tuple[Any, ...], list[dict[str, Any]]] = {}
    for node in _head_nodes(file_item):
        if node.get("kind") != "field":
            continue
        if "value_form" in (node.get("details") or {}):
            continue
        key = (node.get("start_line"), node.get("end_line"), node.get("source_segment"))
        groups.setdefault(key, []).append(node)
    return groups


def _legacy_field_assignment(node: dict[str, Any]) -> tuple[ast.Assign | ast.AnnAssign, str] | None:
    if node.get("source_segment_truncated"):
        return None
    segment = node.get("source_segment")
    if not isinstance(segment, str) or not segment.strip():
        return None
    statement = _one_statement(segment)
    if not isinstance(statement, (ast.Assign, ast.AnnAssign)):
        return None
    return statement, _prepared_segment(segment)


def _secret_findings(
    path: str,
    file_item: dict[str, Any],
    node: dict[str, Any],
    enabled: set[str],
    *,
    legacy_snapshot: bool,
    min_length: int = SECRET_LITERAL_MIN_LENGTH,
) -> tuple[list[dict[str, Any]], bool, bool]:
    """Return findings, evaluable, and whether this node was in the rule's context.

    The third value only feeds rule outcomes. It does not change which findings
    are emitted.
    """
    if "code.hardcoded_secret" not in enabled:
        return [], True, False
    if file_item.get("role") == "test" or classify_collaboration_path(path) == "test":
        return [], True, True
    kind = node.get("kind")
    if kind == "literal_binding":
        details = node.get("details") or {}
        recorded = _recorded_literal(details)
        form = details.get("binding_form")
        name = details.get("binding_name")
        if isinstance(name, str) and form in BINDING_FORMS and recorded is not None:
            return _secret_from_parts(path, file_item, node, [(name, str(form), recorded)], min_length=min_length), True, True
        recovered = _recover_literal_bindings(node.get("source_segment"), bool(node.get("source_segment_truncated")))
        if recovered is None:
            return [], False, True
        return _secret_from_parts(path, file_item, node, recovered, min_length=min_length), True, True
    if not legacy_snapshot:
        return [], True, False
    if kind == "field":
        field_name = node.get("name")
        details = node.get("details") or {}
        if isinstance(field_name, str) and not _credential_name(field_name):
            return [], True, True
        if isinstance(field_name, str) and "value_fingerprint" in details and details.get("value_fingerprint") is None:
            return [], True, True
        parsed = _legacy_field_assignment(node)
        if parsed is None:
            return [], False, True
        statement, source = parsed
        bindings = _assignment_bindings(statement, source)
        if isinstance(field_name, str):
            bindings = [item for item in bindings if item[0] == field_name and item[1] == "name_assignment"]
        return _secret_from_parts(path, file_item, node, bindings, min_length=min_length), True, True
    if kind == "call":
        details = node.get("details") or {}
        recovered = None
        if not node.get("source_segment_truncated") and isinstance(node.get("source_segment"), str):
            recovered = _keywords_from_segment(node["source_segment"])
        if "keyword_names" in details and isinstance(details.get("keyword_names"), list):
            names = [item for item in details["keyword_names"] if isinstance(item, str) and _credential_name(item)]
            if not names:
                return [], True, True
            if recovered is None:
                return [], False, True
            bindings = []
            for name in names:
                facts = recovered.get(name)
                if facts is None:
                    return [], False, True
                bindings.append((name, "keyword_argument", facts))
            return _secret_from_parts(path, file_item, node, bindings, min_length=min_length), True, True
        if recovered is None:
            return [], False, True
        bindings = [(name, "keyword_argument", facts) for name, facts in recovered.items()]
        return _secret_from_parts(path, file_item, node, bindings, min_length=min_length), True, True
    if kind in {"function", "async_function"}:
        if (node.get("details") or {}).get("literal_bindings_recorded") is True:
            return [], True, True
        findings, evaluable = _legacy_function_findings(path, file_item, node, secrets=True, mutables=False, min_length=min_length)
        return findings, evaluable, True
    return [], True, False


def _is_settings_path(path: str) -> bool:
    normalized = path.replace("\\", "/").lower()
    parts = [part for part in normalized.split("/") if part]
    if not parts:
        return False
    filename = parts[-1]
    if filename == "settings.py" or filename.startswith("settings_") or filename.endswith("_settings.py"):
        return True
    return "settings" in parts[:-1]


_CONSTANT_MODULE_FILENAMES: frozenset[str] = frozenset({
    "constants.py",
    "choices.py",
    "preferences.py",
    "strings.py",
})
_DECLARATIVE_UPPER_SUFFIXES: tuple[str, ...] = (
    "_CHOICES",
    "_SETTINGS",
    "_MAPPING",
    "_MAP",
    "_FIELDS",
    "_MODELS",
    "_IGNORE",
    "_URLS",
    "_STATUSES",
    "_TYPES",
    "_FILTERS",
    "_LOOKUPS",
    "_DELIMITERS",
    "_OPTIONS",
    "_DESCRIPTIONS",
    "_NAMES",
    "_TEMPLATES",
    "_MESSAGES",
    "_NOTIFICATION",
)
_ALEMBIC_REVISION_PATH_RE = re.compile(
    r"(?:^|/)(?:[a-z0-9_]+_)?(?:alembic|migrations|revisions)(?:/[^/]+)?/versions/[^/]+\.py$",
    re.I,
)
_PYDANTIC_DEEP_COPY_BASES: frozenset[str] = NATIVE_PYDANTIC_MODEL_BASES | NATIVE_PYDANTIC_SETTINGS_BASES


def _enclosing_class_is_pydantic(file_item: dict[str, Any], qname: str, owner_class_name: str | None) -> bool:
    """True when the enclosing class resolves to Pydantic BaseModel/BaseSettings (which deep-copies field defaults)."""
    candidates = {qname} if qname else set()
    if owner_class_name:
        candidates.add(owner_class_name)
    for cls_node in _batch_nodes(file_item, side="head", kind="class"):
        cls_q = str(cls_node.get("qualified_name") or "")
        cls_n = str(cls_node.get("name") or "")
        if cls_q in candidates or cls_n in candidates:
            res = classify_class_framework_bases(cls_node, _PYDANTIC_DEEP_COPY_BASES)
            if res["status"] == "applicable":
                return True
    return False
_DECLARATIVE_UPPER_EXACT: frozenset[str] = frozenset({
    "SETTINGS",
    "PREFERENCES",
    "CHOICES",
})
_UPPER_CONST_RE = re.compile(r"^_?[A-Z][A-Z0-9_]+$")


def _is_declarative_constant_target(name: str, path: str) -> bool:
    basename = path.replace("\\", "/").rsplit("/", 1)[-1].casefold()
    if basename in _CONSTANT_MODULE_FILENAMES and _UPPER_CONST_RE.fullmatch(name):
        return True
    if name in _DECLARATIVE_UPPER_EXACT:
        return True
    if _UPPER_CONST_RE.fullmatch(name) and name.endswith(_DECLARATIVE_UPPER_SUFFIXES):
        return True
    return False


def _is_url_wiring_target(name: str) -> bool:
    low = name.casefold()
    return (
        low in MODULE_DECLARATIVE_CONTAINER_NAMES
        or low.endswith("_urls")
        or low.endswith("_urlpatterns")
        or low.endswith("_url_patterns")
    )


def _is_suppressed_mutable_binding(
    path: str,
    file_item: dict[str, Any],
    node: dict[str, Any],
    form: str,
    targets: list[str],
) -> bool:
    """Suppress high-noise Django/DRF declarative containers while retaining real mutable state & global."""
    if file_item.get("role") == "test" or classify_collaboration_path(path) == "test":
        return True
    if form != "mutable_binding":
        return False
    if _is_settings_path(path):
        return True

    details = node.get("details") if isinstance(node.get("details"), dict) else {}
    qname = str(node.get("qualified_name") or "")
    scope_kind = details.get("scope_kind")
    if scope_kind is None:
        scope_kind = "module" if qname in {"", "<module>"} else "class"
    owner_class_name = details.get("owner_class_name")
    if owner_class_name is None and scope_kind == "class":
        owner_class_name = qname.rsplit(".", 1)[-1] if qname else None
    in_meta_class = bool(details.get("in_meta_class")) or owner_class_name == "Meta"

    # 1. Any nested Meta class (Django Model/Form/Serializer/FilterSet declarative metadata)
    if in_meta_class:
        return True

    normalized_targets = [str(item).rsplit(".", 1)[-1].strip() for item in targets if str(item).strip()]
    if not normalized_targets:
        return False

    # 2. Migration declarative containers (Django Migration & Alembic revision scripts)
    if _ALEMBIC_REVISION_PATH_RE.search(path.replace("\\", "/")):
        return True
    if _is_migrations_path(path) and (
        owner_class_name == "Migration"
        or all(name in MIGRATION_DECLARATIVE_ATTRS for name in normalized_targets)
    ):
        return True

    # 3. Known framework class-level declarative configuration attributes (Django/DRF/SQLAlchemy)
    #    and Pydantic BaseModel/BaseSettings fields (Pydantic deep-copies mutable defaults per instance)
    if scope_kind == "class":
        if all(name in DJANGO_DECLARATIVE_CLASS_ATTRS or name == "__table_args__" for name in normalized_targets):
            return True
        if _enclosing_class_is_pydantic(file_item, qname, owner_class_name):
            return True

    # 4. Module-level framework URL wiring & export lists (urlpatterns, apipatterns, *_urls, __all__, __slots__)
    if scope_kind == "module" and all(_is_url_wiring_target(name) for name in normalized_targets):
        return True

    # 5. Declarative Django constant lookup tables (*_CHOICES, *_SETTINGS, constants.py, etc.)
    if all(_is_declarative_constant_target(name, path) for name in normalized_targets):
        return True

    return False


def _mutable_findings(
    path: str,
    file_item: dict[str, Any],
    node: dict[str, Any],
    enabled: set[str],
    *,
    field_findings: dict[str, list[dict[str, Any]]],
    field_gaps: set[str],
) -> tuple[list[dict[str, Any]], bool, bool]:
    """Return findings, evaluable, and whether this node was in the rule's context."""
    if "code.global_mutable_state" not in enabled:
        return [], True, False
    kind = node.get("kind")
    if kind == "mutable_state":
        details = node.get("details") or {}
        form = details.get("mutable_state_form")
        targets = details.get("binding_targets")
        recorded = form in {"global_statement", "mutable_binding"} and isinstance(targets, list) and all(isinstance(item, str) and item for item in targets)
        if recorded and form == "mutable_binding" and details.get("value_kind") not in MUTABLE_VALUE_KINDS:
            recorded = False
        if recorded:
            if _is_suppressed_mutable_binding(path, file_item, node, str(form), list(targets)):
                return [], True, True
            return [_mutable_finding(path, file_item, node, str(form), list(targets), details.get("value_kind"))], True, True
        if node.get("source_segment_truncated") or not isinstance(node.get("source_segment"), str):
            return [], False, True
        statement = _one_statement(node["source_segment"])
        prepared = _prepared_segment(node["source_segment"])
        if isinstance(statement, ast.Global) and statement.names:
            if _is_suppressed_mutable_binding(path, file_item, node, "global_statement", list(statement.names)):
                return [], True, True
            return [_mutable_finding(path, file_item, node, "global_statement", list(statement.names))], True, True
        if isinstance(statement, (ast.Assign, ast.AnnAssign)) and statement.value is not None:
            value_kind = _container_kind(statement.value)
            labels = _assignment_labels(statement, prepared)
            if value_kind and labels:
                if _is_suppressed_mutable_binding(path, file_item, node, "mutable_binding", labels):
                    return [], True, True
                return [_mutable_finding(path, file_item, node, "mutable_binding", labels, value_kind)], True, True
            if value_kind is None:
                return [], True, True
        return [], False, True
    if kind == "field":
        node_id = str(node.get("node_id") or "")
        if "value_form" in (node.get("details") or {}):
            return [], True, False
        if node_id in field_gaps:
            return [], False, True
        return field_findings.get(node_id, []), True, True
    if kind in {"function", "async_function"}:
        details = node.get("details") or {}
        if isinstance(details.get("contains_global_statement"), bool):
            return [], True, True
        findings, evaluable = _legacy_function_findings(path, file_item, node, secrets=False, mutables=True)
        return findings, evaluable, True
    return [], True, False


def _legacy_mutable_field_index(path: str, file_item: dict[str, Any]) -> tuple[dict[str, list[dict[str, Any]]], set[str]]:
    findings: dict[str, list[dict[str, Any]]] = {}
    gaps: set[str] = set()
    for group in _group_legacy_fields(file_item).values():
        node_ids = [str(node.get("node_id") or "") for node in group]
        parsed = _legacy_field_assignment(group[0])
        if parsed is None:
            gaps.update(node_ids)
            continue
        statement, source = parsed
        if statement.value is None:
            continue
        value_kind = _container_kind(statement.value)
        if value_kind is None:
            continue
        labels = _assignment_labels(statement, source)
        if not labels:
            gaps.update(node_ids)
            continue
        findings[node_ids[0]] = [_mutable_finding(path, file_item, group[0], "mutable_binding", labels, value_kind)]
    return findings, gaps


def _aggregate_deep_control_flow(findings: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Aggregate repeated ``code.deep_control_flow`` hits within the same function/scope.

    Named scopes (non-empty ``qualified_name``, including functions, methods, and
    ``<module>``) collapse to one finding anchored at the deepest over-depth control
    statement, carrying ``over_depth_node_count`` and ``over_depth_lines`` for review.
    Un-scoped legacy fixture nodes without ``qualified_name`` stay per-node.
    """
    grouped: dict[tuple[Any, ...], list[dict[str, Any]]] = {}
    order: list[tuple[str, Any]] = []
    for item in findings:
        if item["rule_id"] != "code.deep_control_flow":
            order.append(("plain", item))
            continue
        ev = item["evidence"][0]
        path = str(ev.get("path") or "")
        qname = ev.get("qualified_name")
        if isinstance(qname, str) and qname.strip():
            key: tuple[Any, ...] = ("scope", path, qname.strip())
        else:
            key = ("node", path, str(ev.get("node_id") or ""))
        if key not in grouped:
            grouped[key] = []
            order.append(("deep", key))
        grouped[key].append(item)

    result: list[dict[str, Any]] = []
    for kind, payload in order:
        if kind == "plain":
            result.append(payload)
            continue
        bucket = grouped[payload]
        bucket.sort(
            key=lambda item: (
                -int(item["evidence"][0].get("nesting_depth") or 0),
                int(item["evidence"][0].get("start_line") or 0),
                int(item["evidence"][0].get("end_line") or 0),
                str(item["evidence"][0].get("node_id") or ""),
            )
        )
        primary = bucket[0]
        primary_ev = dict(primary["evidence"][0])
        count = len(bucket)
        primary_ev["over_depth_node_count"] = count
        if count > 1:
            over_depth_lines = sorted(
                {
                    int(entry["evidence"][0]["start_line"])
                    for entry in bucket
                    if isinstance(entry["evidence"][0].get("start_line"), int)
                }
            )
            if over_depth_lines:
                primary_ev["over_depth_lines"] = over_depth_lines
        qname = primary_ev.get("qualified_name")
        merged = dict(primary)
        merged["evidence"] = [primary_ev]
        merged["message"] = _depth_message(
            str(primary_ev.get("control_kind") or "control_flow"),
            int(primary_ev.get("nesting_depth") or 0),
            str(primary_ev.get("nesting_depth_basis") or "recorded"),
            threshold=int(primary_ev.get("depth_threshold") or CONTROL_FLOW_DEPTH_THRESHOLD),
            qualified_name=str(qname) if isinstance(qname, str) else None,
            over_depth_node_count=count,
        )
        result.append(merged)
    return result


def _dedupe_findings(findings: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Collapse the same 006 binding recovered from both an outer and an inner slice.

    Other rules keep one finding per node. Their evidence often shares a legacy
    fixture's line span, so this key must not apply to them.
    """
    seen: set[tuple[Any, ...]] = set()
    unique: list[dict[str, Any]] = []
    for item in findings:
        if item["rule_id"] not in {"code.hardcoded_secret", "code.global_mutable_state"}:
            unique.append(item)
            continue
        evidence = item["evidence"][0]
        key = (
            evidence.get("path"),
            item["rule_id"],
            evidence.get("binding_form") or evidence.get("mutable_state_form"),
            evidence.get("binding_name"),
            tuple(evidence.get("binding_targets") or []),
            evidence.get("start_line"),
            evidence.get("end_line"),
            evidence.get("value_length"),
            evidence.get("value_kind"),
        )
        if key in seen:
            continue
        seen.add(key)
        unique.append(item)
    return unique


def collect_code_smell_findings(
    structure_record: dict[str, Any],
    enabled: set[str],
    rule_thresholds: dict[str, Any] | None = None,
) -> tuple[list[dict[str, Any]], list[dict[str, Any]], dict[str, dict[str, Any]]]:
    """Match evaluable head nodes.

    Findings and ``summary.unanalyzed`` stay on the existing path. The trace
    records, per enabled smell rule, how many in-context nodes finished and
    which nodes could not. A suppressed finding is a gap, not a completed miss.
    """
    if not enabled.intersection(SMELL_TRACE_RULE_IDS):
        return [], [], {}
    thresholds = rule_thresholds or {}
    max_depth = thresholds.get("code.deep_control_flow", {}).get("max_depth", CONTROL_FLOW_DEPTH_THRESHOLD)
    min_secret_len = thresholds.get("code.hardcoded_secret", {}).get("min_length", SECRET_LITERAL_MIN_LENGTH)
    findings: list[dict[str, Any]] = []
    gaps: dict[str, list[tuple[str, str] | str]] = {}
    trace: dict[str, dict[str, Any]] = {
        rule_id: {"examined": 0, "gaps": []}
        for rule_id in SMELL_TRACE_RULE_IDS
        if rule_id in enabled
    }

    def mark_gap(rule_id: str, path: str, node_id: str) -> None:
        trace[rule_id]["gaps"].append({"path": path, "node_id": node_id})

    def mark_examined(rule_id: str) -> None:
        trace[rule_id]["examined"] += 1

    def note(rule_id: str, ok: bool, considered: bool, produced: list[dict[str, Any]], all_ok: bool, path: str, node_id: str) -> None:
        if rule_id not in trace or not considered:
            return
        suppressed = (not all_ok) and any(item["rule_id"] == rule_id for item in produced)
        if not ok or suppressed:
            mark_gap(rule_id, path, node_id)
            return
        mark_examined(rule_id)

    for file_item in structure_record.get("files", []):
        path = str(file_item.get("path") or file_item.get("new_path") or file_item.get("old_path") or "")
        head_nodes = _head_nodes(file_item)
        legacy_secret_snapshot = not any(node.get("kind") == "literal_binding" for node in head_nodes)
        field_findings, field_gaps = ({}, set())
        if "code.global_mutable_state" in enabled:
            field_findings, field_gaps = _legacy_mutable_field_index(path, file_item)
        for node in head_nodes:
            handler_findings, handler_ok = _handler_findings(path, file_item, node, enabled)
            call_findings, call_ok, open_gap = _call_findings(path, file_item, node, enabled)
            control_findings, control_ok = _control_findings(path, file_item, node, enabled, max_depth=max_depth)
            secret_findings, secret_ok, secret_considered = _secret_findings(
                path,
                file_item,
                node,
                enabled,
                legacy_snapshot=legacy_secret_snapshot,
                min_length=min_secret_len,
            )
            mutable_node_findings, mutable_ok, mutable_considered = _mutable_findings(
                path,
                file_item,
                node,
                enabled,
                field_findings=field_findings,
                field_gaps=field_gaps,
            )
            all_ok = handler_ok and call_ok and control_ok and secret_ok and mutable_ok
            node_id = str(node.get("node_id") or "")
            if node.get("kind") == "except_handler":
                for rule_id in ("code.swallowed_exception", "code.bare_exception"):
                    note(rule_id, handler_ok, True, handler_findings, all_ok, path, node_id)
            if node.get("kind") == "call" and ({"code.dynamic_execution", "code.unmanaged_open"} & enabled):
                form, open_evaluable, gap_reason = _resolve_open_form(node)
                name, callee_known = _resolve_direct_callee(node)
                if not callee_known and form is None and not gap_reason:
                    for rule_id in ("code.dynamic_execution", "code.unmanaged_open"):
                        if rule_id in trace:
                            mark_gap(rule_id, path, node_id)
                else:
                    note("code.dynamic_execution", callee_known, "code.dynamic_execution" in trace, call_findings, all_ok, path, node_id)
                    if "code.unmanaged_open" in trace:
                        if gap_reason or open_gap:
                            mark_gap("code.unmanaged_open", path, node_id)
                            gaps.setdefault(path, []).append((node_id, open_gap or gap_reason or "missing_framework_context"))
                        elif form in {"direct_open", "path_open"}:
                            _used_as_with, with_known = _resolve_with_context(node)
                            note("code.unmanaged_open", with_known and open_evaluable, True, call_findings, all_ok, path, node_id)
                        else:
                            note("code.unmanaged_open", True, True, call_findings, all_ok, path, node_id)
            if node.get("kind") == "control_flow":
                note("code.deep_control_flow", control_ok, True, control_findings, all_ok, path, node_id)
            note("code.hardcoded_secret", secret_ok, secret_considered, secret_findings, all_ok, path, node_id)
            note("code.global_mutable_state", mutable_ok, mutable_considered, mutable_node_findings, all_ok, path, node_id)
            if all_ok:
                findings.extend(handler_findings)
                findings.extend(call_findings)
                findings.extend(control_findings)
                findings.extend(secret_findings)
                findings.extend(mutable_node_findings)
                continue
            gaps.setdefault(path, []).append((node_id, "unsupported_structure_details"))
    findings = _aggregate_deep_control_flow(_dedupe_findings(findings))
    findings.sort(
        key=lambda item: (
            item["evidence"][0].get("path") or "",
            item["rule_id"],
            item["evidence"][0].get("start_line") or 0,
            item["evidence"][0].get("node_id") or "",
        )
    )
    unanalyzed = []
    for path, entries in sorted(gaps.items()):
        by_reason: dict[str, list[str]] = {}
        for entry in entries:
            if isinstance(entry, tuple):
                node_id, reason = entry
            else:
                node_id, reason = entry, "unsupported_structure_details"
            by_reason.setdefault(reason, []).append(node_id)
        for reason, node_ids in sorted(by_reason.items()):
            unanalyzed.append({
                "path": path,
                "reason": reason,
                "node_ids": sorted(set(node_ids)),
            })
    return findings, unanalyzed, trace


def _collect_mutable_default(
    file_item: dict[str, Any],
    enabled: set[str],
) -> tuple[list[dict[str, Any]], list[dict[str, str]], dict[str, Any]]:
    if MUTABLE_DEFAULT_ID not in enabled:
        return [], [], {"examined": 0, "gaps": []}

    path = _batch_path(file_item)
    findings: list[dict[str, Any]] = []
    gaps: list[dict[str, str]] = []
    examined = 0

    # Collect head nodes that can define parameter defaults: function, async_function, lambda_defaults
    candidate_nodes = [
        node for node in _batch_nodes(file_item, side="head")
        if node.get("kind") in {"function", "async_function", "lambda_defaults"}
    ]

    if not candidate_nodes:
        return [], [], {"examined": 0, "gaps": []}

    # Aggregate all changed lines in head
    head_changed_lines: set[int] = set()
    for n in _batch_nodes(file_item, side="head"):
        head_changed_lines.update(n.get("changed_lines") or [])

    for node in candidate_nodes:
        details = node.get("details") if isinstance(node.get("details"), dict) else {}
        param_defaults = details.get("parameter_defaults")
        node_id = str(node.get("node_id") or "")

        if not isinstance(param_defaults, list):
            if node.get("source_segment_truncated") and _batch_changed(node):
                gaps.append({"path": path, "node_id": node_id, "reason": _REASON_DETAILS})
            continue

        qname = str(node.get("qualified_name") or node.get("name") or "<lambda>")
        is_lambda = node.get("kind") == "lambda_defaults"

        for item in param_defaults:
            if not isinstance(item, dict):
                continue
            default_kind = item.get("default_kind")
            start_line = item.get("start_line")
            end_line = item.get("end_line")
            param_name = str(item.get("name") or "")

            if start_line is None or end_line is None:
                continue

            default_span = set(range(int(start_line), int(end_line) + 1))
            if not (default_span & head_changed_lines):
                # Default expression did not intersect added lines
                continue

            examined += 1

            if default_kind not in MUTABLE_VALUE_KINDS:
                # Non-mutable default (e.g. None, int, str, tuple, or non_mutable)
                continue

            # Mutable default hit!
            prefix = "Lambda 表达式" if is_lambda else f"函数 {qname}"
            findings.append(_batch_finding(
                MUTABLE_DEFAULT_ID,
                f"{prefix} 参数 {param_name} 使用可变对象 ({default_kind}) 作为默认值。此线索不表示已发生串扰。",
                _batch_evidence(
                    path, node,
                    impact_type="pr_intrinsic_risk",
                    function_name=qname,
                    parameter_name=param_name,
                    default_kind=default_kind,
                    default_expr=item.get("default_expr"),
                    default_start_line=start_line,
                    default_end_line=end_line,
                ),
                "pr_intrinsic_risk",
            ))

    return findings, gaps, {"examined": examined, "gaps": gaps}

PYTHON_QUALITY_COLLECTORS = {
    MUTABLE_DEFAULT_ID: _collect_mutable_default,
}
