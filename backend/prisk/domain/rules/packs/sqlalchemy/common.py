"""Shared SQLAlchemy 1.4/2.0 ORM model and column AST helpers (independent of other packs)."""

from __future__ import annotations

import ast
import re
from typing import Any

from ....ast.framework_bases import (
    NATIVE_SQLALCHEMY_MODEL_BASES,
    classify_class_framework_bases,
)
from ...core.base import (
    expr_last_segment as _expr_last_segment,
    has_changed_lines as _changed,
    nodes_by_side as _nodes,
    parse_module as _parse_module,
    parse_statement as _parse_statement,
)


_ALEMBIC_VERSION_PATH_RE = re.compile(
    r"(?:^|/)(?:[a-z0-9_]+_)?(?:alembic|migrations|revisions)(?:/[^/]+)?/versions/[^/]+\.py$",
    re.I,
)

_NON_COLUMN_CALLS: frozenset[str] = frozenset({
    "relationship",
    "backref",
    "association_proxy",
    "hybrid_property",
    "hybrid_method",
    "column_property",
    "query_expression",
    "synonym",
    "composite",
    "declared_attr",
})

_COLUMN_CTORS: frozenset[str] = frozenset({
    "Column",
    "mapped_column",
})

_PROTECTED_ONDELETE: frozenset[str] = frozenset({
    "RESTRICT",
    "NO ACTION",
    "SET NULL",
    "SET DEFAULT",
})


def is_alembic_version_path(path: str) -> bool:
    """Return True when ``path`` is an Alembic migration script (handled by alembic pack)."""
    norm = path.replace("\\", "/")
    if norm.rsplit("/", 1)[-1].lower() == "__init__.py":
        return False
    return bool(_ALEMBIC_VERSION_PATH_RE.search(norm))


def file_imports_sqlalchemy(file_item: dict[str, Any], side: str | None = None) -> bool:
    sides = (side,) if side is not None else ("head", "base")
    for s in sides:
        for mod in _nodes(file_item, side=s, kind="module"):
            details = mod.get("details")
            if not isinstance(details, dict):
                continue
            for imp in details.get("imports") or []:
                text = str(imp).strip()
                if text == "sqlalchemy" or text.startswith("sqlalchemy."):
                    return True
    return False


def collect_side_classes(file_item: dict[str, Any], side: str) -> dict[str, dict[str, Any]]:
    out: dict[str, dict[str, Any]] = {}
    for node in _nodes(file_item, side=side, kind="class"):
        qname = str(node.get("qualified_name") or node.get("name") or "")
        if qname:
            out[qname] = node
    return out


def class_header_untouched(klass: dict[str, Any]) -> bool:
    """True when the class header line itself is outside changed_lines (existing class edited in place)."""
    start = klass.get("start_line")
    if not isinstance(start, int):
        return False
    return start not in set(klass.get("changed_lines") or [])


def class_member_names(klass: dict[str, Any]) -> set[str]:
    details = klass.get("details") if isinstance(klass.get("details"), dict) else {}
    recorded = details.get("member_names")
    if isinstance(recorded, list):
        return {str(item) for item in recorded if isinstance(item, str)}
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
    return names


_class_member_names = class_member_names


def _class_has_column_signals(klass: dict[str, Any], file_item: dict[str, Any], side: str) -> bool:
    qname = str(klass.get("qualified_name") or klass.get("name") or "")
    members = _class_member_names(klass)
    if "__tablename__" in members or "__table_args__" in members:
        return True
    for node in _nodes(file_item, side=side, kind="field"):
        details = node.get("details") if isinstance(node.get("details"), dict) else {}
        if str(details.get("scope") or "") != qname:
            continue
        vcall = details.get("value_call")
        if isinstance(vcall, dict) and vcall.get("callee_last") in _COLUMN_CTORS:
            return True
        ann = str(details.get("annotation") or "")
        if "Mapped[" in ann or ann.endswith(".Mapped"):
            return True
        seg = str(node.get("source_segment") or "")
        if "mapped_column(" in seg or "Column(" in seg or "ForeignKey(" in seg:
            return True
    seg = str(klass.get("source_segment") or "")
    if any(token in seg for token in ("mapped_column(", "Column(", "Mapped[", "ForeignKey(")):
        return True
    return False


def classify_sqlalchemy_model(
    klass: dict[str, Any],
    file_item: dict[str, Any],
    side: str,
) -> dict[str, Any]:
    """Classify a class node as a SQLAlchemy ORM model (applicable / framework / out)."""
    qname = str(klass.get("qualified_name") or klass.get("name") or "")
    if qname in {"Meta", "Config"} or qname.endswith(".Meta") or qname.endswith(".Config"):
        return {"status": "out"}

    base_res = classify_class_framework_bases(klass, NATIVE_SQLALCHEMY_MODEL_BASES)
    if base_res["status"] == "applicable":
        return {"status": "applicable"}

    if "__tablename__" in _class_member_names(klass):
        return {"status": "applicable"}

    if base_res["status"] == "framework" and _class_has_column_signals(klass, file_item, side):
        return {"status": "framework"}

    return {"status": "out"}


def _is_classvar_annotation(node: ast.AST | None) -> bool:
    if isinstance(node, (ast.Name, ast.Attribute)):
        return _expr_last_segment(node) == "ClassVar"
    if isinstance(node, ast.Subscript):
        return _expr_last_segment(node.value) == "ClassVar"
    return False


def _unwrap_annotated(node: ast.AST | None) -> ast.AST | None:
    if isinstance(node, ast.Subscript) and _expr_last_segment(node.value) == "Annotated":
        elts = list(node.slice.elts) if isinstance(node.slice, ast.Tuple) else [node.slice]
        return elts[0] if elts else None
    return node


def _flatten_union(node: ast.AST) -> list[ast.AST]:
    if isinstance(node, ast.BinOp) and isinstance(node.op, ast.BitOr):
        return [*_flatten_union(node.left), *_flatten_union(node.right)]
    return [node]


def _type_is_optional(node: ast.AST | None) -> bool:
    core = _unwrap_annotated(node)
    if core is None:
        return False
    if isinstance(core, ast.Subscript):
        head = _expr_last_segment(core.value)
        if head == "Optional":
            return True
        if head == "Union":
            elts = list(core.slice.elts) if isinstance(core.slice, ast.Tuple) else [core.slice]
            return any(isinstance(elt, ast.Constant) and elt.value is None for elt in elts)
    if isinstance(core, ast.BinOp) and isinstance(core.op, ast.BitOr):
        return any(isinstance(part, ast.Constant) and part.value is None for part in _flatten_union(core))
    return False


def _extract_mapped_annotation(annotation: ast.AST | None) -> tuple[bool, bool]:
    """Return ``(is_mapped, inner_is_optional)`` for SQLAlchemy 2.0 ``Mapped[T]`` annotations."""
    core = _unwrap_annotated(annotation)
    if isinstance(core, ast.Subscript) and _expr_last_segment(core.value) == "Mapped":
        return True, _type_is_optional(core.slice)
    return False, False


def _call_has_unpacking(call: ast.Call) -> bool:
    return any(isinstance(arg, ast.Starred) for arg in call.args) or any(kw.arg is None for kw in call.keywords)


def _kw_value(call: ast.Call, name: str) -> tuple[bool, ast.AST | None]:
    for kw in call.keywords:
        if kw.arg == name:
            return True, kw.value
    return False, None


def _parse_bool_kw(call: ast.Call, name: str, *, default: bool | None) -> str:
    """Return 'true' | 'false' | 'absent' | 'unsupported'."""
    present, val = _kw_value(call, name)
    if not present:
        if default is None:
            return "absent"
        return "true" if default else "false"
    if isinstance(val, ast.Constant) and isinstance(val.value, bool):
        return "true" if val.value else "false"
    return "unsupported"


def _extract_foreign_keys(call: ast.Call) -> list[dict[str, Any]]:
    fks: list[dict[str, Any]] = []
    for arg in call.args:
        if not isinstance(arg, ast.Call):
            continue
        if _expr_last_segment(arg.func) != "ForeignKey":
            continue
        if _call_has_unpacking(arg):
            fks.append({"status": "unsupported", "ondelete": None})
            continue
        present, od_val = _kw_value(arg, "ondelete")
        if not present:
            fks.append({"status": "ok", "ondelete": None})
            continue
        if isinstance(od_val, ast.Constant) and od_val.value is None:
            fks.append({"status": "ok", "ondelete": None})
        elif isinstance(od_val, ast.Constant) and isinstance(od_val.value, str):
            fks.append({"status": "ok", "ondelete": od_val.value.strip().upper()})
        else:
            fks.append({"status": "unsupported", "ondelete": None})
    return fks


def parse_column_stmt(stmt: ast.stmt) -> list[dict[str, Any]]:
    """Parse one class-body Assign/AnnAssign statement into zero or more SQLAlchemy column specs."""
    if isinstance(stmt, ast.AnnAssign):
        if not isinstance(stmt.target, ast.Name):
            return []
        targets = [stmt.target.id]
        annotation: ast.AST | None = stmt.annotation
        value: ast.AST | None = stmt.value
    elif isinstance(stmt, ast.Assign):
        targets = [t.id for t in stmt.targets if isinstance(t, ast.Name)]
        annotation = None
        value = stmt.value
    else:
        return []

    if not targets:
        return []
    if _is_classvar_annotation(annotation):
        return []

    call: ast.Call | None = value if isinstance(value, ast.Call) else None
    call_name = _expr_last_segment(call.func) if call is not None else None
    if call_name in _NON_COLUMN_CALLS:
        return []

    is_mapped, mapped_optional = _extract_mapped_annotation(annotation)
    is_column_call = call_name in _COLUMN_CTORS
    if not is_column_call and not is_mapped:
        return []

    ctor = call_name if is_column_call else "Mapped"
    has_unpacking = _call_has_unpacking(call) if call is not None else False

    explicit_db_name: str | None = None
    db_name_status = "ok"
    primary_key = "false"
    nullable = "true"
    has_server_default: Any = False
    unique = "false"
    foreign_keys: list[dict[str, Any]] = []

    if call is not None:
        if has_unpacking:
            db_name_status = "unsupported"
            primary_key = "unsupported"
            nullable = "unsupported"
            has_server_default = "unsupported"
            unique = "unsupported"
        else:
            name_present, name_val = _kw_value(call, "name")
            if name_present:
                if isinstance(name_val, ast.Constant) and isinstance(name_val.value, str):
                    explicit_db_name = name_val.value
                elif isinstance(name_val, ast.Constant) and name_val.value is None:
                    explicit_db_name = None
                else:
                    db_name_status = "unsupported"
            elif call.args and isinstance(call.args[0], ast.Constant) and isinstance(call.args[0].value, str):
                explicit_db_name = call.args[0].value

            primary_key = _parse_bool_kw(call, "primary_key", default=False)
            raw_nullable = _parse_bool_kw(call, "nullable", default=None)
            if raw_nullable == "unsupported":
                nullable = "unsupported"
            elif raw_nullable in {"true", "false"}:
                nullable = raw_nullable
            elif primary_key == "true":
                nullable = "false"
            elif primary_key == "unsupported":
                nullable = "unsupported"
            elif is_mapped:
                nullable = "true" if mapped_optional else "false"
            else:
                nullable = "true"

            sd_present, sd_val = _kw_value(call, "server_default")
            if sd_present:
                has_server_default = not (isinstance(sd_val, ast.Constant) and sd_val.value is None)
            else:
                has_server_default = False

            unique = _parse_bool_kw(call, "unique", default=False)
        foreign_keys = _extract_foreign_keys(call)
    else:
        # Bare `col: Mapped[T]` without `= mapped_column(...)`
        nullable = "true" if mapped_optional else "false"

    out: list[dict[str, Any]] = []
    for name in targets:
        if name.startswith("_"):
            continue
        out.append({
            "attr_name": name,
            "ctor": ctor,
            "explicit_db_name": explicit_db_name,
            "db_name_status": db_name_status,
            "effective_db_name": explicit_db_name if explicit_db_name is not None else name,
            "primary_key": primary_key,
            "nullable": nullable,
            "has_server_default": has_server_default,
            "unique": unique,
            "foreign_keys": foreign_keys,
            "has_unpacking": has_unpacking,
            "is_mapped": is_mapped,
        })
    return out


def _normalize_unique_call_sig(call: ast.Call) -> str:
    try:
        return ast.unparse(call).strip()
    except Exception:
        return str(_expr_last_segment(call.func) or "constraint")


def parse_table_args_uniques(value: ast.AST | None) -> dict[str, Any]:
    """Extract table-level ``UniqueConstraint`` and ``Index(..., unique=True)`` from ``__table_args__``."""
    if value is None:
        return {"status": "ok", "constraints": []}
    if isinstance(value, ast.Dict):
        return {"status": "ok", "constraints": []}
    if not isinstance(value, (ast.Tuple, ast.List)):
        return {"status": "unsupported", "constraints": []}

    constraints: list[str] = []
    for elt in value.elts:
        if isinstance(elt, ast.Starred):
            return {"status": "unsupported", "constraints": []}
        if isinstance(elt, ast.Dict):
            continue
        if not isinstance(elt, ast.Call):
            return {"status": "unsupported", "constraints": []}
        cname = _expr_last_segment(elt.func)
        if cname == "UniqueConstraint":
            constraints.append(_normalize_unique_call_sig(elt))
        elif cname == "Index":
            if _call_has_unpacking(elt):
                return {"status": "unsupported", "constraints": []}
            uq = _parse_bool_kw(elt, "unique", default=False)
            if uq == "unsupported":
                return {"status": "unsupported", "constraints": []}
            if uq == "true":
                constraints.append(_normalize_unique_call_sig(elt))
    return {"status": "ok", "constraints": constraints}


def extract_model_inventory(
    klass: dict[str, Any],
    file_item: dict[str, Any],
    side: str,
) -> dict[str, Any]:
    """Build column & ``__table_args__`` inventory for a SQLAlchemy model class.

    Uses the full untruncated class AST when available; falls back to individual
    ``field`` AST nodes when the class body exceeds the 2000-char segment limit.
    """
    qname = str(klass.get("qualified_name") or klass.get("name") or "")
    if not klass.get("source_segment_truncated"):
        tree = _parse_module(klass.get("source_segment") if isinstance(klass.get("source_segment"), str) else None)
        if tree is not None and tree.body and isinstance(tree.body[0], ast.ClassDef):
            cls_node = tree.body[0]
            columns: dict[str, dict[str, Any]] = {}
            table_args: dict[str, Any] = {"status": "ok", "constraints": []}
            for stmt in cls_node.body:
                if isinstance(stmt, (ast.Assign, ast.AnnAssign)):
                    targets = (
                        [t.id for t in stmt.targets if isinstance(t, ast.Name)]
                        if isinstance(stmt, ast.Assign)
                        else ([stmt.target.id] if isinstance(stmt.target, ast.Name) else [])
                    )
                    if "__table_args__" in targets:
                        table_args = parse_table_args_uniques(stmt.value)
                        continue
                    for col in parse_column_stmt(stmt):
                        columns[col["attr_name"]] = col
            return {
                "status": "ok",
                "complete": True,
                "columns": columns,
                "table_args": table_args,
            }

    # Truncated large class fallback: parse individual field nodes belonging to this class.
    columns = {}
    table_args = {"status": "ok", "constraints": []}
    field_truncated = False
    for node in _nodes(file_item, side=side, kind="field"):
        details = node.get("details") if isinstance(node.get("details"), dict) else {}
        if str(details.get("scope") or "") != qname:
            continue
        fname = str(node.get("name") or "")
        if node.get("source_segment_truncated"):
            field_truncated = True
            continue
        stmt = _parse_statement(node.get("source_segment") if isinstance(node.get("source_segment"), str) else None)
        if stmt is None:
            field_truncated = True
            continue
        if fname == "__table_args__" and isinstance(stmt, (ast.Assign, ast.AnnAssign)):
            table_args = parse_table_args_uniques(stmt.value)
            continue
        for col in parse_column_stmt(stmt):
            col["node"] = node
            columns[col["attr_name"]] = col

    return {
        "status": "unsupported" if field_truncated else "ok",
        "complete": False,
        "columns": columns,
        "table_args": table_args,
    }


def changed_field_nodes_for_class(
    file_item: dict[str, Any],
    side: str,
    class_qname: str,
) -> dict[str, dict[str, Any]]:
    """Return mapping ``field_name -> field_node`` for changed field nodes inside ``class_qname``."""
    out: dict[str, dict[str, Any]] = {}
    for node in _nodes(file_item, side=side, kind="field"):
        if not _changed(node):
            continue
        details = node.get("details") if isinstance(node.get("details"), dict) else {}
        if str(details.get("scope") or "") != class_qname:
            continue
        fname = str(node.get("name") or "")
        if fname:
            out[fname] = node
    return out


def is_protected_ondelete(policy: str | None) -> bool:
    """True when a ForeignKey ondelete policy is NOT CASCADE (including omitted default)."""
    if policy is None:
        return True
    return policy.strip().upper() in _PROTECTED_ONDELETE
