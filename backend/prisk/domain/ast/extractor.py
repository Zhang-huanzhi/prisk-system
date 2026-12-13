"""Language-agnostic structure extraction orchestrator driven by ParserRegistry."""

from __future__ import annotations

from typing import Any

from ..diff.parser import DIFF_SCHEMA_VERSION
from ..ports import SourceAccessError, SourceLoader
from .base_resolver import (
    BaseResolutionEngine,
    DEFAULT_FRAMEWORK_CONFIG,
    FrameworkConfig,
    summarize_framework_resolution,
)
from .protocol import LanguageParser, ParsedStructure, ParserRegistry, StructureError
from .python_parser import (
    PYTHON_ROLES,
    PythonAstParser,
    changed_lines_for_side,
    container_kind,
    exception_type_names,
    expr_text,
    literal_facts,
    parse_python_source,
)


STRUCTURE_SCHEMA_VERSION = "prisk.structure.v2"

DEFAULT_PARSER_REGISTRY = ParserRegistry([PythonAstParser()])


def _side_result(
    parser: LanguageParser,
    source_loader: SourceLoader,
    sha: str,
    path: str | None,
    side: str,
    changed_lines: list[int],
    *,
    base_resolver: BaseResolutionEngine | None = None,
) -> dict[str, Any]:
    if path is None:
        return {"status": "absent", "nodes": [], "error": None}
    try:
        source = source_loader(sha, path)
    except SourceAccessError as exc:
        return {
            "status": "failed",
            "nodes": [],
            "error": {"code": "git_show_error", "message": str(exc), "side": side, "path": path},
        }
    if isinstance(parser, PythonAstParser):
        parsed = parser.parse_source_with_resolver(
            source,
            path,
            side,
            changed_lines=changed_lines,
            base_resolver=base_resolver,
        )
    else:
        parsed = parser.parse_source(source, path, side, changed_lines=changed_lines)
    return {
        "status": parsed["status"],
        "nodes": parsed["nodes"],
        "error": parsed["error"],
    }


def _file_structure(
    file_item: dict[str, Any],
    diff_record: dict[str, Any],
    source_loader: SourceLoader,
    parser_registry: ParserRegistry,
    *,
    base_resolver: BaseResolutionEngine | None = None,
    head_resolver: BaseResolutionEngine | None = None,
) -> dict[str, Any]:
    path = file_item.get("new_path") or file_item.get("old_path")
    role = str(file_item.get("role") or "")
    base_lines = changed_lines_for_side(file_item, "base")
    head_lines = changed_lines_for_side(file_item, "head")
    parser = parser_registry.resolve(str(path) if path else None, role)
    result: dict[str, Any] = {
        "path": path,
        "old_path": file_item.get("old_path"),
        "new_path": file_item.get("new_path"),
        "status": file_item.get("status"),
        "role": file_item.get("role"),
        "language": parser.language if parser is not None else None,
        "diff_lines": sorted(set(head_lines + base_lines)),
        "parse_status": {"base": "skipped", "head": "skipped"},
        "nodes": [],
        "structural_changes": [],
        "errors": [],
    }
    for key in ("additions", "deletions", "binary"):
        if key in file_item:
            result[key] = file_item[key]

    if parser is None:
        return result

    base_path = file_item.get("old_path")
    head_path = file_item.get("new_path")
    base_result = _side_result(
        parser,
        source_loader,
        diff_record["base_sha"],
        base_path,
        "base",
        base_lines,
        base_resolver=base_resolver,
    )
    head_result = _side_result(
        parser,
        source_loader,
        diff_record["head_sha"],
        head_path,
        "head",
        head_lines,
        base_resolver=head_resolver,
    )
    result["parse_status"] = {"base": base_result["status"], "head": head_result["status"]}
    for side_result in (base_result, head_result):
        if side_result["error"]:
            result["errors"].append(side_result["error"])
    result["nodes"] = [*base_result["nodes"], *head_result["nodes"]]
    result["structural_changes"] = parser.diff_structures(base_result["nodes"], head_result["nodes"])
    if any(value == "failed" for value in result["parse_status"].values()):
        result["parse_status"]["file"] = "degraded"
    else:
        result["parse_status"]["file"] = "ok"
    return result


def _base_record(diff_record: dict[str, Any], status: str) -> dict[str, Any]:
    return {
        "schema_version": STRUCTURE_SCHEMA_VERSION,
        "status": status,
        "repo": diff_record.get("repo"),
        "pr_number": diff_record.get("pr_number"),
        "base_sha": diff_record.get("base_sha"),
        "head_sha": diff_record.get("head_sha"),
        "source_diff": {"schema_version": diff_record.get("schema_version", DIFF_SCHEMA_VERSION)},
    }


def extract_changed_structures(
    diff_record: dict[str, Any],
    *,
    source_loader: SourceLoader | None = None,
    parser_registry: ParserRegistry | None = None,
    framework_config: FrameworkConfig | None = None,
    disable_cross_file_resolution: bool = False,
) -> dict[str, Any]:
    """Extract structural AST nodes and diffs for all supported language files in ``diff_record``."""
    active_fw_config = framework_config or DEFAULT_FRAMEWORK_CONFIG
    source_status = diff_record.get("status")
    empty_summary = {
        "files_attempted": 0,
        "files_parsed": 0,
        "files_degraded": 0,
        "nodes": 0,
        "structural_changes": 0,
        "framework_resolution": summarize_framework_resolution([], active_fw_config),
    }
    if source_status == "excluded":
        result = _base_record(diff_record, "excluded")
        result.update({"files": [], "summary": empty_summary, "errors": []})
        return result
    if source_status != "ok":
        result = _base_record(diff_record, "error")
        result.update({"files": [], "summary": empty_summary, "errors": diff_record.get("errors", [])})
        return result

    if source_loader is None:
        raise ValueError("必须注入 source_loader 回调函数以读取提交快照源码")

    registry = parser_registry or DEFAULT_PARSER_REGISTRY
    resolver_loader = None if disable_cross_file_resolution else source_loader
    base_resolver = BaseResolutionEngine(
        source_loader=resolver_loader,
        sha=str(diff_record.get("base_sha") or ""),
        framework_config=active_fw_config,
    )
    head_resolver = BaseResolutionEngine(
        source_loader=resolver_loader,
        sha=str(diff_record.get("head_sha") or ""),
        framework_config=active_fw_config,
    )
    files = [
        _file_structure(
            item,
            diff_record,
            source_loader,
            registry,
            base_resolver=base_resolver,
            head_resolver=head_resolver,
        )
        for item in diff_record.get("files", [])
    ]
    attempted_files = [item for item in files if item.get("language") is not None]
    parsed_files = sum(item["parse_status"].get("file") == "ok" for item in attempted_files)
    degraded_files = sum(item["parse_status"].get("file") == "degraded" for item in attempted_files)
    errors = [error for item in files for error in item.get("errors", [])]
    status = "error" if errors and any(error.get("code") == "git_show_error" for error in errors) else "ok"
    result = _base_record(diff_record, status)
    result.update({
        "files": files,
        "summary": {
            "files_attempted": len(attempted_files),
            "files_parsed": parsed_files,
            "files_degraded": degraded_files,
            "nodes": sum(len(item["nodes"]) for item in files),
            "structural_changes": sum(len(item["structural_changes"]) for item in files),
            "framework_resolution": summarize_framework_resolution(files, active_fw_config),
        },
        "errors": errors,
    })
    return result


__all__ = [
    "DEFAULT_PARSER_REGISTRY",
    "PYTHON_ROLES",
    "STRUCTURE_SCHEMA_VERSION",
    "BaseResolutionEngine",
    "FrameworkConfig",
    "LanguageParser",
    "ParsedStructure",
    "ParserRegistry",
    "PythonAstParser",
    "StructureError",
    "container_kind",
    "exception_type_names",
    "expr_text",
    "extract_changed_structures",
    "literal_facts",
    "parse_python_source",
]
