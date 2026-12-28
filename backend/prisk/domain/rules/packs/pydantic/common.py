"""Shared Pydantic BaseModel / BaseSettings AST helpers (strictly independent of other packs)."""

from __future__ import annotations

import ast
from typing import Any

from ....ast.framework_bases import (
    NATIVE_PYDANTIC_MODEL_BASES,
    NATIVE_PYDANTIC_SETTINGS_BASES,
    classify_class_framework_bases,
)
from ...core.base import (
    expr_last_segment as _expr_last_segment,
    nodes_by_side as _nodes,
    parse_expr as _parse_expr,
    parse_module as _parse_module,
    parse_statement as _parse_statement,
)


RESPONSE_MODEL_SUFFIXES: tuple[str, ...] = (
    "Response",
    "Out",
    "Output",
    "DTO",
    "Read",
    "Public",
    "View",
)

PYDANTIC_VALIDATOR_DECORATORS: frozenset[str] = frozenset({
    "field_validator",
    "model_validator",
    "validator",
    "root_validator",
})


def classify_pydantic_class(
    klass: dict[str, Any],
    *,
    include_model: bool = True,
    include_settings: bool = False,
) -> dict[str, Any]:
    """Classify a class node against Pydantic BaseModel and/or BaseSettings."""
    qname = str(klass.get("qualified_name") or klass.get("name") or "")
    if qname == "Config" or qname.endswith(".Config") or qname == "Meta" or qname.endswith(".Meta"):
        return {"status": "out", "bases": set(), "all_natives": set()}
    targets: set[str] = set()
    if include_model:
        targets.update(NATIVE_PYDANTIC_MODEL_BASES)
    if include_settings:
        targets.update(NATIVE_PYDANTIC_SETTINGS_BASES)
    return classify_class_framework_bases(klass, frozenset(targets))


def response_model_references_in_file(file_item: dict[str, Any], side: str) -> set[str]:
    """Collect class identifiers referenced inside any ``response_model=...`` decorator kwarg in the file."""
    refs: set[str] = set()
    for mod in _nodes(file_item, side=side, kind="module"):
        details = mod.get("details")
        if not isinstance(details, dict):
            continue
        for dec in details.get("file_decorators") or []:
            if not isinstance(dec, dict):
                continue
            call = dec.get("call")
            if not isinstance(call, dict):
                continue
            keywords = call.get("keywords")
            if not isinstance(keywords, dict):
                continue
            rm_expr = keywords.get("response_model")
            if not isinstance(rm_expr, str) or not rm_expr.strip():
                continue
            tree = _parse_expr(rm_expr)
            if tree is None:
                continue
            for node in ast.walk(tree):
                if isinstance(node, ast.Name):
                    refs.add(node.id)
                elif isinstance(node, ast.Attribute):
                    refs.add(node.attr)
    return refs


def is_response_semantic_model(class_name: str, response_model_refs: set[str]) -> bool:
    simple = class_name.rsplit(".", 1)[-1]
    if simple in response_model_refs or class_name in response_model_refs:
        return True
    return any(simple.endswith(suffix) and len(simple) > len(suffix) for suffix in RESPONSE_MODEL_SUFFIXES)


def _is_classvar_annotation(node: ast.AST | None) -> bool:
    if isinstance(node, (ast.Name, ast.Attribute)):
        return _expr_last_segment(node) == "ClassVar"
    if isinstance(node, ast.Subscript):
        return _expr_last_segment(node.value) == "ClassVar"
    return False


def _extract_field_calls(annotation: ast.AST | None, value: ast.AST | None) -> list[ast.Call]:
    calls: list[ast.Call] = []
    if isinstance(value, ast.Call) and _expr_last_segment(value.func) == "Field":
        calls.append(value)
    if isinstance(annotation, ast.Subscript) and _expr_last_segment(annotation.value) == "Annotated":
        elts = list(annotation.slice.elts) if isinstance(annotation.slice, ast.Tuple) else [annotation.slice]
        for meta in elts[1:]:
            if isinstance(meta, ast.Call) and _expr_last_segment(meta.func) == "Field":
                calls.append(meta)
    return calls


def _field_is_required(value: ast.AST | None, field_calls: list[ast.Call]) -> bool:
    if value is None:
        # Check Annotated[T, Field(default=...)] metadata.
        for fc in field_calls:
            for kw in fc.keywords:
                if kw.arg == "default_factory":
                    return False
                if kw.arg == "default":
                    if isinstance(kw.value, ast.Constant) and kw.value.value is Ellipsis:
                        return True
                    return False
            if fc.args:
                first = fc.args[0]
                if isinstance(first, ast.Constant) and first.value is Ellipsis:
                    return True
                return False
        return True
    if isinstance(value, ast.Call) and _expr_last_segment(value.func) == "Field":
        for kw in value.keywords:
            if kw.arg == "default_factory":
                return False
            if kw.arg == "default":
                if isinstance(kw.value, ast.Constant) and kw.value.value is Ellipsis:
                    return True
                return False
        if value.args:
            first = value.args[0]
            if isinstance(first, ast.Constant) and first.value is Ellipsis:
                return True
            return False
        return True
    return False


def _field_is_excluded(field_calls: list[ast.Call]) -> bool:
    for fc in field_calls:
        for kw in fc.keywords:
            if kw.arg == "exclude" and isinstance(kw.value, ast.Constant) and kw.value.value is True:
                return True
    return False


def _unwrap_annotated_type(annotation: ast.AST | None) -> ast.AST | None:
    current = annotation
    while isinstance(current, ast.Subscript) and _expr_last_segment(current.value) in {"Annotated", "SerializeAsAny"}:
        elts = list(current.slice.elts) if isinstance(current.slice, ast.Tuple) else [current.slice]
        if not elts:
            break
        current = elts[0]
    return current


_TYPING_GENERIC_ALIASES: dict[str, str] = {
    "List": "list",
    "Dict": "dict",
    "Set": "set",
    "Tuple": "tuple",
    "FrozenSet": "frozenset",
}


def _canonicalize_type_ast(node: ast.AST) -> str:
    """Render PEP 585 / PEP 604 equivalent annotations identically (e.g. Optional[T] == T | None, List[T] == list[T])."""
    unwrapped = _unwrap_annotated_type(node)
    if unwrapped is None:
        return ""
    if isinstance(unwrapped, ast.Constant) and unwrapped.value is None:
        return "None"
    if isinstance(unwrapped, ast.Subscript):
        head = _expr_last_segment(unwrapped.value) or ""
        if head == "Optional":
            inner = _canonicalize_type_ast(unwrapped.slice)
            parts = sorted({p.strip() for p in inner.split(" | ") if p.strip()} | {"None"}, key=lambda s: (s == "None", s))
            return " | ".join(parts)
        if head == "Union":
            elts = list(unwrapped.slice.elts) if isinstance(unwrapped.slice, ast.Tuple) else [unwrapped.slice]
            flat: set[str] = set()
            for elt in elts:
                for p in _canonicalize_type_ast(elt).split(" | "):
                    if p.strip():
                        flat.add(p.strip())
            return " | ".join(sorted(flat, key=lambda s: (s == "None", s)))
        canon_head = _TYPING_GENERIC_ALIASES.get(head)
        if canon_head is None:
            canon_head = ast.unparse(unwrapped.value).strip()
        if isinstance(unwrapped.slice, ast.Tuple):
            args_str = ", ".join(_canonicalize_type_ast(e) for e in unwrapped.slice.elts)
        else:
            args_str = _canonicalize_type_ast(unwrapped.slice)
        return f"{canon_head}[{args_str}]"
    if isinstance(unwrapped, ast.BinOp) and isinstance(unwrapped.op, ast.BitOr):
        parts = _flatten_union(unwrapped)
        flat = set()
        for part in parts:
            for p in _canonicalize_type_ast(part).split(" | "):
                if p.strip():
                    flat.add(p.strip())
        return " | ".join(sorted(flat, key=lambda s: (s == "None", s)))
    if isinstance(unwrapped, (ast.Name, ast.Attribute)):
        seg = _expr_last_segment(unwrapped) or ""
        if seg in _TYPING_GENERIC_ALIASES:
            return _TYPING_GENERIC_ALIASES[seg]
    return ast.unparse(unwrapped).strip()


def normalize_type_expr(annotation: ast.AST | None) -> str | None:
    base = _unwrap_annotated_type(annotation)
    if base is None:
        return None
    try:
        return _canonicalize_type_ast(base)
    except Exception:
        return None


def is_widening_to_optional(base_ann: ast.AST | None, head_ann: ast.AST | None) -> bool:
    """True when ``head_ann`` is strictly ``Optional[base_ann]`` or ``base_ann | None``."""
    base_core = normalize_type_expr(base_ann)
    head_core = normalize_type_expr(head_ann)
    if not base_core or not head_core or base_core == head_core:
        return False
    base_parts = {p.strip() for p in base_core.split(" | ") if p.strip()}
    head_parts = {p.strip() for p in head_core.split(" | ") if p.strip()}
    return "None" not in base_parts and head_parts == (base_parts | {"None"})


def _flatten_union(node: ast.AST) -> list[ast.AST]:
    if isinstance(node, ast.BinOp) and isinstance(node.op, ast.BitOr):
        return [*_flatten_union(node.left), *_flatten_union(node.right)]
    return [node]


def _parse_field_stmt_into(stmt: ast.stmt, fields: dict[str, dict[str, Any]]) -> None:
    if isinstance(stmt, ast.AnnAssign) and isinstance(stmt.target, ast.Name):
        fname = stmt.target.id
        if fname.startswith("_") or fname == "model_config":
            return
        if _is_classvar_annotation(stmt.annotation):
            return
        fcalls = _extract_field_calls(stmt.annotation, stmt.value)
        fields[fname] = {
            "name": fname,
            "annotation_ast": stmt.annotation,
            "type_expr": normalize_type_expr(stmt.annotation),
            "value_ast": stmt.value,
            "field_calls": fcalls,
            "required": _field_is_required(stmt.value, fcalls),
            "excluded": _field_is_excluded(fcalls),
        }
    elif isinstance(stmt, ast.Assign):
        for target in stmt.targets:
            if not isinstance(target, ast.Name):
                continue
            fname = target.id
            if fname.startswith("_") or fname == "model_config":
                continue
            fcalls = _extract_field_calls(None, stmt.value)
            fields[fname] = {
                "name": fname,
                "annotation_ast": None,
                "type_expr": None,
                "value_ast": stmt.value,
                "field_calls": fcalls,
                "required": _field_is_required(stmt.value, fcalls),
                "excluded": _field_is_excluded(fcalls),
            }


def _parse_validator_decorator_ast(dec: ast.AST, method_name: str) -> dict[str, Any] | None:
    dec_name = _expr_last_segment(dec.func) if isinstance(dec, ast.Call) else _expr_last_segment(dec)
    if dec_name not in PYDANTIC_VALIDATOR_DECORATORS:
        return None
    targets: list[str] = []
    targets_status = "ok"
    if isinstance(dec, ast.Call) and dec_name in {"field_validator", "validator"}:
        if any(isinstance(arg, ast.Starred) for arg in dec.args):
            targets_status = "unsupported"
        else:
            for arg in dec.args:
                if isinstance(arg, ast.Constant) and isinstance(arg.value, str):
                    targets.append(arg.value)
                else:
                    targets_status = "unsupported"
                    break
    return {
        "method": method_name,
        "decorator": dec_name,
        "targets": targets,
        "targets_status": targets_status,
    }


def class_member_names(klass: dict[str, Any]) -> set[str]:
    details = klass.get("details") if isinstance(klass.get("details"), dict) else {}
    recorded_fields = details.get("member_names")
    recorded_methods = details.get("method_names")
    if isinstance(recorded_fields, list) or isinstance(recorded_methods, list):
        names: set[str] = set()
        if isinstance(recorded_fields, list):
            names.update(str(item) for item in recorded_fields if isinstance(item, str))
        if isinstance(recorded_methods, list):
            names.update(str(item) for item in recorded_methods if isinstance(item, str))
        return names
    if klass.get("source_segment_truncated"):
        return set()
    tree = _parse_module(klass.get("source_segment") if isinstance(klass.get("source_segment"), str) else None)
    if tree is None or not tree.body or not isinstance(tree.body[0], ast.ClassDef):
        return set()
    names: set[str] = set()
    for stmt in tree.body[0].body:
        if isinstance(stmt, ast.Assign):
            for target in stmt.targets:
                if isinstance(target, ast.Name):
                    names.add(target.id)
        elif isinstance(stmt, ast.AnnAssign) and isinstance(stmt.target, ast.Name):
            names.add(stmt.target.id)
        elif isinstance(stmt, (ast.FunctionDef, ast.AsyncFunctionDef)):
            names.add(stmt.name)
    return names


def extract_class_model_inventory(
    klass: dict[str, Any],
    file_item: dict[str, Any] | None = None,
    side: str | None = None,
) -> dict[str, Any]:
    """Parse data fields and validator decorators for a Pydantic class.

    Uses the full untruncated class AST when available; falls back to individual
    ``field`` and ``function`` AST nodes when the class body exceeds the 2000-char limit.
    """
    if not klass.get("source_segment_truncated"):
        segment = klass.get("source_segment")
        tree = _parse_module(segment if isinstance(segment, str) else None)
        if tree is None or not tree.body or not isinstance(tree.body[0], ast.ClassDef):
            return {"status": "unsupported", "complete": False, "fields": {}, "validators": {}}

        cls_node = tree.body[0]
        fields: dict[str, dict[str, Any]] = {}
        validators: dict[str, dict[str, Any]] = {}

        for stmt in cls_node.body:
            if isinstance(stmt, (ast.AnnAssign, ast.Assign)):
                _parse_field_stmt_into(stmt, fields)
            elif isinstance(stmt, (ast.FunctionDef, ast.AsyncFunctionDef)):
                for dec in stmt.decorator_list:
                    parsed = _parse_validator_decorator_ast(dec, stmt.name)
                    if parsed is not None:
                        validators[stmt.name] = parsed

        return {"status": "ok", "complete": True, "fields": fields, "validators": validators}

    if file_item is None or side is None:
        return {"status": "unsupported", "complete": False, "fields": {}, "validators": {}}

    qname = str(klass.get("qualified_name") or klass.get("name") or "")
    fields = {}
    validators = {}
    field_truncated = False

    for node in _nodes(file_item, side=side, kind="field"):
        details = node.get("details") if isinstance(node.get("details"), dict) else {}
        if str(details.get("scope") or "") != qname:
            continue
        if node.get("source_segment_truncated"):
            field_truncated = True
            continue
        stmt = _parse_statement(node.get("source_segment") if isinstance(node.get("source_segment"), str) else None)
        if stmt is None:
            field_truncated = True
            continue
        _parse_field_stmt_into(stmt, fields)

    for fn in _nodes(file_item, side=side, kinds={"function", "async_function"}):
        fn_qname = str(fn.get("qualified_name") or "")
        if not fn_qname.startswith(f"{qname}."):
            continue
        mname = fn_qname[len(qname) + 1:]
        if "." in mname:
            continue
        fn_details = fn.get("details") if isinstance(fn.get("details"), dict) else {}
        for dec_item in fn_details.get("decorators") or []:
            dec_expr_str = dec_item.get("raw") if isinstance(dec_item, dict) else (dec_item if isinstance(dec_item, str) else None)
            if not isinstance(dec_expr_str, str) or not dec_expr_str.strip():
                continue
            dec_ast = _parse_expr(dec_expr_str)
            if dec_ast is None:
                continue
            parsed = _parse_validator_decorator_ast(dec_ast, mname)
            if parsed is not None:
                validators[mname] = parsed

    return {
        "status": "unsupported" if field_truncated else "ok",
        "complete": False,
        "fields": fields,
        "validators": validators,
    }


def collect_side_classes(file_item: dict[str, Any], side: str) -> dict[str, dict[str, Any]]:
    out: dict[str, dict[str, Any]] = {}
    for node in _nodes(file_item, side=side, kind="class"):
        qname = str(node.get("qualified_name") or node.get("name") or "")
        if qname:
            out[qname] = node
    return out


def class_header_untouched(klass: dict[str, Any]) -> bool:
    """True when the class statement line itself is outside changed_lines (existing class edited by pure additions)."""
    start = klass.get("start_line")
    if not isinstance(start, int):
        return False
    return start not in set(klass.get("changed_lines") or [])


def changed_side_field_names(file_item: dict[str, Any], side: str, class_qname: str) -> set[str]:
    """Return names of ``side`` field nodes inside ``class_qname`` whose lines overlap diff lines."""
    names: set[str] = set()
    for node in _nodes(file_item, side=side, kind="field"):
        if not node.get("changed_lines"):
            continue
        details = node.get("details") if isinstance(node.get("details"), dict) else {}
        if str(details.get("scope") or "") != class_qname:
            continue
        fname = str(node.get("name") or "")
        if fname:
            names.add(fname)
    return names


def changed_head_field_names(file_item: dict[str, Any], class_qname: str) -> set[str]:
    """Return names of ``head`` field nodes inside ``class_qname`` whose lines overlap added diff lines."""
    return changed_side_field_names(file_item, "head", class_qname)
