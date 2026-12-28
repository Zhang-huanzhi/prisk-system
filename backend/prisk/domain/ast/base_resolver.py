"""Zero-config static inheritance chain resolver for Django / DRF base classes.

Strictly follows Prisk's three-state honesty principle:
- Resolves native DRF/Django bases (including import aliases), same-file base
  hierarchies, and bounded in-repository cross-file inheritance chains (including
  ``__init__.py`` re-exports and automatic source-root inference).
- Supports optional explicit project configuration mappings (``FrameworkConfig``)
  for third-party package bases or dynamic hierarchies.
- Never guesses framework identity from naming suffixes (e.g. ``*ViewSet``);
  untraceable bases stay ``unlisted`` so rules emit ``Unanalyzed``.
"""

from __future__ import annotations

import ast
import hashlib
import json
from dataclasses import dataclass, field
from pathlib import PurePosixPath
from typing import Any

from ..ports import SourceAccessError, SourceLoader
from .framework_bases import (
    NATIVE_FRAMEWORK_BASES,
    NON_FRAMEWORK_BUILTIN_BASES,
    NON_TARGET_STANDARD_BASES,
    SQLALCHEMY_DECLARATIVE_FACTORIES,
    UNAMBIGUOUS_NON_TARGET_BARE_BASES,
    aggregate_resolved_bases,
    dotted_parts,
    is_native_framework_module,
    is_non_target_standard_module,
    last_segment,
    lookup_custom_base,
    strip_generic_args,
)


DEFAULT_MAX_RESOLUTION_DEPTH = 6
MIN_RESOLUTION_DEPTH = 1
MAX_RESOLUTION_DEPTH = 15
DEFAULT_MAX_FILES_PER_SIDE = 64
_COMMON_SOURCE_ROOTS: tuple[str, ...] = ("src", "backend", "app")


@dataclass(frozen=True)
class FrameworkConfig:
    """Immutable framework base resolution configuration (defaults to zero-config)."""

    base_mappings: dict[str, str] = field(default_factory=dict)
    source_roots: tuple[str, ...] = ()
    max_depth: int = DEFAULT_MAX_RESOLUTION_DEPTH
    max_files_per_side: int = DEFAULT_MAX_FILES_PER_SIDE
    config_source: str = "none"

    def fingerprint(self) -> str:
        """Return a deterministic digest used to isolate AST snapshots in cache."""
        if (
            self.config_source == "none"
            and not self.base_mappings
            and not self.source_roots
            and self.max_depth == DEFAULT_MAX_RESOLUTION_DEPTH
            and self.max_files_per_side == DEFAULT_MAX_FILES_PER_SIDE
        ):
            return "default"
        payload = {
            "config_source": self.config_source,
            "base_mappings": sorted(self.base_mappings.items()),
            "source_roots": list(self.source_roots),
            "max_depth": self.max_depth,
            "max_files_per_side": self.max_files_per_side,
        }
        raw = json.dumps(payload, sort_keys=True, separators=(",", ":")).encode("utf-8")
        return hashlib.sha256(raw).hexdigest()[:12]


DEFAULT_FRAMEWORK_CONFIG = FrameworkConfig()


@dataclass(frozen=True)
class _ImportBinding:
    kind: str  # "from" | "module"
    module: str
    imported_name: str | None
    level: int


@dataclass
class _ModuleSummary:
    path: str
    imports: dict[str, _ImportBinding]
    wildcard_modules: tuple[tuple[int, str], ...]
    classes: dict[str, list[str | None]]
    aliases: dict[str, str]
    factory_natives: dict[str, str] = field(default_factory=dict)


def _expr_to_str(node: ast.expr) -> str | None:
    try:
        return ast.unparse(node)
    except Exception:
        return None


def _call_last_segment(node: ast.AST | None) -> str | None:
    if isinstance(node, ast.Call):
        func = node.func
        if isinstance(func, ast.Name):
            return func.id
        if isinstance(func, ast.Attribute):
            return func.attr
    elif isinstance(node, ast.Name):
        return node.id
    elif isinstance(node, ast.Attribute):
        return node.attr
    return None


def _summarize_module(tree: ast.Module, path: str) -> _ModuleSummary:
    imports: dict[str, _ImportBinding] = {}
    wildcards: list[tuple[int, str]] = []
    classes: dict[str, list[str | None]] = {}
    aliases: dict[str, str] = {}
    factory_natives: dict[str, str] = {}

    def _visit_class(cls_node: ast.ClassDef, prefix: tuple[str, ...]) -> None:
        qname = ".".join((*prefix, cls_node.name))
        base_exprs = [_expr_to_str(base) for base in cls_node.bases]
        if any(_call_last_segment(dec) == "as_declarative" for dec in cls_node.decorator_list):
            if "DeclarativeBase" not in base_exprs:
                base_exprs.append("DeclarativeBase")
        classes[qname] = base_exprs
        if not prefix:
            classes[cls_node.name] = base_exprs
        for stmt in cls_node.body:
            if isinstance(stmt, ast.ClassDef):
                _visit_class(stmt, (*prefix, cls_node.name))

    def _record_imports(stmts: list[ast.stmt]) -> None:
        for stmt in stmts:
            if isinstance(stmt, ast.Import):
                for alias in stmt.names:
                    local_name = alias.asname or alias.name.split(".", 1)[0]
                    bound_module = alias.name if alias.asname else alias.name.split(".", 1)[0]
                    imports[local_name] = _ImportBinding(
                        kind="module",
                        module=bound_module,
                        imported_name=None,
                        level=0,
                    )
            elif isinstance(stmt, ast.ImportFrom):
                mod = stmt.module or ""
                level = int(stmt.level or 0)
                for alias in stmt.names:
                    if alias.name == "*":
                        wildcards.append((level, mod))
                        continue
                    local_name = alias.asname or alias.name
                    imports[local_name] = _ImportBinding(
                        kind="from",
                        module=mod,
                        imported_name=alias.name,
                        level=level,
                    )
            elif isinstance(stmt, ast.ClassDef):
                _visit_class(stmt, ())
            elif isinstance(stmt, ast.Assign):
                if isinstance(stmt.value, (ast.Name, ast.Attribute, ast.Subscript)):
                    rhs = _expr_to_str(stmt.value)
                    if rhs:
                        for target in stmt.targets:
                            if isinstance(target, ast.Name):
                                aliases[target.id] = rhs
                elif isinstance(stmt.value, ast.Call) and _call_last_segment(stmt.value) in SQLALCHEMY_DECLARATIVE_FACTORIES:
                    for target in stmt.targets:
                        if isinstance(target, ast.Name):
                            factory_natives[target.id] = "DeclarativeBase"
            elif isinstance(stmt, ast.AnnAssign):
                if isinstance(stmt.target, ast.Name):
                    if isinstance(stmt.value, (ast.Name, ast.Attribute, ast.Subscript)):
                        rhs = _expr_to_str(stmt.value)
                        if rhs:
                            aliases[stmt.target.id] = rhs
                    elif isinstance(stmt.value, ast.Call) and _call_last_segment(stmt.value) in SQLALCHEMY_DECLARATIVE_FACTORIES:
                        factory_natives[stmt.target.id] = "DeclarativeBase"
            elif isinstance(stmt, ast.If):
                # Support common TYPE_CHECKING or version-guarded imports / base definitions.
                _record_imports(stmt.body)
                _record_imports(stmt.orelse)
            elif isinstance(stmt, ast.Try):
                _record_imports(stmt.body)
                for handler in stmt.handlers:
                    _record_imports(handler.body)
                _record_imports(stmt.orelse)

    _record_imports(tree.body)
    return _ModuleSummary(
        path=path,
        imports=imports,
        wildcard_modules=tuple(wildcards),
        classes=classes,
        aliases=aliases,
        factory_natives=factory_natives,
    )


def _normalize_posix(path: str) -> str:
    return path.replace("\\", "/").strip("/")


def _candidate_module_paths(
    current_path: str,
    level: int,
    module_name: str,
    source_roots: tuple[str, ...],
) -> list[str]:
    """Generate ordered candidate repository-relative Python paths for an import."""
    norm_current = _normalize_posix(current_path)
    current_parts = list(PurePosixPath(norm_current).parent.parts)
    if current_parts == ["."]:
        current_parts = []
    mod_parts = [part for part in module_name.split(".") if part]

    candidates: list[str] = []
    seen: set[str] = set()

    def _add_pair(parts: list[str]) -> None:
        if not parts:
            return
        joined = "/".join(parts)
        for cand in (f"{joined}.py", f"{joined}/__init__.py"):
            if cand not in seen:
                seen.add(cand)
                candidates.append(cand)

    if level > 0:
        up = level - 1
        if up > len(current_parts):
            return []
        base_parts = current_parts[: len(current_parts) - up]
        target = [*base_parts, *mod_parts]
        if target:
            _add_pair(target)
        else:
            if "__init__.py" not in seen:
                seen.add("__init__.py")
                candidates.append("__init__.py")
        return candidates

    if not mod_parts:
        return []

    roots: list[list[str]] = []
    seen_roots: set[tuple[str, ...]] = set()

    def _add_root(parts: list[str]) -> None:
        key = tuple(parts)
        if key not in seen_roots:
            seen_roots.add(key)
            roots.append(parts)

    for root in source_roots:
        cleaned = _normalize_posix(root)
        _add_root([p for p in cleaned.split("/") if p] if cleaned else [])

    _add_root([])

    # Zero-config source-root inference from current file ancestry (e.g. netbox/, backend/apps/)
    for depth in (1, 2):
        if len(current_parts) >= depth:
            _add_root(current_parts[:depth])

    for common in _COMMON_SOURCE_ROOTS:
        _add_root([common])

    for root_parts in roots:
        _add_pair([*root_parts, *mod_parts])

    return candidates


class BaseResolutionEngine:
    """Bounded static base-class inheritance resolver for one commit snapshot."""

    def __init__(
        self,
        *,
        source_loader: SourceLoader | None = None,
        sha: str | None = None,
        framework_config: FrameworkConfig | None = None,
    ) -> None:
        self._source_loader = source_loader
        self._sha = sha
        self.config = framework_config or DEFAULT_FRAMEWORK_CONFIG
        self._modules: dict[str, _ModuleSummary | None] = {}
        self._missing_paths: set[str] = set()
        self._loaded_external_files: int = 0
        self._probe_calls: int = 0
        self._max_probe_calls: int = max(32, self.config.max_files_per_side * 10)

    def register_parsed_module(self, path: str, tree: ast.Module) -> _ModuleSummary:
        norm = _normalize_posix(path)
        summary = _summarize_module(tree, norm)
        self._modules[norm] = summary
        return summary

    def _load_module(self, rel_path: str) -> tuple[_ModuleSummary | None, str | None]:
        """Load and cache a repository Python module via ``SourceLoader``."""
        norm = _normalize_posix(rel_path)
        if norm in self._modules:
            return self._modules[norm], None
        if norm in self._missing_paths:
            return None, "missing"
        if self._source_loader is None or not self._sha:
            return None, "no_loader"
        if self._loaded_external_files >= self.config.max_files_per_side:
            return None, "file_budget_exceeded"
        if self._probe_calls >= self._max_probe_calls:
            return None, "file_budget_exceeded"

        self._probe_calls += 1
        try:
            source = self._source_loader(self._sha, norm)
        except SourceAccessError:
            self._missing_paths.add(norm)
            return None, "missing"

        self._loaded_external_files += 1
        try:
            tree = ast.parse(source, filename=norm)
        except SyntaxError:
            self._modules[norm] = None
            return None, "syntax_error"

        summary = _summarize_module(tree, norm)
        self._modules[norm] = summary
        return summary, None

    def _find_module(
        self,
        current_path: str,
        level: int,
        module_name: str,
    ) -> tuple[_ModuleSummary | None, str | None]:
        candidates = _candidate_module_paths(
            current_path,
            level,
            module_name,
            self.config.source_roots,
        )
        budget_hit = False
        for cand in candidates:
            summary, err = self._load_module(cand)
            if summary is not None:
                return summary, None
            if err == "file_budget_exceeded":
                budget_hit = True
                break
        if budget_hit:
            return None, "file_budget_exceeded"
        return None, "external_module"

    def _resolve_expression(
        self,
        expression: str | None,
        summary: _ModuleSummary,
        *,
        depth: int,
        visited: frozenset[tuple[str, str]],
        chain: tuple[str, ...],
    ) -> dict[str, Any]:
        clean = strip_generic_args(expression)
        parts = dotted_parts(expression)
        segment = last_segment(expression)
        if parts is None or segment is None or clean is None:
            return {
                "status": "unreadable",
                "last_segment": None,
                "native_base": None,
                "native_bases": [],
                "source": "unreadable",
                "chain": list(chain),
            }

        # 1. Explicit optional project configuration takes highest deterministic precedence.
        mapped = lookup_custom_base(clean, self.config.base_mappings)
        if mapped is not None:
            return {
                "status": "project_configured",
                "last_segment": segment,
                "native_base": mapped,
                "native_bases": [mapped],
                "source": "project_configured",
                "chain": [*chain, clean, mapped] if not chain or chain[-1] != clean else [*chain, mapped],
            }

        if depth > self.config.max_depth:
            return {
                "status": "unlisted",
                "last_segment": segment,
                "native_base": None,
                "native_bases": [],
                "source": "unlisted",
                "detail": "max_depth_exceeded",
                "chain": [*chain, clean],
            }

        next_chain = (*chain, clean) if not chain or chain[-1] != clean else chain

        # 2. Single identifier (e.g. ModelViewSet, CustomBase, BaseVS)
        if len(parts) == 1:
            name = parts[0]
            return self._resolve_single_name(
                name,
                summary,
                depth=depth,
                visited=visited,
                chain=next_chain,
            )

        # 3. Dotted attribute expression (e.g. viewsets.ModelViewSet, api.base.CustomViewSet)
        return self._resolve_dotted_name(
            parts,
            summary,
            depth=depth,
            visited=visited,
            chain=next_chain,
        )

    def _resolve_local_class(
        self,
        class_key: str,
        summary: _ModuleSummary,
        *,
        depth: int,
        visited: frozenset[tuple[str, str]],
        chain: tuple[str, ...],
    ) -> dict[str, Any]:
        visit_key = (summary.path, f"class:{class_key}")
        segment = class_key.rsplit(".", 1)[-1]
        if visit_key in visited:
            return {
                "status": "unlisted",
                "last_segment": segment,
                "native_base": None,
                "native_bases": [],
                "source": "unlisted",
                "detail": "cycle_detected",
                "chain": list(chain),
            }
        next_visited = visited | {visit_key}
        base_exprs = summary.classes.get(class_key, [])
        if not base_exprs:
            return {
                "status": "non_framework",
                "last_segment": segment,
                "native_base": None,
                "native_bases": [],
                "source": "auto_resolved_non_framework",
                "chain": list(chain),
            }

        collected_natives: list[str] = []
        seen_natives: set[str] = set()
        winning_chain: list[str] = list(chain)
        winning_source = "auto_resolved"
        had_unlisted = False
        had_unreadable = False
        first_detail: str | None = None

        for base_expr in base_exprs:
            sub = self._resolve_expression(
                base_expr,
                summary,
                depth=depth + 1,
                visited=next_visited,
                chain=chain,
            )
            sub_natives = sub.get("native_bases") or (
                [sub["native_base"]] if sub.get("native_base") else []
            )
            if sub_natives:
                if not collected_natives:
                    winning_chain = list(sub.get("chain") or chain)
                    winning_source = (
                        "project_configured"
                        if sub.get("status") == "project_configured"
                        else "auto_resolved"
                    )
                for nb in sub_natives:
                    if nb not in seen_natives:
                        seen_natives.add(nb)
                        collected_natives.append(nb)
            elif sub.get("status") == "unreadable":
                had_unreadable = True
            elif sub.get("status") == "unlisted":
                had_unlisted = True
                if first_detail is None and sub.get("detail"):
                    first_detail = str(sub["detail"])

        if collected_natives:
            return {
                "status": winning_source,
                "last_segment": segment,
                "native_base": collected_natives[0],
                "native_bases": collected_natives,
                "source": winning_source,
                "chain": winning_chain,
            }
        if had_unreadable:
            return {
                "status": "unreadable",
                "last_segment": None,
                "native_base": None,
                "native_bases": [],
                "source": "unreadable",
                "chain": list(chain),
            }
        if had_unlisted:
            return {
                "status": "unlisted",
                "last_segment": segment,
                "native_base": None,
                "native_bases": [],
                "source": "unlisted",
                "detail": first_detail or "unresolved_parent",
                "chain": list(chain),
            }
        return {
            "status": "non_framework",
            "last_segment": segment,
            "native_base": None,
            "native_bases": [],
            "source": "auto_resolved_non_framework",
            "chain": list(chain),
        }

    def _resolve_single_name(
        self,
        name: str,
        summary: _ModuleSummary,
        *,
        depth: int,
        visited: frozenset[tuple[str, str]],
        chain: tuple[str, ...],
    ) -> dict[str, Any]:
        # Same-file class definition
        if name in summary.classes:
            return self._resolve_local_class(
                name,
                summary,
                depth=depth,
                visited=visited,
                chain=chain,
            )

        # Same-file class alias (e.g. BaseVS = CustomViewSet)
        if name in summary.aliases:
            visit_key = (summary.path, f"alias:{name}")
            if visit_key in visited:
                return {
                    "status": "unlisted",
                    "last_segment": name,
                    "native_base": None,
                    "native_bases": [],
                    "source": "unlisted",
                    "detail": "cycle_detected",
                    "chain": list(chain),
                }
            return self._resolve_expression(
                summary.aliases[name],
                summary,
                depth=depth + 1,
                visited=visited | {visit_key},
                chain=chain,
            )

        # Same-file declarative factory binding (e.g. Base = declarative_base())
        if name in summary.factory_natives:
            native_name = summary.factory_natives[name]
            out_chain = [*chain, native_name] if not chain or chain[-1] != native_name else list(chain)
            return {
                "status": "auto_resolved",
                "last_segment": name,
                "native_base": native_name,
                "native_bases": [native_name],
                "source": "auto_resolved",
                "chain": out_chain,
            }

        # Imported symbol
        binding = summary.imports.get(name)
        if binding is not None:
            if binding.kind == "from" and binding.imported_name:
                orig_name = binding.imported_name
                if binding.level == 0 and is_native_framework_module(binding.module):
                    if orig_name in NATIVE_FRAMEWORK_BASES:
                        out_chain = [*chain, orig_name] if chain[-1] != orig_name else list(chain)
                        return {
                            "status": "native",
                            "last_segment": name,
                            "native_base": orig_name,
                            "native_bases": [orig_name],
                            "source": "native_import_alias" if orig_name != name else "native",
                            "chain": out_chain,
                        }
                    if orig_name in NON_FRAMEWORK_BUILTIN_BASES or orig_name in NON_TARGET_STANDARD_BASES:
                        return {
                            "status": "non_framework",
                            "last_segment": name,
                            "native_base": None,
                            "native_bases": [],
                            "source": "standard_non_target" if orig_name in NON_TARGET_STANDARD_BASES else "builtin",
                            "chain": list(chain),
                        }
                if binding.level == 0 and is_non_target_standard_module(binding.module):
                    if orig_name in NON_TARGET_STANDARD_BASES or orig_name in NON_FRAMEWORK_BUILTIN_BASES:
                        return {
                            "status": "non_framework",
                            "last_segment": name,
                            "native_base": None,
                            "native_bases": [],
                            "source": "standard_non_target" if orig_name in NON_TARGET_STANDARD_BASES else "builtin",
                            "chain": list(chain),
                        }

                # Check project mapping on original unaliased name too
                mapped_orig = lookup_custom_base(orig_name, self.config.base_mappings)
                if mapped_orig is not None:
                    return {
                        "status": "project_configured",
                        "last_segment": name,
                        "native_base": mapped_orig,
                        "native_bases": [mapped_orig],
                        "source": "project_configured",
                        "chain": [*chain, orig_name, mapped_orig],
                    }

                visit_key = (summary.path, f"import:{name}")
                if visit_key in visited:
                    return {
                        "status": "unlisted",
                        "last_segment": name,
                        "native_base": None,
                        "native_bases": [],
                        "source": "unlisted",
                        "detail": "cycle_detected",
                        "chain": list(chain),
                    }
                target_summary, err = self._find_module(summary.path, binding.level, binding.module)
                if target_summary is None:
                    # Handle `from pkg import subpkg` where subpkg/__init__.py defines nothing directly
                    return {
                        "status": "unlisted",
                        "last_segment": name,
                        "native_base": None,
                        "native_bases": [],
                        "source": "unlisted",
                        "detail": err or "external_module",
                        "chain": list(chain),
                    }
                resolved = self._resolve_expression(
                    orig_name,
                    target_summary,
                    depth=depth + 1,
                    visited=visited | {visit_key},
                    chain=chain,
                )
                return self._finalize_imported_result(name, resolved)

            return {
                "status": "unlisted",
                "last_segment": name,
                "native_base": None,
                "native_bases": [],
                "source": "unlisted",
                "detail": "module_used_as_base",
                "chain": list(chain),
            }

        # Fallback: bare native / builtin name (no conflicting local or non-native import)
        if name in NATIVE_FRAMEWORK_BASES:
            return {
                "status": "native",
                "last_segment": name,
                "native_base": name,
                "native_bases": [name],
                "source": "native",
                "chain": list(chain),
            }
        if name in NON_FRAMEWORK_BUILTIN_BASES or name in UNAMBIGUOUS_NON_TARGET_BARE_BASES:
            return {
                "status": "non_framework",
                "last_segment": name,
                "native_base": None,
                "native_bases": [],
                "source": "standard_non_target" if name in UNAMBIGUOUS_NON_TARGET_BARE_BASES else "builtin",
                "chain": list(chain),
            }
        # Follow local in-repo barrel re-exports inside package `__init__.py` (e.g. `from .base_controllers import *`).
        if summary.wildcard_modules and (summary.path == "__init__.py" or summary.path.endswith("/__init__.py")):
            barrel_matches: list[tuple[_ModuleSummary, tuple[str, str]]] = []
            for w_level, w_module in summary.wildcard_modules:
                visit_key = (summary.path, f"wildcard:{w_level}:{w_module}:{name}")
                if visit_key in visited:
                    continue
                sub_summary, _ = self._find_module(summary.path, w_level, w_module)
                if sub_summary is None:
                    continue
                if (
                    name in sub_summary.classes
                    or name in sub_summary.aliases
                    or name in sub_summary.factory_natives
                    or name in sub_summary.imports
                ):
                    barrel_matches.append((sub_summary, visit_key))
            if len(barrel_matches) == 1:
                sub_summary, visit_key = barrel_matches[0]
                resolved = self._resolve_expression(
                    name,
                    sub_summary,
                    depth=depth + 1,
                    visited=visited | {visit_key},
                    chain=chain,
                )
                return self._finalize_imported_result(name, resolved)

        detail = "wildcard_import" if summary.wildcard_modules else "unresolved_name"
        return {
            "status": "unlisted",
            "last_segment": name,
            "native_base": None,
            "native_bases": [],
            "source": "unlisted",
            "detail": detail,
            "chain": list(chain),
        }

    def _resolve_dotted_name(
        self,
        parts: list[str],
        summary: _ModuleSummary,
        *,
        depth: int,
        visited: frozenset[tuple[str, str]],
        chain: tuple[str, ...],
    ) -> dict[str, Any]:
        full_name = ".".join(parts)
        head, tail = parts[0], parts[-1]

        # Same-file nested class (e.g. Outer.InnerBase)
        if full_name in summary.classes:
            return self._resolve_local_class(
                full_name,
                summary,
                depth=depth,
                visited=visited,
                chain=chain,
            )

        binding = summary.imports.get(head)
        if binding is not None:
            if binding.kind == "module":
                # `import a.b` -> binding.module == "a"; `import a.b as alias` -> binding.module == "a.b"
                module_parts = [binding.module, *parts[1:-1]]
                target_module = ".".join(part for part in module_parts if part)
                target_level = 0
            else:
                # `from pkg import submod as s` -> `s.MyViewSet`
                module_parts = [
                    *( [binding.module] if binding.module else [] ),
                    *( [binding.imported_name] if binding.imported_name else [] ),
                    *parts[1:-1],
                ]
                target_module = ".".join(part for part in module_parts if part)
                target_level = binding.level

            if target_level == 0 and is_native_framework_module(target_module):
                if tail in NATIVE_FRAMEWORK_BASES:
                    out_chain = [*chain, tail] if chain[-1] != tail else list(chain)
                    return {
                        "status": "native",
                        "last_segment": tail,
                        "native_base": tail,
                        "native_bases": [tail],
                        "source": "native",
                        "chain": out_chain,
                    }
                if tail in NON_FRAMEWORK_BUILTIN_BASES or tail in NON_TARGET_STANDARD_BASES:
                    return {
                        "status": "non_framework",
                        "last_segment": tail,
                        "native_base": None,
                        "native_bases": [],
                        "source": "standard_non_target" if tail in NON_TARGET_STANDARD_BASES else "builtin",
                        "chain": list(chain),
                    }
            if target_level == 0 and is_non_target_standard_module(target_module):
                if tail in NON_TARGET_STANDARD_BASES or tail in NON_FRAMEWORK_BUILTIN_BASES:
                    return {
                        "status": "non_framework",
                        "last_segment": tail,
                        "native_base": None,
                        "native_bases": [],
                        "source": "standard_non_target" if tail in NON_TARGET_STANDARD_BASES else "builtin",
                        "chain": list(chain),
                    }

            visit_key = (summary.path, f"dotted:{full_name}")
            if visit_key in visited:
                return {
                    "status": "unlisted",
                    "last_segment": tail,
                    "native_base": None,
                    "native_bases": [],
                    "source": "unlisted",
                    "detail": "cycle_detected",
                    "chain": list(chain),
                }
            target_summary, err = self._find_module(summary.path, target_level, target_module)
            if target_summary is not None:
                resolved = self._resolve_expression(
                    tail,
                    target_summary,
                    depth=depth + 1,
                    visited=visited | {visit_key},
                    chain=chain,
                )
                return self._finalize_imported_result(tail, resolved)
            return {
                "status": "unlisted",
                "last_segment": tail,
                "native_base": None,
                "native_bases": [],
                "source": "unlisted",
                "detail": err or "external_module",
                "chain": list(chain),
            }

        # Bare dotted fallback (e.g. models.Model / serializers.ModelSerializer in snippet without imports)
        if tail in NATIVE_FRAMEWORK_BASES:
            return {
                "status": "native",
                "last_segment": tail,
                "native_base": tail,
                "native_bases": [tail],
                "source": "native",
                "chain": list(chain),
            }
        if tail in NON_FRAMEWORK_BUILTIN_BASES or tail in UNAMBIGUOUS_NON_TARGET_BARE_BASES:
            return {
                "status": "non_framework",
                "last_segment": tail,
                "native_base": None,
                "native_bases": [],
                "source": "standard_non_target" if tail in UNAMBIGUOUS_NON_TARGET_BARE_BASES else "builtin",
                "chain": list(chain),
            }
        return {
            "status": "unlisted",
            "last_segment": tail,
            "native_base": None,
            "native_bases": [],
            "source": "unlisted",
            "detail": "unresolved_name",
            "chain": list(chain),
        }

    def _finalize_imported_result(self, display_segment: str, resolved: dict[str, Any]) -> dict[str, Any]:
        """Preserve the child's visible base segment and normalize cross-file native hits to auto_resolved."""
        out = dict(resolved)
        if out.get("status") != "unreadable":
            out["last_segment"] = display_segment
        # If an imported symbol resolved to a native base via a re-export chain, keep native only when
        # it was directly re-exported as the exact native name; custom wrappers remain auto_resolved.
        if out.get("status") == "native" and display_segment not in NATIVE_FRAMEWORK_BASES:
            out["status"] = "auto_resolved"
            out["source"] = "auto_resolved"
        return out

    def resolve_file_classes(
        self,
        path: str,
        tree: ast.Module,
        nodes: list[dict[str, Any]],
    ) -> None:
        """Resolve all class nodes in ``nodes`` using ``tree`` and bounded cross-file lookup."""
        summary = self.register_parsed_module(path, tree)
        for node in nodes:
            if node.get("kind") != "class":
                continue
            details = node.get("details")
            if not isinstance(details, dict):
                continue
            raw_bases = details.get("base_expressions")
            if raw_bases is None:
                raw_bases = details.get("bases")
            expressions = list(raw_bases) if isinstance(raw_bases, list) else []
            qname = str(node.get("qualified_name") or node.get("name") or "")
            initial_visited = frozenset({(summary.path, f"class:{qname}")})
            resolved = [
                self._resolve_expression(
                    expr,
                    summary,
                    depth=0,
                    visited=initial_visited,
                    chain=(),
                )
                for expr in expressions
            ]
            details.update(aggregate_resolved_bases(expressions, resolved))


def resolve_same_file_class_bases(
    path: str,
    tree: ast.Module,
    nodes: list[dict[str, Any]],
    *,
    framework_config: FrameworkConfig | None = None,
) -> None:
    """Resolve class bases within a single Python source file without external I/O."""
    engine = BaseResolutionEngine(framework_config=framework_config)
    engine.resolve_file_classes(path, tree, nodes)


def summarize_framework_resolution(
    files: list[dict[str, Any]],
    framework_config: FrameworkConfig | None = None,
) -> dict[str, Any]:
    """Summarize base-class resolution statistics across extracted structure files."""
    cfg = framework_config or DEFAULT_FRAMEWORK_CONFIG
    total_classes = 0
    native_resolved = 0
    auto_resolved = 0
    project_configured = 0
    non_framework = 0
    unresolved = 0

    examples: list[dict[str, Any]] = []
    seen_examples: set[tuple[str, str, str]] = set()
    unresolved_bases: set[str] = set()

    for file_item in files:
        if file_item.get("language") != "python":
            continue
        # Prefer head-side class nodes to avoid double-counting unchanged classes in base/head;
        # include base-only classes (e.g. deleted files) as fallback.
        nodes = file_item.get("nodes") or []
        head_classes = [
            n for n in nodes
            if n.get("kind") == "class" and str(n.get("node_id") or "").startswith("head:")
        ]
        target_classes = head_classes or [n for n in nodes if n.get("kind") == "class"]

        for klass in target_classes:
            qname = str(klass.get("qualified_name") or klass.get("name") or "")
            if qname.endswith(".Meta") or qname == "Meta":
                continue
            details = klass.get("details") if isinstance(klass.get("details"), dict) else {}
            resolved_bases = details.get("resolved_bases")
            if not isinstance(resolved_bases, list) or not resolved_bases:
                continue

            total_classes += 1
            statuses = [str(item.get("status") or "") for item in resolved_bases if isinstance(item, dict)]

            if "project_configured" in statuses:
                project_configured += 1
            elif "auto_resolved" in statuses:
                auto_resolved += 1
            elif "native" in statuses:
                native_resolved += 1
            elif any(s in {"unlisted", "unreadable"} for s in statuses):
                unresolved += 1
            else:
                non_framework += 1

            for item in resolved_bases:
                if not isinstance(item, dict):
                    continue
                st = str(item.get("status") or "")
                base_seg = str(item.get("last_segment") or "")
                native_base = str(item.get("native_base") or "")
                if st in {"auto_resolved", "project_configured"} and base_seg and native_base:
                    key = (qname, base_seg, native_base)
                    if key not in seen_examples and len(examples) < 10:
                        seen_examples.add(key)
                        chain = [str(c) for c in (item.get("chain") or []) if c]
                        examples.append({
                            "class_name": qname,
                            "base": base_seg,
                            "native_base": native_base,
                            "source": st,
                            "chain": chain,
                        })
                elif st == "unlisted" and base_seg:
                    # Only report unresolved base when this class did not already resolve to a native base
                    if not details.get("native_or_mapped_bases"):
                        unresolved_bases.add(base_seg)

    return {
        "config_source": cfg.config_source,
        "configured_mapping_count": len(cfg.base_mappings),
        "total_classes": total_classes,
        "native_resolved": native_resolved,
        "auto_resolved": auto_resolved,
        "project_configured": project_configured,
        "non_framework": non_framework,
        "unresolved": unresolved,
        "auto_resolved_examples": examples,
        "unresolved_bases": sorted(unresolved_bases)[:20],
    }
