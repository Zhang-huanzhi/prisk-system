"""Optional project-level configuration loader (.prisk.toml and pyproject.toml [tool.prisk]).

Zero external dependencies: relies exclusively on Python 3.12+ stdlib ``tomllib``.
Discovery order (completely optional; zero-config by default):
  1. Explicit CLI/API config path (if supplied)
  2. Local workspace ``.prisk.toml``
  3. Local workspace ``pyproject.toml`` (only when ``[tool.prisk]`` section exists)
  4. Target commit snapshot ``.prisk.toml`` via ``SourceLoader``
  5. Target commit snapshot ``pyproject.toml`` (only when ``[tool.prisk]`` section exists)
  6. Default zero-config ``FrameworkConfig(config_source="none")``
"""

from __future__ import annotations

import tomllib
from dataclasses import dataclass
from pathlib import Path, PurePosixPath
from typing import Any

from ..domain.ast import (
    DEFAULT_FRAMEWORK_CONFIG,
    DEFAULT_MAX_FILES_PER_SIDE,
    DEFAULT_MAX_RESOLUTION_DEPTH,
    MAX_RESOLUTION_DEPTH,
    MIN_RESOLUTION_DEPTH,
    NATIVE_FRAMEWORK_BASES,
    FrameworkConfig,
)
from ..domain.ast.framework_bases import dotted_parts
from ..domain.ports import SourceAccessError, SourceLoader
from ..domain.rules.core.contracts import PACK_ID_PATTERN
from .git_client import ProjectError


PRISK_TOML_FILENAME = ".prisk.toml"
PYPROJECT_TOML_FILENAME = "pyproject.toml"
MAX_FILES_PER_SIDE_LIMIT = 256


@dataclass(frozen=True)
class ProjectPacksConfig:
    """Optional ``[packs]`` / ``[tool.prisk.packs]`` override configuration."""

    enabled: tuple[str, ...] | None = None
    config_source: str = "none"


@dataclass(frozen=True)
class ProjectConfig:
    """Unified optional project configuration combining framework and Rule Pack settings."""

    framework: FrameworkConfig = DEFAULT_FRAMEWORK_CONFIG
    packs: ProjectPacksConfig = ProjectPacksConfig()


DEFAULT_PROJECT_PACKS_CONFIG = ProjectPacksConfig()
DEFAULT_PROJECT_CONFIG = ProjectConfig()


def _validate_source_roots(raw: Any, *, source_label: str) -> tuple[str, ...]:
    if raw is None:
        return ()
    if not isinstance(raw, list) or not all(isinstance(item, str) for item in raw):
        raise ProjectError(
            "invalid_project_config",
            f"项目配置 {source_label} 中的 framework.source_roots 必须是字符串列表",
        )
    normalized: list[str] = []
    seen: set[str] = set()
    for entry in raw:
        cleaned = entry.strip().replace("\\", "/")
        if not cleaned or cleaned == ".":
            continue
        if cleaned.startswith("/") or (len(cleaned) >= 2 and cleaned[1] == ":"):
            raise ProjectError(
                "invalid_project_config",
                f"项目配置 {source_label} 中的 source_roots 不允许绝对路径: {entry!r}",
            )
        parts = PurePosixPath(cleaned).parts
        if ".." in parts:
            raise ProjectError(
                "invalid_project_config",
                f"项目配置 {source_label} 中的 source_roots 不允许包含 '..': {entry!r}",
            )
        rel = "/".join(part for part in parts if part not in {"", "."})
        if rel and rel not in seen:
            seen.add(rel)
            normalized.append(rel)
    return tuple(normalized)


def _validate_base_mappings(raw: Any, *, source_label: str) -> dict[str, str]:
    if raw is None:
        return {}
    if not isinstance(raw, dict):
        raise ProjectError(
            "invalid_project_config",
            f"项目配置 {source_label} 中的 framework.base_mappings 必须是键值对表",
        )
    validated: dict[str, str] = {}
    allowed_preview = ", ".join(sorted(NATIVE_FRAMEWORK_BASES))
    for key, value in raw.items():
        if not isinstance(key, str) or not key.strip() or dotted_parts(key) is None:
            raise ProjectError(
                "invalid_project_config",
                f"项目配置 {source_label} 中的基类映射键无效: {key!r}（须为合法标识符或点分路径）",
            )
        if not isinstance(value, str) or value.strip() not in NATIVE_FRAMEWORK_BASES:
            raise ProjectError(
                "invalid_project_config",
                f"项目配置 {source_label} 中 {key!r} 的目标基类 {value!r} 不在受支持的原生 Django/DRF 基类集合中"
                f"（可选: {allowed_preview}）",
            )
        validated[key.strip()] = value.strip()
    return validated


def _validate_int_range(
    raw: Any,
    *,
    field_name: str,
    default: int,
    min_value: int,
    max_value: int,
    source_label: str,
) -> int:
    if raw is None:
        return default
    if not isinstance(raw, int) or isinstance(raw, bool) or not min_value <= raw <= max_value:
        raise ProjectError(
            "invalid_project_config",
            f"项目配置 {source_label} 中的 framework.{field_name} 必须是 {min_value}..{max_value} 的整数",
        )
    return raw


def _validate_packs_section(raw: Any, *, source_label: str) -> ProjectPacksConfig:
    if raw is None:
        return DEFAULT_PROJECT_PACKS_CONFIG
    if not isinstance(raw, dict):
        raise ProjectError(
            "invalid_project_config",
            f"项目配置 {source_label} 中的 packs 必须是表对象",
        )
    unknown_keys = sorted(set(raw) - {"enabled"})
    if unknown_keys:
        raise ProjectError(
            "invalid_project_config",
            f"项目配置 {source_label} 中的 packs 包含不支持的字段: {unknown_keys}（仅支持 enabled）",
        )
    if "enabled" not in raw:
        return DEFAULT_PROJECT_PACKS_CONFIG
    enabled_raw = raw["enabled"]
    if not isinstance(enabled_raw, list) or not all(isinstance(item, str) for item in enabled_raw):
        raise ProjectError(
            "invalid_project_config",
            f"项目配置 {source_label} 中的 packs.enabled 必须是字符串列表",
        )
    cleaned: list[str] = []
    seen: set[str] = set()
    for entry in enabled_raw:
        pid = entry.strip()
        if not PACK_ID_PATTERN.fullmatch(pid):
            raise ProjectError(
                "invalid_project_config",
                f"项目配置 {source_label} 中的 packs.enabled 包含非法 pack_id: {entry!r}（需匹配 ^[a-z][a-z0-9_]*$）",
            )
        if pid not in seen:
            seen.add(pid)
            cleaned.append(pid)
    return ProjectPacksConfig(enabled=tuple(cleaned), config_source=source_label)


def parse_project_toml(
    raw_text: str,
    *,
    is_pyproject: bool,
    config_source: str,
) -> ProjectConfig | None:
    """Parse TOML text into ``ProjectConfig`` (framework + optional packs section).

    Returns ``None`` for ``pyproject.toml`` files that do not define a ``[tool.prisk]`` section.
    """
    try:
        parsed = tomllib.loads(raw_text)
    except tomllib.TOMLDecodeError as exc:
        raise ProjectError(
            "invalid_project_config",
            f"项目配置文件 {config_source} TOML 语法错误: {exc}",
        ) from exc

    if is_pyproject:
        tool_section = parsed.get("tool")
        if not isinstance(tool_section, dict) or "prisk" not in tool_section:
            return None
        prisk_section = tool_section.get("prisk")
        if not isinstance(prisk_section, dict):
            raise ProjectError(
                "invalid_project_config",
                f"项目配置 {config_source} 中的 [tool.prisk] 必须是表对象",
            )
    else:
        prisk_section = parsed

    packs_cfg = _validate_packs_section(prisk_section.get("packs"), source_label=config_source)

    fw_section = prisk_section.get("framework")
    if fw_section is None:
        return ProjectConfig(
            framework=FrameworkConfig(config_source=config_source),
            packs=packs_cfg,
        )
    if not isinstance(fw_section, dict):
        raise ProjectError(
            "invalid_project_config",
            f"项目配置 {config_source} 中的 framework 必须是表对象",
        )

    base_mappings = _validate_base_mappings(fw_section.get("base_mappings"), source_label=config_source)
    source_roots = _validate_source_roots(fw_section.get("source_roots"), source_label=config_source)
    max_depth = _validate_int_range(
        fw_section.get("max_depth"),
        field_name="max_depth",
        default=DEFAULT_MAX_RESOLUTION_DEPTH,
        min_value=MIN_RESOLUTION_DEPTH,
        max_value=MAX_RESOLUTION_DEPTH,
        source_label=config_source,
    )
    max_files = _validate_int_range(
        fw_section.get("max_files_per_side"),
        field_name="max_files_per_side",
        default=DEFAULT_MAX_FILES_PER_SIDE,
        min_value=1,
        max_value=MAX_FILES_PER_SIDE_LIMIT,
        source_label=config_source,
    )
    return ProjectConfig(
        framework=FrameworkConfig(
            base_mappings=base_mappings,
            source_roots=source_roots,
            max_depth=max_depth,
            max_files_per_side=max_files,
            config_source=config_source,
        ),
        packs=packs_cfg,
    )


def parse_project_framework_toml(
    raw_text: str,
    *,
    is_pyproject: bool,
    config_source: str,
) -> FrameworkConfig | None:
    """Parse TOML text into ``FrameworkConfig``.

    Returns ``None`` for ``pyproject.toml`` files that do not define a ``[tool.prisk]`` section.
    """
    parsed = parse_project_toml(raw_text, is_pyproject=is_pyproject, config_source=config_source)
    return parsed.framework if parsed is not None else None


def _read_workspace_text(path: Path) -> str | None:
    if not path.is_file():
        return None
    try:
        return path.read_text(encoding="utf-8-sig")
    except OSError as exc:
        raise ProjectError("invalid_project_config", f"无法读取项目配置文件 {path}: {exc}") from exc


def _read_commit_text(
    source_loader: SourceLoader | None,
    sha: str | None,
    rel_path: str,
) -> str | None:
    if source_loader is None or not sha:
        return None
    try:
        return source_loader(sha, rel_path)
    except SourceAccessError:
        return None


def load_project_config(
    repo_path: Path,
    *,
    head_sha: str | None = None,
    source_loader: SourceLoader | None = None,
    explicit_config_path: Path | None = None,
) -> ProjectConfig:
    """Discover and parse optional project config (framework + packs) with zero-config fallback."""
    if explicit_config_path is not None:
        resolved = explicit_config_path.expanduser().resolve()
        if not resolved.is_file():
            raise ProjectError("invalid_project_config", f"指定的项目配置文件不存在: {explicit_config_path}")
        text = _read_workspace_text(resolved)
        if text is None:
            raise ProjectError("invalid_project_config", f"无法读取项目配置文件: {explicit_config_path}")
        is_pyproject = resolved.name.lower() == PYPROJECT_TOML_FILENAME
        source_label = f"cli:{resolved.name}"
        cfg = parse_project_toml(text, is_pyproject=is_pyproject, config_source=source_label)
        if cfg is None:
            raise ProjectError(
                "invalid_project_config",
                f"指定的 {resolved.name} 中未找到 [tool.prisk] 配置段",
            )
        return cfg

    repo = repo_path.expanduser().resolve()

    # 1. Local workspace .prisk.toml
    ws_prisk = _read_workspace_text(repo / PRISK_TOML_FILENAME)
    if ws_prisk is not None:
        parsed = parse_project_toml(
            ws_prisk,
            is_pyproject=False,
            config_source=f"workspace:{PRISK_TOML_FILENAME}",
        )
        if parsed is not None:
            return parsed

    # 2. Local workspace pyproject.toml [tool.prisk]
    ws_pyproject = _read_workspace_text(repo / PYPROJECT_TOML_FILENAME)
    if ws_pyproject is not None:
        parsed = parse_project_toml(
            ws_pyproject,
            is_pyproject=True,
            config_source=f"workspace:{PYPROJECT_TOML_FILENAME}",
        )
        if parsed is not None:
            return parsed

    # 3. Fallback: target commit snapshot .prisk.toml
    commit_prisk = _read_commit_text(source_loader, head_sha, PRISK_TOML_FILENAME)
    if commit_prisk is not None:
        parsed = parse_project_toml(
            commit_prisk,
            is_pyproject=False,
            config_source=f"commit:{PRISK_TOML_FILENAME}",
        )
        if parsed is not None:
            return parsed

    # 4. Fallback: target commit snapshot pyproject.toml [tool.prisk]
    commit_pyproject = _read_commit_text(source_loader, head_sha, PYPROJECT_TOML_FILENAME)
    if commit_pyproject is not None:
        parsed = parse_project_toml(
            commit_pyproject,
            is_pyproject=True,
            config_source=f"commit:{PYPROJECT_TOML_FILENAME}",
        )
        if parsed is not None:
            return parsed

    return DEFAULT_PROJECT_CONFIG


def load_project_framework_config(
    repo_path: Path,
    *,
    head_sha: str | None = None,
    source_loader: SourceLoader | None = None,
    explicit_config_path: Path | None = None,
) -> FrameworkConfig:
    """Discover and parse optional project framework config with zero-config fallback."""
    return load_project_config(
        repo_path,
        head_sha=head_sha,
        source_loader=source_loader,
        explicit_config_path=explicit_config_path,
    ).framework
