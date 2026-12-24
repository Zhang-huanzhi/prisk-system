"""Framework-agnostic zero-config stack detector driven strictly by PackManifest signals."""

from __future__ import annotations

import ast
import configparser
import re
import tomllib
from dataclasses import dataclass
from typing import Any, Callable, Iterable

from ...ports import SourceAccessError, SourceLoader
from .pack_registry import PackRegistry


SOURCE_CLI_OR_API = "cli_or_api"
SOURCE_PROJECT_CONFIG = "project_config"
SOURCE_MANIFEST = "manifest"
SOURCE_IMPORT_FALLBACK = "import_fallback"
SOURCE_ALWAYS_ON_ONLY = "always_on_only"

DEFAULT_MANIFEST_MAX_DEPTH = 2

_ROOT_FALLBACK_MANIFESTS: tuple[str, ...] = (
    "pyproject.toml",
    "requirements.txt",
    "Pipfile",
    "setup.cfg",
)

_SKIP_DIRS: frozenset[str] = frozenset({
    ".git",
    ".hg",
    ".svn",
    ".venv",
    "venv",
    "env",
    "node_modules",
    "__pycache__",
    ".tox",
    ".nox",
    ".mypy_cache",
    ".pytest_cache",
    ".ruff_cache",
    ".eggs",
    "dist",
    "build",
    "site-packages",
})

_DEV_GROUP_TOKENS: frozenset[str] = frozenset({
    "dev",
    "test",
    "tests",
    "testing",
    "lint",
    "type",
    "types",
    "typing",
    "doc",
    "docs",
    "check",
    "checks",
    "ci",
    "build",
    "format",
    "fmt",
    "style",
    "qa",
    "cov",
    "coverage",
})

_PEP503_SEP_RE = re.compile(r"[-_.]+")
_TOKEN_SPLIT_RE = re.compile(r"[-_.\s]+")
_PKG_NAME_RE = re.compile(r"^[A-Za-z0-9](?:[A-Za-z0-9._-]*[A-Za-z0-9])?$")
_SPEC_SPLIT_RE = re.compile(r"(?:===|==|!=|<=|>=|<|>|~=|@)")
_IMPORT_LINE_RE = re.compile(r"^\s*(?:from\s+([A-Za-z_][A-Za-z0-9_.]*)\s+import\b|import\s+(.+))")
_SKIP_REQ_PREFIXES: tuple[str, ...] = (
    "-r",
    "-c",
    "-e",
    "-f",
    "-i",
    "--",
    "http://",
    "https://",
    "git+",
    "hg+",
    "svn+",
    "bzr+",
    "./",
    "../",
    "/",
)

FileLister = Callable[..., list[str]]


def normalize_package_name(name: str) -> str:
    """Normalize a Python distribution name according to PEP 503."""
    return _PEP503_SEP_RE.sub("-", name.strip()).lower()


@dataclass(frozen=True)
class PackResolution:
    """Structured outcome of L1 stack detection and pack activation."""

    active_packs: tuple[str, ...]
    skipped_packs: tuple[str, ...]
    excluded_by_stack: tuple[str, ...]
    source: str
    manifest_files: tuple[str, ...] = ()
    detected_packages: tuple[str, ...] = ()
    detected_unsupported_deps: tuple[str, ...] = ()

    def to_dict(self) -> dict[str, Any]:
        return {
            "active_packs": list(self.active_packs),
            "skipped_packs": list(self.skipped_packs),
            "excluded_by_stack": list(self.excluded_by_stack),
            "excluded_by_stack_count": len(self.excluded_by_stack),
            "source": self.source,
            "manifest_files": list(self.manifest_files),
            "detected_packages": list(self.detected_packages),
            "detected_unsupported_deps": list(self.detected_unsupported_deps),
        }


def _is_dev_label(label: str) -> bool:
    tokens = {tok for tok in _TOKEN_SPLIT_RE.split(label.strip().lower()) if tok}
    return bool(tokens & _DEV_GROUP_TOKENS)


def _is_manifest_path(rel_path: str, *, max_depth: int) -> bool:
    norm = rel_path.replace("\\", "/").strip("/")
    if not norm:
        return False
    parts = norm.split("/")
    dir_parts = parts[:-1]
    if len(dir_parts) > max_depth:
        return False
    for segment in dir_parts:
        low = segment.lower()
        if low in _SKIP_DIRS or low.endswith(".egg-info"):
            return False
    filename = parts[-1]
    lower_name = filename.lower()
    if lower_name in {"pyproject.toml", "pipfile", "setup.cfg"}:
        return True
    return lower_name.startswith("requirements") and lower_name.endswith(".txt")


def _is_dev_requirements_file(rel_path: str) -> bool:
    filename = rel_path.replace("\\", "/").rsplit("/", 1)[-1].lower()
    if not (filename.startswith("requirements") and filename.endswith(".txt")):
        return False
    middle = filename[len("requirements") : -len(".txt")]
    return _is_dev_label(middle) if middle else False


def _extract_dep_name(raw_spec: str) -> str | None:
    line = raw_spec.split("#", 1)[0].strip()
    if not line:
        return None
    low = line.lower()
    if any(low.startswith(prefix) for prefix in _SKIP_REQ_PREFIXES):
        return None
    # Strip trailing backslash continuation marker if present
    line = line.split(";", 1)[0].strip()
    if not line:
        return None
    head = _SPEC_SPLIT_RE.split(line, maxsplit=1)[0].strip()
    head = head.split("[", 1)[0].strip()
    if not head or not _PKG_NAME_RE.fullmatch(head):
        return None
    return normalize_package_name(head)


def _parse_requirements_txt(text: str) -> set[str]:
    found: set[str] = set()
    for line in text.splitlines():
        name = _extract_dep_name(line)
        if name:
            found.add(name)
    return found


def _parse_pyproject_toml(text: str) -> set[str]:
    try:
        parsed = tomllib.loads(text)
    except tomllib.TOMLDecodeError:
        return set()
    found: set[str] = set()

    project = parsed.get("project")
    if isinstance(project, dict):
        deps = project.get("dependencies")
        if isinstance(deps, list):
            for entry in deps:
                if isinstance(entry, str):
                    name = _extract_dep_name(entry)
                    if name:
                        found.add(name)
        optional_deps = project.get("optional-dependencies")
        if isinstance(optional_deps, dict):
            for group_name, entries in optional_deps.items():
                if not isinstance(group_name, str) or _is_dev_label(group_name):
                    continue
                if isinstance(entries, list):
                    for entry in entries:
                        if isinstance(entry, str):
                            name = _extract_dep_name(entry)
                            if name:
                                found.add(name)

    tool = parsed.get("tool")
    if isinstance(tool, dict):
        poetry = tool.get("poetry")
        if isinstance(poetry, dict):
            poetry_deps = poetry.get("dependencies")
            if isinstance(poetry_deps, dict):
                for key in poetry_deps:
                    if isinstance(key, str) and key.strip().lower() != "python":
                        norm = _extract_dep_name(key)
                        if norm:
                            found.add(norm)
            groups = poetry.get("group")
            if isinstance(groups, dict):
                for group_name, group_body in groups.items():
                    if not isinstance(group_name, str) or _is_dev_label(group_name):
                        continue
                    if isinstance(group_body, dict):
                        group_deps = group_body.get("dependencies")
                        if isinstance(group_deps, dict):
                            for key in group_deps:
                                if isinstance(key, str) and key.strip().lower() != "python":
                                    norm = _extract_dep_name(key)
                                    if norm:
                                        found.add(norm)
    return found


def _parse_pipfile(text: str) -> set[str]:
    try:
        parsed = tomllib.loads(text)
    except tomllib.TOMLDecodeError:
        return set()
    packages = parsed.get("packages")
    if not isinstance(packages, dict):
        return set()
    found: set[str] = set()
    for key in packages:
        if isinstance(key, str):
            norm = _extract_dep_name(key)
            if norm:
                found.add(norm)
    return found


def _parse_setup_cfg(text: str) -> set[str]:
    parser = configparser.ConfigParser(interpolation=None)
    try:
        parser.read_string(text)
    except configparser.Error:
        return set()
    found: set[str] = set()
    if parser.has_option("options", "install_requires"):
        raw = parser.get("options", "install_requires")
        found.update(_parse_requirements_txt(raw))
    if parser.has_section("options.extras_require"):
        for group_name, raw in parser.items("options.extras_require"):
            if _is_dev_label(group_name):
                continue
            found.update(_parse_requirements_txt(raw))
    return found


def _parse_manifest_runtime_deps(rel_path: str, text: str) -> set[str]:
    filename = rel_path.replace("\\", "/").rsplit("/", 1)[-1].lower()
    if filename == "pyproject.toml":
        return _parse_pyproject_toml(text)
    if filename == "pipfile":
        return _parse_pipfile(text)
    if filename == "setup.cfg":
        return _parse_setup_cfg(text)
    if filename.startswith("requirements") and filename.endswith(".txt"):
        if _is_dev_requirements_file(rel_path):
            return set()
        return _parse_requirements_txt(text)
    return set()


def _extract_imported_modules(source_text: str) -> set[str]:
    modules: set[str] = set()
    try:
        tree = ast.parse(source_text)
    except SyntaxError:
        for line in source_text.splitlines():
            match = _IMPORT_LINE_RE.match(line)
            if not match:
                continue
            if match.group(1):
                modules.add(match.group(1).strip())
            elif match.group(2):
                for part in match.group(2).split(","):
                    target = part.strip().split(" ", 1)[0].strip()
                    if target:
                        modules.add(target)
        return modules

    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                if alias.name:
                    modules.add(alias.name)
        elif isinstance(node, ast.ImportFrom) and node.level == 0 and node.module:
            modules.add(node.module)
    return modules


def _marker_matches(module_name: str, marker: str) -> bool:
    clean_mod = module_name.strip()
    clean_marker = marker.strip()
    if not clean_mod or not clean_marker:
        return False
    return clean_mod == clean_marker or clean_mod.startswith(f"{clean_marker}.")


def _safe_read(loader: SourceLoader | None, sha: str | None, rel_path: str) -> str | None:
    if loader is None or not sha or not rel_path:
        return None
    try:
        return loader(sha, rel_path)
    except SourceAccessError:
        return None


def _finalize_resolution(
    pack_registry: PackRegistry,
    selected_packs: Iterable[str],
    *,
    source: str,
    manifest_files: Iterable[str] = (),
    detected_packages: Iterable[str] = (),
    detected_unsupported_deps: Iterable[str] = (),
) -> PackResolution:
    requested = list(selected_packs)
    requested.extend(pack_registry.always_on_packs())
    active = pack_registry.expand_requires(requested)
    active_set = set(active)
    skipped = tuple(pid for pid in pack_registry.pack_ids() if pid not in active_set)
    excluded = tuple(
        binding.rule_id
        for binding in pack_registry.all_bindings()
        if binding.pack not in active_set
    )
    return PackResolution(
        active_packs=active,
        skipped_packs=skipped,
        excluded_by_stack=excluded,
        source=source,
        manifest_files=tuple(sorted(set(manifest_files))),
        detected_packages=tuple(sorted(set(detected_packages))),
        detected_unsupported_deps=tuple(sorted(set(detected_unsupported_deps))),
    )


def _discover_manifests(
    *,
    head_sha: str | None,
    source_loader: SourceLoader | None,
    file_lister: FileLister | None,
    max_depth: int,
) -> list[str]:
    if not head_sha or source_loader is None:
        return []
    if file_lister is not None:
        try:
            candidates = file_lister(head_sha, max_depth=max_depth)
        except SourceAccessError:
            candidates = []
        return sorted(path for path in candidates if _is_manifest_path(path, max_depth=max_depth))
    found: list[str] = []
    for name in _ROOT_FALLBACK_MANIFESTS:
        if _safe_read(source_loader, head_sha, name) is not None:
            found.append(name)
    return found


def resolve_active_packs(
    pack_registry: PackRegistry,
    *,
    explicit_packs: Iterable[str] | None = None,
    config_packs: Iterable[str] | None = None,
    head_sha: str | None = None,
    base_sha: str | None = None,
    source_loader: SourceLoader | None = None,
    file_lister: FileLister | None = None,
    changed_files: Iterable[dict[str, Any]] | None = None,
    max_depth: int = DEFAULT_MANIFEST_MAX_DEPTH,
) -> PackResolution:
    """Resolve active Rule Packs following strict L1 precedence.

    Precedence:
      1. ``explicit_packs`` (CLI ``--pack`` / API ``packs``)
      2. ``config_packs`` (``.prisk.toml [packs].enabled`` / ``pyproject.toml [tool.prisk.packs].enabled``)
      3. Runtime dependency manifests at ``head_sha`` (root + depth <= ``max_depth``)
      4. Import marker fallback across changed Python files (only when no manifest exists)
      5. ``always_on`` packs only
    """
    # Always merge always_on and expand transitive requires closure.
    if explicit_packs is not None:
        return _finalize_resolution(pack_registry, explicit_packs, source=SOURCE_CLI_OR_API)

    if config_packs is not None:
        return _finalize_resolution(pack_registry, config_packs, source=SOURCE_PROJECT_CONFIG)

    manifest_paths = _discover_manifests(
        head_sha=head_sha,
        source_loader=source_loader,
        file_lister=file_lister,
        max_depth=max_depth,
    )
    if manifest_paths:
        detected_pkgs: set[str] = set()
        for rel_path in manifest_paths:
            text = _safe_read(source_loader, head_sha, rel_path)
            if text is None:
                continue
            detected_pkgs.update(_parse_manifest_runtime_deps(rel_path, text))

        claimed_pkgs: set[str] = set()
        matched_packs: list[str] = []
        for manifest in pack_registry.manifests():
            manifest_pkgs = {normalize_package_name(pkg) for pkg in manifest.pypi_packages if pkg.strip()}
            claimed_pkgs.update(manifest_pkgs)
            if not manifest.always_on and (detected_pkgs & manifest_pkgs):
                matched_packs.append(manifest.pack_id)

        unsupported = sorted(pkg for pkg in detected_pkgs if pkg not in claimed_pkgs)
        return _finalize_resolution(
            pack_registry,
            matched_packs,
            source=SOURCE_MANIFEST,
            manifest_files=manifest_paths,
            detected_packages=detected_pkgs,
            detected_unsupported_deps=unsupported,
        )

    # L1.4: Import marker fallback only when NO dependency manifest file exists at all.
    imported_modules: set[str] = set()
    if changed_files and source_loader is not None:
        for file_item in changed_files:
            if not isinstance(file_item, dict):
                continue
            new_path = str(file_item.get("new_path") or "")
            old_path = str(file_item.get("old_path") or "")
            display_path = new_path or old_path or str(file_item.get("path") or "")
            is_py = bool(file_item.get("is_python")) or display_path.lower().endswith(".py")
            if not is_py:
                continue
            text = _safe_read(source_loader, head_sha, new_path) if new_path else None
            if text is None and old_path:
                text = _safe_read(source_loader, base_sha, old_path)
            if text is None and not new_path and not old_path:
                text = _safe_read(source_loader, head_sha, display_path)
            if text:
                imported_modules.update(_extract_imported_modules(text))

    fallback_packs: list[str] = []
    if imported_modules:
        for manifest in pack_registry.manifests():
            if manifest.always_on or not manifest.import_markers:
                continue
            if any(
                _marker_matches(mod, marker)
                for mod in imported_modules
                for marker in manifest.import_markers
            ):
                fallback_packs.append(manifest.pack_id)

    source = SOURCE_IMPORT_FALLBACK if fallback_packs else SOURCE_ALWAYS_ON_ONLY
    return _finalize_resolution(pack_registry, fallback_packs, source=source)


__all__ = [
    "DEFAULT_MANIFEST_MAX_DEPTH",
    "SOURCE_ALWAYS_ON_ONLY",
    "SOURCE_CLI_OR_API",
    "SOURCE_IMPORT_FALLBACK",
    "SOURCE_MANIFEST",
    "SOURCE_PROJECT_CONFIG",
    "PackResolution",
    "normalize_package_name",
    "resolve_active_packs",
]
