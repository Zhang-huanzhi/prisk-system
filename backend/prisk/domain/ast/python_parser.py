"""Python AST implementation of the LanguageParser protocol."""

from __future__ import annotations

import ast
import hashlib
import io
import threading
import tokenize
from collections import Counter, defaultdict
from typing import Any

from .base_resolver import BaseResolutionEngine, FrameworkConfig, resolve_same_file_class_bases
from .framework_bases import DRF_GLOBAL_SETTING_NAMES, SENSITIVE_SETTING_NAMES, resolve_class_bases
from .protocol import ParsedStructure


PYTHON_ROLES: frozenset[str] = frozenset({"business", "test"})
PYTHON_EXTENSIONS: frozenset[str] = frozenset({".py"})


def _exception_type_names(node: ast.expr | None) -> list[str]:
    """Return direct exception names. A missing type is a bare except."""
    if node is None:
        return ["bare"]
    if isinstance(node, ast.Name):
        return [node.id]
    if isinstance(node, ast.Tuple):
        names: list[str] = []
        for element in node.elts:
            if isinstance(element, ast.Name):
                names.append(element.id)
            elif isinstance(element, ast.Tuple):
                names.extend(name for name in _exception_type_names(element) if name != "bare")
        return names
    return []


_SOURCE_LINES_TLS = threading.local()


def _cached_source_lines(source: str) -> list[str]:
    """Split source lines once per string per thread (matches ast.get_source_segment)."""
    if getattr(_SOURCE_LINES_TLS, "source", None) is source:
        return _SOURCE_LINES_TLS.lines
    lines = source.replace("\r\n", "\n").replace("\r", "\n").split("\n")
    _SOURCE_LINES_TLS.source = source
    _SOURCE_LINES_TLS.lines = lines
    return lines


def _slice_utf8_col(line: str, start: int | None, end: int | None) -> str:
    if line.isascii():
        return line[start:end]
    raw = line.encode("utf-8")
    return raw[start:end].decode("utf-8", errors="replace")


def _fast_get_source_segment(source: str, node: ast.AST) -> str | None:
    lineno = getattr(node, "lineno", None)
    col_offset = getattr(node, "col_offset", None)
    if lineno is None or col_offset is None:
        return None
    lines = _cached_source_lines(source)
    start_idx = lineno - 1
    if start_idx < 0 or start_idx >= len(lines):
        return None
    end_lineno = getattr(node, "end_lineno", None)
    end_col_offset = getattr(node, "end_col_offset", None)
    if end_lineno is None or end_col_offset is None:
        return _slice_utf8_col(lines[start_idx], col_offset, None)
    end_idx = end_lineno - 1
    if end_idx < start_idx or end_idx >= len(lines):
        return None
    if start_idx == end_idx:
        return _slice_utf8_col(lines[start_idx], col_offset, end_col_offset)
    first = _slice_utf8_col(lines[start_idx], col_offset, None)
    middle = lines[start_idx + 1 : end_idx]
    last = _slice_utf8_col(lines[end_idx], None, end_col_offset)
    return "\n".join([first, *middle, last])


def _expr_text(source: str, node: ast.AST | None) -> str | None:
    if node is None:
        return None
    try:
        value = _fast_get_source_segment(source, node)
    except (AttributeError, ValueError, IndexError):
        value = None
    if value is None:
        try:
            value = ast.unparse(node)
        except (AttributeError, ValueError):
            value = None
    return value


def _string_token_count(segment: str) -> int | None:
    """Count STRING tokens. More than one means implicit concatenation."""
    try:
        tokens = tokenize.generate_tokens(io.StringIO(segment).readline)
        return sum(token.type == tokenize.STRING for token in tokens)
    except (tokenize.TokenError, IndentationError, SyntaxError):
        return None


def _literal_facts(value: ast.AST | None, segment: str | None) -> dict[str, Any]:
    """Classify a binding value without applying the secret-name policy.

    A qualifying str fact requires one STRING token. Implicit concatenation is
    kept distinct because the parser folds it into a single Constant. f-strings
    stay JoinedStr nodes and are non-literals. Bytes are never str facts.
    """
    if isinstance(value, ast.Constant) and isinstance(value.value, str):
        count = _string_token_count(segment or "")
        if count == 1:
            return {"literal_kind": "str", "literal_length": len(value.value), "literal_text": value.value}
        if count is not None and count >= 2:
            return {"literal_kind": "implicit_str_concat", "literal_length": len(value.value), "literal_text": None}
        return {"literal_kind": "non_literal", "literal_length": None, "literal_text": None}
    if isinstance(value, ast.Constant) and isinstance(value.value, bytes):
        return {"literal_kind": "bytes", "literal_length": len(value.value), "literal_text": None}
    return {"literal_kind": "non_literal", "literal_length": None, "literal_text": None}


def _container_kind(value: ast.AST | None) -> str | None:
    """Return the mutable-display kind, or None when the value is not one."""
    if isinstance(value, ast.List):
        return "list_display"
    if isinstance(value, ast.Dict):
        return "dict_display"
    if isinstance(value, ast.Set):
        return "set_display"
    if (
        isinstance(value, ast.Call)
        and isinstance(value.func, ast.Name)
        and value.func.id in {"list", "dict", "set"}
        and not value.args
        and not value.keywords
    ):
        return f"{value.func.id}_call"
    return None

def _parameter_default_items(source: str, args: ast.arguments) -> list[dict[str, Any]]:
    positional = list(getattr(args, "posonlyargs", [])) + list(args.args)
    paired: list[tuple[ast.arg, ast.expr | None]] = [(item, None) for item in positional]
    offset = len(positional) - len(args.defaults)
    for index, default in enumerate(args.defaults):
        paired[offset + index] = (positional[offset + index], default)
    paired.extend(zip(args.kwonlyargs, args.kw_defaults))
    result: list[dict[str, Any]] = []
    for parameter, default in paired:
        if default is None:
            continue
        c_kind = _container_kind(default)
        start_line = int(getattr(default, "lineno", getattr(parameter, "lineno", 1)))
        end_line = int(getattr(default, "end_lineno", start_line))
        result.append({
            "name": parameter.arg,
            "default_kind": c_kind or "non_mutable",
            "start_line": start_line,
            "end_line": end_line,
            "default_expr": _expr_text(source, default),
        })
    return result


def _routing_call_facts(
    source: str,
    node: ast.Call,
    callee: str,
    direct_name: str | None,
    attribute_name: str | None,
) -> dict[str, Any] | None:
    callee_name = attribute_name or direct_name
    if callee_name not in {"path", "re_path", "register", "include", "url"}:
        return None
    has_unpacking = any(isinstance(arg, ast.Starred) for arg in node.args) or any(
        kw.arg is None for kw in node.keywords
    )

    route_node = None
    for kw in node.keywords:
        if kw.arg in {"route", "prefix"}:
            route_node = kw.value
            break
    if route_node is None and node.args:
        if not isinstance(node.args[0], ast.Starred):
            route_node = node.args[0]

    route_status = "missing"
    route_text = None
    if route_node is not None:
        facts = _literal_facts(route_node, _expr_text(source, route_node))
        if facts.get("literal_kind") == "str":
            route_status = "str"
            route_text = facts.get("literal_text")
        else:
            route_status = "unreadable"

    view_node = None
    for kw in node.keywords:
        if kw.arg in {"view", "viewset"}:
            view_node = kw.value
            break
    if view_node is None and len(node.args) >= 2:
        if not isinstance(node.args[1], ast.Starred):
            view_node = node.args[1]

    view_status = "missing"
    view_text = None
    if view_node is not None:
        if isinstance(view_node, ast.Call):
            target_name = (
                view_node.func.attr
                if isinstance(view_node.func, ast.Attribute)
                else (view_node.func.id if isinstance(view_node.func, ast.Name) else None)
            )
            if target_name == "include":
                view_status = "include_call"
                view_text = _expr_text(source, view_node)
        if view_status != "include_call":
            try:
                view_text = ast.unparse(view_node).strip()
                view_status = "expr"
            except Exception:
                text = _expr_text(source, view_node)
                if text is not None:
                    view_text = text.strip()
                    view_status = "expr"
                else:
                    view_status = "unreadable"

    name_node = None
    for kw in node.keywords:
        if kw.arg in {"name", "basename", "base_name"}:
            name_node = kw.value
            break
    if name_node is None:
        if callee_name == "register" and len(node.args) >= 3 and not isinstance(node.args[2], ast.Starred):
            name_node = node.args[2]
        elif callee_name in {"path", "re_path"} and len(node.args) >= 4 and not isinstance(node.args[3], ast.Starred):
            name_node = node.args[3]

    name_status = "absent"
    name_text = None
    if name_node is not None:
        facts = _literal_facts(name_node, _expr_text(source, name_node))
        if facts.get("literal_kind") == "str":
            name_status = "str"
            name_text = facts.get("literal_text")
        else:
            name_status = "unreadable"

    return {
        "callee_name": callee_name,
        "has_unpacking": has_unpacking,
        "route_status": route_status,
        "route_text": route_text,
        "view_status": view_status,
        "view_text": view_text,
        "name_status": name_status,
        "name_text": name_text,
    }



def _span_cover(nodes: list[ast.AST]) -> ast.AST:
    """Build a location-only node covering every located node in the list."""
    located = [node for node in nodes if getattr(node, "lineno", None) is not None]
    start = min(located, key=lambda node: (node.lineno, getattr(node, "col_offset", 0) or 0))
    end = max(
        located,
        key=lambda node: (
            getattr(node, "end_lineno", None) or node.lineno,
            getattr(node, "end_col_offset", 0) or 0,
        ),
    )
    cover = ast.Name(id="_span", ctx=ast.Load())
    cover.lineno = start.lineno
    cover.col_offset = getattr(start, "col_offset", 0) or 0
    cover.end_lineno = getattr(end, "end_lineno", None) or end.lineno
    cover.end_col_offset = getattr(end, "end_col_offset", None) or cover.col_offset
    return cover


def _fingerprint(node: ast.AST) -> str:
    payload = ast.dump(node, annotate_fields=True, include_attributes=False)
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


def _short_source_segment(source: str, node: ast.AST | None, limit: int = 2000) -> tuple[str | None, bool]:
    value = _expr_text(source, node)
    if value is None or len(value) <= limit:
        return value, False
    return value[:limit], True


def _span(node: ast.AST, line_count: int) -> tuple[int, int, int, int]:
    start_line = int(getattr(node, "lineno", 1))
    end_line = int(getattr(node, "end_lineno", start_line))
    start_col = int(getattr(node, "col_offset", 0))
    end_col = int(getattr(node, "end_col_offset", start_col))
    if isinstance(node, ast.Module):
        start_line = 1
        end_line = max(1, line_count)
        start_col = 0
        end_col = 0
    return start_line, end_line, start_col, end_col


def _annotation(source: str, node: ast.arg | ast.AnnAssign | None) -> str | None:
    if isinstance(node, ast.arg):
        return _expr_text(source, node.annotation)
    if isinstance(node, ast.AnnAssign):
        return _expr_text(source, node.annotation)
    return None


def _expr_last_segment_node(node: ast.AST | None) -> str | None:
    if isinstance(node, ast.Name):
        return node.id
    if isinstance(node, ast.Attribute):
        return node.attr
    return None


def _call_summary(source: str, node: ast.Call, *, limit: int = 300) -> dict[str, Any]:
    callee = _expr_text(source, node.func) or ""
    args: list[str | None] = []
    for arg in node.args:
        text, _ = _short_source_segment(source, arg, limit=limit)
        args.append(text)
    keywords: dict[str, str | None] = {}
    for kw in node.keywords:
        if kw.arg is not None:
            text, _ = _short_source_segment(source, kw.value, limit=limit)
            keywords[kw.arg] = text
    return {
        "callee": callee,
        "callee_last": _expr_last_segment_node(node.func),
        "args": args,
        "keywords": keywords,
        "has_star_args": any(isinstance(arg, ast.Starred) for arg in node.args),
        "has_star_kwargs": any(kw.arg is None for kw in node.keywords),
    }


def _annotated_summary(
    source: str,
    annotation: ast.expr | None,
    *,
    limit: int = 300,
) -> tuple[str | None, list[dict[str, Any]]]:
    if not isinstance(annotation, ast.Subscript):
        return None, []
    if _expr_last_segment_node(annotation.value) != "Annotated":
        return None, []
    elts = list(annotation.slice.elts) if isinstance(annotation.slice, ast.Tuple) else [annotation.slice]
    if len(elts) < 2:
        return None, []
    base_expr, _ = _short_source_segment(source, elts[0], limit=limit)
    metadata: list[dict[str, Any]] = []
    for item in elts[1:]:
        expr, _ = _short_source_segment(source, item, limit=limit)
        metadata.append({
            "expr": expr,
            "call": _call_summary(source, item, limit=limit) if isinstance(item, ast.Call) else None,
        })
    return base_expr, metadata


def _function_body_kind(body: list[ast.stmt]) -> str:
    """Classify a function body generically after ignoring an optional leading docstring."""
    stmts = list(body)
    if (
        stmts
        and isinstance(stmts[0], ast.Expr)
        and isinstance(stmts[0].value, ast.Constant)
        and isinstance(stmts[0].value.value, str)
    ):
        stmts = stmts[1:]
    if not stmts:
        return "pass_only"

    def _is_noop(stmt: ast.stmt) -> bool:
        if isinstance(stmt, ast.Pass):
            return True
        if isinstance(stmt, ast.Expr) and isinstance(stmt.value, ast.Constant) and stmt.value.value is Ellipsis:
            return True
        if isinstance(stmt, ast.Return) and (
            stmt.value is None or (isinstance(stmt.value, ast.Constant) and stmt.value.value is None)
        ):
            return True
        return False

    if all(_is_noop(stmt) for stmt in stmts):
        return "pass_only"

    if len(stmts) == 1 and isinstance(stmts[0], ast.Raise) and stmts[0].exc is not None:
        exc = stmts[0].exc
        exc_name = _expr_last_segment_node(exc.func) if isinstance(exc, ast.Call) else _expr_last_segment_node(exc)
        if exc_name == "NotImplementedError":
            return "not_implemented"

    return "statements"


def _decorator_summary(source: str, decorator: ast.expr, index: int) -> dict[str, Any]:
    expression = _expr_text(source, decorator) or ""
    is_call = isinstance(decorator, ast.Call)
    call_info = _call_summary(source, decorator) if is_call else None
    name = call_info["callee_last"] if call_info is not None else _expr_last_segment_node(decorator)
    return {
        "expression": expression,
        "index": index,
        "name": name,
        "is_call": is_call,
        "call": call_info,
    }


def _function_signature(source: str, node: ast.FunctionDef | ast.AsyncFunctionDef) -> dict[str, Any]:
    args = node.args
    positional = list(getattr(args, "posonlyargs", [])) + list(args.args)
    defaults_start = len(positional) - len(args.defaults)
    parameters: list[dict[str, Any]] = []
    for index, item in enumerate(positional):
        default_node = args.defaults[index - defaults_start] if index >= defaults_start else None
        default_expr = _short_source_segment(source, default_node, limit=300)[0] if default_node is not None else None
        default_call = _call_summary(source, default_node) if isinstance(default_node, ast.Call) else None
        ann_base, ann_meta = _annotated_summary(source, item.annotation)
        parameters.append(
            {
                "name": item.arg,
                "kind": "positional_only" if index < len(getattr(args, "posonlyargs", [])) else "positional",
                "annotation": _annotation(source, item),
                "has_default": default_node is not None,
                "default_expr": default_expr,
                "default_call": default_call,
                "annotated_base": ann_base,
                "annotated_metadata": ann_meta,
            }
        )
    if args.vararg is not None:
        ann_base, ann_meta = _annotated_summary(source, args.vararg.annotation)
        parameters.append({
            "name": args.vararg.arg,
            "kind": "vararg",
            "annotation": _annotation(source, args.vararg),
            "annotated_base": ann_base,
            "annotated_metadata": ann_meta,
        })
    for item, default in zip(args.kwonlyargs, args.kw_defaults):
        default_expr = _short_source_segment(source, default, limit=300)[0] if default is not None else None
        default_call = _call_summary(source, default) if isinstance(default, ast.Call) else None
        ann_base, ann_meta = _annotated_summary(source, item.annotation)
        parameters.append(
            {
                "name": item.arg,
                "kind": "keyword_only",
                "annotation": _annotation(source, item),
                "has_default": default is not None,
                "default_expr": default_expr,
                "default_call": default_call,
                "annotated_base": ann_base,
                "annotated_metadata": ann_meta,
            }
        )
    if args.kwarg is not None:
        ann_base, ann_meta = _annotated_summary(source, args.kwarg.annotation)
        parameters.append({
            "name": args.kwarg.arg,
            "kind": "kwarg",
            "annotation": _annotation(source, args.kwarg),
            "annotated_base": ann_base,
            "annotated_metadata": ann_meta,
        })
    return {
        "parameters": parameters,
        "returns": _expr_text(source, node.returns),
    }


class _StructureVisitor(ast.NodeVisitor):
    def __init__(self, source: str, path: str, side: str) -> None:
        self.source = source
        self._line_count = len(_cached_source_lines(source))
        self.path = path
        self.side = side
        self.nodes: list[dict[str, Any]] = []
        self.scope: list[str] = []
        self.scope_kinds: list[str] = []
        self.class_stack: list[str] = []
        self.function_kind_stack: list[str] = []
        self.imports: list[str] = []
        self.imported_symbols: dict[str, str] = {}
        self.file_decorators: list[dict[str, Any]] = []
        self.top_level_functions: list[str] = []
        self.function_depth = 0
        self.control_depth = 0
        self.in_exception_group = False
        self.has_permission_classes_assign = False
        self.is_squashed_migration = False
        self._inside_create_model_depth = 0
        self._with_context_call_ids: set[int] = set()
        self._global_counts: list[int] = []
        self._counts: Counter[str] = Counter()

    def _qualified_name(self, name: str | None = None) -> str:
        values = [*self.scope]
        if name:
            values.append(name)
        return ".".join(values) if values else "<module>"

    def _innermost_scope_kind(self) -> str:
        return self.scope_kinds[-1] if self.scope_kinds else "module"

    def _add_node(
        self,
        kind: str,
        node: ast.AST,
        name: str | None,
        qualified_name: str,
        match_key: str,
        details: dict[str, Any] | None = None,
        source_node: ast.AST | None = None,
        segment_limit: int = 2000,
    ) -> dict[str, Any]:
        start_line, end_line, start_col, end_col = _span(node, self._line_count)
        segment, truncated = _short_source_segment(self.source, source_node or node, limit=segment_limit)
        self._counts[match_key] += 1
        occurrence = self._counts[match_key]
        result: dict[str, Any] = {
            "kind": kind,
            "node_id": f"{self.side}:{kind}:{match_key}:{occurrence}",
            "name": name,
            "qualified_name": qualified_name,
            "match_key": match_key,
            "start_line": start_line,
            "end_line": end_line,
            "start_col": start_col,
            "end_col": end_col,
            "source_segment": segment,
            "fingerprint": _fingerprint(source_node or node),
        }
        if truncated:
            result["source_segment_truncated"] = True
        if details:
            result["details"] = details
        self.nodes.append(result)
        return result

    def visit_Import(self, node: ast.Import) -> None:
        for alias in node.names:
            if alias.name:
                self.imports.append(alias.name)
                local = alias.asname or alias.name.split(".", 1)[0]
                self.imported_symbols[local] = alias.name
        self.generic_visit(node)

    def visit_ImportFrom(self, node: ast.ImportFrom) -> None:
        if node.module:
            self.imports.append(node.module)
        for alias in node.names:
            if not alias.name:
                continue
            if alias.name == "*":
                if node.module:
                    self.imported_symbols[f"*:{node.module}"] = f"{node.module}.*"
                continue
            local = alias.asname or alias.name
            self.imported_symbols[local] = f"{node.module}.{alias.name}" if node.module else alias.name
        self.generic_visit(node)

    def _decorators(
        self,
        node: ast.FunctionDef | ast.AsyncFunctionDef | ast.ClassDef,
        owner: str,
    ) -> tuple[list[str], list[dict[str, Any]]]:
        values: list[str] = []
        summaries: list[dict[str, Any]] = []
        for index, decorator in enumerate(node.decorator_list):
            summary = _decorator_summary(self.source, decorator, index)
            expression = str(summary["expression"])
            values.append(expression)
            summaries.append(summary)
            self.file_decorators.append({"owner": owner, **summary})
            self._add_node(
                "decorator",
                decorator,
                expression,
                f"{owner}.@{index}",
                f"decorator:{owner}:{index}",
                {
                    "owner": owner,
                    "expression": expression,
                    "index": index,
                    "decorator_summary": summary,
                },
                decorator,
            )
        return values, summaries

    def visit_ClassDef(self, node: ast.ClassDef) -> None:
        qualified_name = self._qualified_name(node.name)
        decorators, decorator_summaries = self._decorators(node, qualified_name)
        for decorator in node.decorator_list:
            self.visit(decorator)
        base_expressions = [_expr_text(self.source, base) for base in node.bases]
        base_resolution = resolve_class_bases(base_expressions)
        member_names: list[str] = []
        method_names: list[str] = []
        for stmt in node.body:
            if isinstance(stmt, (ast.Assign, ast.AnnAssign)):
                for target in self._field_targets(stmt):
                    if target.id not in member_names:
                        member_names.append(target.id)
            elif isinstance(stmt, (ast.FunctionDef, ast.AsyncFunctionDef)):
                if stmt.name not in method_names:
                    method_names.append(stmt.name)
        class_details: dict[str, Any] = {
            "bases": base_expressions,
            "decorators": decorators,
            "decorator_summaries": decorator_summaries,
            "member_names": member_names,
            "method_names": method_names,
            **base_resolution,
        }
        if node.name == "Meta":
            meta_ro_all = False
            for stmt in node.body:
                if isinstance(stmt, (ast.Assign, ast.AnnAssign)) and stmt.value is not None:
                    targets = self._field_targets(stmt)
                    if any(t.id == "read_only_fields" for t in targets):
                        if isinstance(stmt.value, ast.Constant) and stmt.value.value == "__all__":
                            meta_ro_all = True
            class_details["meta_read_only_all"] = meta_ro_all
        self._add_node(
            "class",
            node,
            node.name,
            qualified_name,
            f"class:{qualified_name}",
            class_details,
        )
        for base in node.bases:
            self.visit(base)
        for keyword in node.keywords:
            self.visit(keyword.value)
        saved_depth = self.control_depth
        self.control_depth = 0
        self.scope.append(node.name)
        self.scope_kinds.append("class")
        self.class_stack.append(node.name)
        for item in node.body:
            self.visit(item)
        self.class_stack.pop()
        self.scope_kinds.pop()
        self.scope.pop()
        self.control_depth = saved_depth

    def _visit_function(self, node: ast.FunctionDef | ast.AsyncFunctionDef) -> None:
        kind = "async_function" if isinstance(node, ast.AsyncFunctionDef) else "function"
        if not self.scope:
            self.top_level_functions.append(node.name)
        qualified_name = self._qualified_name(node.name)
        decorators, decorator_summaries = self._decorators(node, qualified_name)
        param_defaults = _parameter_default_items(self.source, node.args)
        details = {
            "signature": _function_signature(self.source, node),
            "decorators": decorators,
            "decorator_summaries": decorator_summaries,
            "is_async": kind == "async_function",
            "body_kind": _function_body_kind(node.body),
            # 006 records literal bindings and function-body global statements as
            # their own nodes. These flags tell old-snapshot fallback not to
            # scan this function again.
            "literal_bindings_recorded": True,
            "contains_global_statement": False,
            "parameter_defaults_recorded": True,
            "parameter_defaults": param_defaults,
        }
        self._add_node(
            kind,
            node,
            node.name,
            qualified_name,
            f"{kind}:{qualified_name}",
            details,
        )
        self._record_parameter_defaults(node, qualified_name)
        for decorator in node.decorator_list:
            self.visit(decorator)
        for default in [*node.args.defaults, *node.args.kw_defaults]:
            if default is not None:
                self.visit(default)
        for item in [*node.args.posonlyargs, *node.args.args, *node.args.kwonlyargs]:
            if item.annotation is not None:
                self.visit(item.annotation)
        if node.args.vararg and node.args.vararg.annotation:
            self.visit(node.args.vararg.annotation)
        if node.args.kwarg and node.args.kwarg.annotation:
            self.visit(node.args.kwarg.annotation)
        if node.returns is not None:
            self.visit(node.returns)
        self.scope.append(node.name)
        self.scope_kinds.append("function")
        self.function_kind_stack.append(kind)
        self._global_counts.append(0)
        self.function_depth += 1
        saved_depth = self.control_depth
        self.control_depth = 0
        for item in node.body:
            self.visit(item)
        self.control_depth = saved_depth
        self.function_depth -= 1
        global_count = self._global_counts.pop()
        self.function_kind_stack.pop()
        self.scope_kinds.pop()
        self.scope.pop()
        details["contains_global_statement"] = global_count > 0

    def visit_FunctionDef(self, node: ast.FunctionDef) -> None:
        self._visit_function(node)

    def visit_AsyncFunctionDef(self, node: ast.AsyncFunctionDef) -> None:
        self._visit_function(node)

    def _field_targets(self, node: ast.Assign | ast.AnnAssign) -> list[ast.Name]:
        targets: list[ast.AST] = []
        if isinstance(node, ast.Assign):
            targets.extend(node.targets)
        else:
            targets.append(node.target)
        result: list[ast.Name] = []
        for target in targets:
            if isinstance(target, ast.Name):
                result.append(target)
            elif isinstance(target, (ast.Tuple, ast.List)):
                result.extend(item for item in target.elts if isinstance(item, ast.Name))
        return result

    def _meta_list_members(self, value: ast.AST | None) -> dict[str, Any]:
        if isinstance(value, ast.Constant) and value.value == "__all__":
            return {"meta_list_kind": "all", "meta_list_members": None, "meta_list_readable": True}
        if isinstance(value, (ast.List, ast.Tuple)):
            members: list[str] = []
            for element in value.elts:
                if isinstance(element, ast.Constant) and isinstance(element.value, str):
                    members.append(element.value)
                else:
                    return {"meta_list_kind": "list", "meta_list_members": None, "meta_list_readable": False}
            return {"meta_list_kind": "list", "meta_list_members": members, "meta_list_readable": True}
        return {"meta_list_kind": "other", "meta_list_members": None, "meta_list_readable": False}

    def _call_keyword_presence(self, value: ast.AST | None) -> dict[str, Any]:
        if not isinstance(value, ast.Call):
            return {}
        keyword_names = [item.arg for item in value.keywords if isinstance(item.arg, str)]
        has_default = "default" in keyword_names
        has_null = "null" in keyword_names
        default_facts = None
        null_literal = None
        for item in value.keywords:
            if item.arg == "default":
                default_facts = _literal_facts(item.value, _expr_text(self.source, item.value))
                default_facts = {**default_facts, "default_present": True}
            if item.arg == "null":
                if isinstance(item.value, ast.Constant) and isinstance(item.value.value, bool):
                    null_literal = item.value.value
                else:
                    null_literal = "unreadable"
        return {
            "value_keyword_names": keyword_names,
            "has_default_keyword": has_default,
            "has_null_keyword": has_null,
            "default_literal": default_facts,
            "null_literal": null_literal,
        }

    def _visit_field(self, node: ast.Assign | ast.AnnAssign) -> None:
        if self.function_depth == 0 and (not self.scope or self.scope):
            scope = ".".join(self.scope) or "<module>"
            value = node.value if isinstance(node, (ast.Assign, ast.AnnAssign)) else None
            if value is None:
                value_form = "no_value"
            else:
                value_form = _container_kind(value) or "not_mutable"
            nested_meta = len(self.scope) >= 1 and self.scope[-1] == "Meta"
            for target in self._field_targets(node):
                if target.id == "permission_classes":
                    self.has_permission_classes_assign = True
                if target.id == "replaces" and self.class_stack and self.class_stack[-1] == "Migration":
                    self.is_squashed_migration = True
                qualified_name = f"{scope}.{target.id}"
                ann_node = node.annotation if isinstance(node, ast.AnnAssign) else None
                ann_base, ann_meta = _annotated_summary(self.source, ann_node)
                value_expr = _short_source_segment(self.source, value, limit=500)[0] if value is not None else None
                value_call = _call_summary(self.source, value) if isinstance(value, ast.Call) else None
                details = {
                    "scope": scope,
                    "annotation": _annotation(self.source, node if isinstance(node, ast.AnnAssign) else None),
                    "is_annotated": isinstance(node, ast.AnnAssign),
                    "has_value": value is not None,
                    "value_expr": value_expr,
                    "value_call": value_call,
                    "annotated_base": ann_base,
                    "annotated_metadata": ann_meta,
                    "value_fingerprint": _fingerprint(value) if value is not None else None,
                    "value_form": value_form,
                }
                details.update(self._call_keyword_presence(value))
                if nested_meta and target.id in {"fields", "exclude", "read_only_fields"}:
                    details["meta_option"] = target.id
                    details.update(self._meta_list_members(value))
                elif nested_meta and target.id == "extra_kwargs":
                    details["meta_option"] = target.id
                if len(self.scope) == 0 and target.id in SENSITIVE_SETTING_NAMES:
                    details["sensitive_setting_name"] = target.id
                if len(self.scope) == 0 and target.id in DRF_GLOBAL_SETTING_NAMES:
                    details["drf_global_setting_name"] = target.id
                seg_limit = 8000 if (len(self.scope) == 0 and target.id == "REST_FRAMEWORK") else 2000
                self._add_node(
                    "field",
                    node,
                    target.id,
                    qualified_name,
                    f"field:{qualified_name}",
                    details,
                    segment_limit=seg_limit,
                )

    def visit_Assign(self, node: ast.Assign) -> None:
        self._visit_field(node)
        self._record_assignment(node)
        self.generic_visit(node)

    def visit_AnnAssign(self, node: ast.AnnAssign) -> None:
        self._visit_field(node)
        self._record_assignment(node)
        self.generic_visit(node)

    def _record_parameter_defaults(self, node: ast.FunctionDef | ast.AsyncFunctionDef, qualified_name: str) -> None:
        args = node.args
        positional = list(getattr(args, "posonlyargs", [])) + list(args.args)
        paired: list[tuple[ast.arg, ast.expr | None]] = [(item, None) for item in positional]
        offset = len(positional) - len(args.defaults)
        for index, default in enumerate(args.defaults):
            paired[offset + index] = (positional[offset + index], default)
        paired.extend(zip(args.kwonlyargs, args.kw_defaults))
        for parameter, default in paired:
            if default is None:
                continue
            facts = _literal_facts(default, _expr_text(self.source, default))
            cover = _span_cover([parameter, default])
            qualified = f"{qualified_name}.{parameter.arg}"
            self._add_node(
                "literal_binding",
                cover,
                parameter.arg,
                qualified,
                f"literal:{qualified}:parameter_default:{parameter.lineno}:{parameter.col_offset}",
                {"binding_name": parameter.arg, "binding_form": "parameter_default", **facts},
                cover,
            )

    def _record_assignment(self, node: ast.Assign | ast.AnnAssign) -> None:
        value = node.value
        if value is None:
            return
        facts = _literal_facts(value, _expr_text(self.source, value))
        targets = list(node.targets) if isinstance(node, ast.Assign) else [node.target]
        for target in targets:
            if isinstance(target, ast.Name):
                binding_name, binding_form = target.id, "name_assignment"
                if target.id == "permission_classes":
                    self.has_permission_classes_assign = True
            elif isinstance(target, ast.Attribute):
                binding_name, binding_form = target.attr, "attribute_assignment"
                if target.attr == "permission_classes":
                    self.has_permission_classes_assign = True
            elif (
                isinstance(target, ast.Subscript)
                and self._innermost_scope_kind() == "module"
                and isinstance(target.value, ast.Name)
                and target.value.id == "REST_FRAMEWORK"
            ):
                key_name = (
                    target.slice.value
                    if isinstance(target.slice, ast.Constant) and isinstance(target.slice.value, str)
                    else None
                )
                self._add_node(
                    "setting_subscript",
                    node,
                    key_name or "<dynamic>",
                    f"<module>.REST_FRAMEWORK[{key_name or '<dynamic>'}]",
                    f"setting_subscript:REST_FRAMEWORK:{key_name or node.lineno}",
                    {
                        "setting_name": "REST_FRAMEWORK",
                        "key_name": key_name,
                        "key_readable": key_name is not None,
                    },
                    segment_limit=4000,
                )
                continue
            else:
                continue
            qualified = self._qualified_name(binding_name)
            self._add_node(
                "literal_binding",
                node,
                binding_name,
                qualified,
                f"literal:{qualified}:{binding_form}:{target.lineno}:{target.col_offset}",
                {"binding_name": binding_name, "binding_form": binding_form, **facts},
            )
        if self._innermost_scope_kind() == "function":
            return
        kind = _container_kind(value)
        if kind is None:
            return
        labels = [text for target in targets if (text := _expr_text(self.source, target))]
        qualified = self._qualified_name()
        scope_kind = self._innermost_scope_kind()
        owner_class_name = self.class_stack[-1] if (scope_kind == "class" and self.class_stack) else None
        in_meta_class = scope_kind == "class" and owner_class_name == "Meta"
        self._add_node(
            "mutable_state",
            node,
            labels[0] if len(labels) == 1 else None,
            qualified,
            f"mutable:{qualified}:mutable_binding:{node.lineno}:{node.col_offset}",
            {
                "mutable_state_form": "mutable_binding",
                "binding_targets": labels,
                "value_kind": kind,
                "scope_kind": scope_kind,
                "owner_class_name": owner_class_name,
                "in_meta_class": in_meta_class,
            },
        )

    def visit_Global(self, node: ast.Global) -> None:
        # Class and module global statements are legal but are not this rule's object.
        if self._innermost_scope_kind() != "function" or not self._global_counts:
            return
        self._global_counts[-1] += 1
        qualified = self._qualified_name()
        self._add_node(
            "mutable_state",
            node,
            ",".join(node.names),
            qualified,
            f"mutable:{qualified}:global_statement:{node.lineno}:{node.col_offset}",
            {
                "mutable_state_form": "global_statement",
                "binding_targets": list(node.names),
                "value_kind": None,
            },
        )

    def visit_Call(self, node: ast.Call) -> None:
        callee = _expr_text(self.source, node.func) or ""
        direct_name = node.func.id if isinstance(node.func, ast.Name) else None
        attribute_name = node.func.attr if isinstance(node.func, ast.Attribute) else None
        receiver_last_segment = None
        path_open = False
        if isinstance(node.func, ast.Attribute) and node.func.attr == "open":
            receiver = node.func.value
            if isinstance(receiver, ast.Call):
                if isinstance(receiver.func, ast.Name):
                    receiver_last_segment = receiver.func.id
                elif isinstance(receiver.func, ast.Attribute):
                    receiver_last_segment = receiver.func.attr
                path_open = receiver_last_segment == "Path"
            elif isinstance(receiver, ast.Name):
                receiver_last_segment = receiver.id
        keyword_names = [item.arg for item in node.keywords if isinstance(item.arg, str)]
        has_star_args = any(isinstance(arg, ast.Starred) for arg in node.args)
        has_star_kwargs = any(item.arg is None for item in node.keywords)
        has_default = "default" in keyword_names
        has_null = "null" in keyword_names
        default_literal = None
        null_literal = None
        for item in node.keywords:
            if item.arg == "default":
                default_literal = _literal_facts(item.value, _expr_text(self.source, item.value))
            if item.arg == "null":
                if isinstance(item.value, ast.Constant) and isinstance(item.value.value, bool):
                    null_literal = item.value.value
                else:
                    null_literal = "unreadable"
        qualified_name = self._qualified_name()
        match_key = f"call:{qualified_name}:{callee}"
        call_last = attribute_name or direct_name
        in_create_model = self._inside_create_model_depth > 0
        self._add_node(
            "call",
            node,
            callee,
            qualified_name,
            match_key,
            {
                "callee": callee,
                "direct_callee_name": direct_name,
                "attribute_callee_name": attribute_name,
                "receiver_last_segment": receiver_last_segment,
                "is_path_open": path_open,
                "args_count": len(node.args),
                "keyword_names": keyword_names,
                "has_star_args": has_star_args,
                "has_star_kwargs": has_star_kwargs,
                "in_create_model": in_create_model,
                "has_default_keyword": has_default,
                "has_null_keyword": has_null,
                "default_literal": default_literal,
                "null_literal": null_literal,
                "used_as_with_context": id(node) in self._with_context_call_ids,
                "enclosing_function_kind": self.function_kind_stack[-1] if self.function_kind_stack else None,
                "call_summary": _call_summary(self.source, node),
                "routing_call": _routing_call_facts(self.source, node, callee, direct_name, attribute_name),
            },
        )
        for keyword in node.keywords:
            if not isinstance(keyword.arg, str):
                continue
            facts = _literal_facts(keyword.value, _expr_text(self.source, keyword.value))
            qualified = self._qualified_name(keyword.arg)
            self._add_node(
                "literal_binding",
                keyword,
                keyword.arg,
                qualified,
                f"literal:{qualified}:keyword_argument:{keyword.lineno}:{keyword.col_offset}",
                {"binding_name": keyword.arg, "binding_form": "keyword_argument", **facts},
            )
        if call_last == "CreateModel":
            self._inside_create_model_depth += 1
        self.generic_visit(node)
        if call_last == "CreateModel":
            self._inside_create_model_depth -= 1


    def visit_Assert(self, node: ast.Assert) -> None:
        test_expr = _expr_text(self.source, node.test)
        msg_expr = _expr_text(self.source, node.msg) if node.msg else None
        qualified_name = self._qualified_name()
        match_key = f"assert:{qualified_name}:{node.lineno}:{node.col_offset}"
        self._add_node(
            "assert_statement",
            node,
            "assert",
            qualified_name,
            match_key,
            {
                "statement_kind": "Assert",
                "test_expression": test_expr,
                "msg_expression": msg_expr,
            },
        )
        self.generic_visit(node)

    def visit_Lambda(self, node: ast.Lambda) -> None:
        param_defaults = _parameter_default_items(self.source, node.args)
        if param_defaults:
            qualified_name = self._qualified_name("<lambda>")
            match_key = f"lambda_defaults:{qualified_name}:{node.lineno}:{node.col_offset}"
            self._add_node(
                "lambda_defaults",
                node,
                "<lambda>",
                qualified_name,
                match_key,
                {
                    "parameter_defaults_recorded": True,
                    "parameter_defaults": param_defaults,
                },
            )
        self.generic_visit(node)

    def visit_ExceptHandler(self, node: ast.ExceptHandler) -> None:
        exception_type = _expr_text(self.source, node.type)
        qualified_name = self._qualified_name()
        match_key = f"except:{qualified_name}:{getattr(node, 'lineno', 0)}"
        self._add_node(
            "except_handler",
            node,
            node.name,
            qualified_name,
            match_key,
            {
                "exception_type": exception_type,
                "bound_name": node.name,
                "handler_type_names": _exception_type_names(node.type),
                "handler_body_is_single_pass": len(node.body) == 1 and isinstance(node.body[0], ast.Pass),
                "ordinary_handler": not self.in_exception_group,
            },
        )
        previous = self.in_exception_group
        self.in_exception_group = False
        self.generic_visit(node)
        self.in_exception_group = previous

    def _add_control(self, node: ast.AST, control_kind: str, *, is_elif: bool = False) -> None:
        qualified_name = self._qualified_name()
        details: dict[str, Any] = {
            "control_kind": control_kind,
            "nesting_depth": self.control_depth,
        }
        if control_kind == "if":
            details["is_elif"] = is_elif
        self._add_node(
            "control_flow",
            node,
            control_kind,
            qualified_name,
            f"control:{qualified_name}:{control_kind}:{getattr(node, 'lineno', 0)}",
            details,
        )

    def _enter_control(self, node: ast.AST, control_kind: str) -> None:
        self.control_depth += 1
        self._add_control(node, control_kind)
        self.generic_visit(node)
        self.control_depth -= 1

    def _mark_with_calls(self, node: ast.With | ast.AsyncWith) -> None:
        for item in node.items:
            if isinstance(item.context_expr, ast.Call):
                self._with_context_call_ids.add(id(item.context_expr))

    def _visit_if(self, node: ast.If, *, elif_chain: bool) -> None:
        # A lone if in orelse is the AST form of elif. It does not add a level.
        if not elif_chain:
            self.control_depth += 1
        self._add_control(node, "if", is_elif=elif_chain)
        self.visit(node.test)
        for statement in node.body:
            self.visit(statement)
        if len(node.orelse) == 1 and isinstance(node.orelse[0], ast.If):
            self._visit_if(node.orelse[0], elif_chain=True)
        else:
            for statement in node.orelse:
                self.visit(statement)
        if not elif_chain:
            self.control_depth -= 1

    def visit_If(self, node: ast.If) -> None:
        self._visit_if(node, elif_chain=False)

    def visit_For(self, node: ast.For) -> None:
        self._enter_control(node, "for")

    def visit_AsyncFor(self, node: ast.AsyncFor) -> None:
        self._enter_control(node, "async_for")

    def visit_While(self, node: ast.While) -> None:
        self._enter_control(node, "while")

    def visit_With(self, node: ast.With) -> None:
        self._mark_with_calls(node)
        self._enter_control(node, "with")

    def visit_AsyncWith(self, node: ast.AsyncWith) -> None:
        self._mark_with_calls(node)
        self._enter_control(node, "async_with")

    def visit_Try(self, node: ast.Try) -> None:
        self._enter_control(node, "try")

    def visit_TryStar(self, node: ast.TryStar) -> None:
        self.control_depth += 1
        self._add_control(node, "try_star")
        for item in node.body:
            self.visit(item)
        previous = self.in_exception_group
        self.in_exception_group = True
        for handler in node.handlers:
            self.visit(handler)
        self.in_exception_group = previous
        for item in node.orelse:
            self.visit(item)
        for item in node.finalbody:
            self.visit(item)
        self.control_depth -= 1


def parse_python_source(
    source: str,
    path: str,
    side: str,
    *,
    base_resolver: BaseResolutionEngine | None = None,
    framework_config: FrameworkConfig | None = None,
) -> ParsedStructure:
    try:
        tree = ast.parse(source, filename=path, type_comments=True)
    except SyntaxError as exc:
        return {
            "status": "failed",
            "path": path,
            "side": side,
            "nodes": [],
            "error": {
                "code": "syntax_error",
                "message": str(exc),
                "line": exc.lineno,
                "column": exc.offset,
            },
        }
    visitor = _StructureVisitor(source, path, side)
    line_count = max(1, len(source.splitlines()))
    module = ast.Module(body=[], type_ignores=[])
    module_node = visitor._add_node("module", module, "<module>", "<module>", f"module:{path}")
    visitor.visit(tree)
    module_node["details"] = {
        "has_permission_classes_assign": visitor.has_permission_classes_assign,
        "is_squashed_migration": visitor.is_squashed_migration,
        "imports": list(dict.fromkeys(visitor.imports)),
        "imported_symbols": dict(visitor.imported_symbols),
        "file_decorators": visitor.file_decorators,
        "function_names": list(dict.fromkeys(visitor.top_level_functions)),
    }
    if base_resolver is not None:
        base_resolver.resolve_file_classes(path, tree, visitor.nodes)
    else:
        resolve_same_file_class_bases(path, tree, visitor.nodes, framework_config=framework_config)
    return {
        "status": "ok",
        "path": path,
        "side": side,
        "nodes": visitor.nodes,
        "error": None,
    }


def _changed_lines(file_item: dict[str, Any], side: str) -> list[int]:
    values: set[int] = set()
    for hunk in file_item.get("hunks", []):
        for line in hunk.get("lines", []):
            if side == "head" and line.get("kind") == "add" and line.get("new_line") is not None:
                values.add(int(line["new_line"]))
            if side == "base" and line.get("kind") == "delete" and line.get("old_line") is not None:
                values.add(int(line["old_line"]))
    return sorted(values)


def _map_nodes(parsed: ParsedStructure, changed_lines: list[int]) -> list[dict[str, Any]]:
    if parsed["status"] != "ok":
        return []
    mapped: list[dict[str, Any]] = []
    for node in parsed["nodes"]:
        overlap = [line for line in changed_lines if node["start_line"] <= line <= node["end_line"]]
        if not overlap and node.get("kind") != "module":
            continue
        copy = dict(node)
        copy["side"] = parsed["side"]
        copy["changed_lines"] = overlap
        mapped.append(copy)
    return mapped


def _snapshot(node: dict[str, Any] | None) -> dict[str, Any] | None:
    if node is None:
        return None
    return {key: value for key, value in node.items() if key not in {"side"}}


def _change(
    change_type: str,
    kind: str,
    before: dict[str, Any] | None,
    after: dict[str, Any] | None,
) -> dict[str, Any]:
    evidence = sorted(set((before or {}).get("changed_lines", []) + (after or {}).get("changed_lines", [])))
    location = after or before or {}
    return {
        "type": change_type,
        "kind": kind,
        "match_key": location.get("match_key"),
        "node_id": location.get("node_id"),
        "evidence_lines": evidence,
        "location": {
            "start_line": location.get("start_line"),
            "end_line": location.get("end_line"),
            "start_col": location.get("start_col"),
            "end_col": location.get("end_col"),
        },
        "before": _snapshot(before),
        "after": _snapshot(after),
    }


def _structural_changes(base_nodes: list[dict[str, Any]], head_nodes: list[dict[str, Any]]) -> list[dict[str, Any]]:
    base_by_key: dict[str, list[dict[str, Any]]] = defaultdict(list)
    head_by_key: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for node in base_nodes:
        if node["kind"] != "module":
            base_by_key[node["match_key"]].append(node)
    for node in head_nodes:
        if node["kind"] != "module":
            head_by_key[node["match_key"]].append(node)

    changes: list[dict[str, Any]] = []
    for key in sorted(set(base_by_key) | set(head_by_key)):
        before_items = base_by_key.get(key, [])
        after_items = head_by_key.get(key, [])
        pairs = max(len(before_items), len(after_items))
        for index in range(pairs):
            before = before_items[index] if index < len(before_items) else None
            after = after_items[index] if index < len(after_items) else None
            kind = (after or before)["kind"]
            # Smell-only nodes stay out of the coarse structural change list.
            # A new if, binding, or global must not become node_added for the
            # path-based api/auth/data/config rules.
            if kind in {
                "control_flow",
                "literal_binding",
                "mutable_state",
                "assert_statement",
                "lambda_defaults",
                "setting_subscript",
            }:
                continue
            if before is None:
                change_type = "decorator_added" if kind == "decorator" else "node_added"
                changes.append(_change(change_type, kind, None, after))
                continue
            if after is None:
                change_type = "decorator_removed" if kind == "decorator" else "node_removed"
                changes.append(_change(change_type, kind, before, None))
                continue

            before_details = before.get("details", {})
            after_details = after.get("details", {})
            if kind in {"function", "async_function"}:
                if before_details.get("signature") != after_details.get("signature"):
                    changes.append(_change("signature_changed", kind, before, after))
                elif before["fingerprint"] != after["fingerprint"]:
                    changes.append(_change("function_touched", kind, before, after))
            elif kind == "class":
                if before_details != after_details or before["fingerprint"] != after["fingerprint"]:
                    changes.append(_change("class_touched", kind, before, after))
            elif kind == "decorator":
                if before_details.get("expression") != after_details.get("expression"):
                    changes.append(_change("decorator_removed", kind, before, None))
                    changes.append(_change("decorator_added", kind, None, after))
            elif kind == "field":
                if before["fingerprint"] != after["fingerprint"] or before_details != after_details:
                    changes.append(_change("field_modified", kind, before, after))
            elif kind == "call":
                if before["fingerprint"] != after["fingerprint"] or before_details != after_details:
                    changes.append(_change("call_touched", kind, before, after))
            elif kind == "except_handler":
                if before_details != after_details or before["fingerprint"] != after["fingerprint"]:
                    changes.append(_change("exception_handler_changed", kind, before, after))
    return changes




class PythonAstParser:
    """Concrete LanguageParser implementation for Python source files via stdlib ``ast``."""

    language: str = "python"
    extensions: frozenset[str] = PYTHON_EXTENSIONS

    def supports(self, path: str, role: str) -> bool:
        return role in PYTHON_ROLES and str(path).lower().endswith(".py")

    def parse_source(
        self,
        source: str,
        path: str,
        side: str,
        changed_lines: list[int] | None = None,
    ) -> ParsedStructure:
        return self.parse_source_with_resolver(
            source,
            path,
            side,
            changed_lines=changed_lines,
        )

    def parse_source_with_resolver(
        self,
        source: str,
        path: str,
        side: str,
        *,
        changed_lines: list[int] | None = None,
        base_resolver: BaseResolutionEngine | None = None,
        framework_config: FrameworkConfig | None = None,
    ) -> ParsedStructure:
        parsed = parse_python_source(
            source,
            path,
            side,
            base_resolver=base_resolver,
            framework_config=framework_config,
        )
        if changed_lines is not None:
            parsed["nodes"] = _map_nodes(parsed, changed_lines)
        return parsed

    def diff_structures(
        self,
        base_nodes: list[dict[str, Any]],
        head_nodes: list[dict[str, Any]],
    ) -> list[dict[str, Any]]:
        return _structural_changes(base_nodes, head_nodes)


# Public helper aliases consumed by domain rule detectors.
exception_type_names = _exception_type_names
expr_text = _expr_text
literal_facts = _literal_facts
container_kind = _container_kind
changed_lines_for_side = _changed_lines
