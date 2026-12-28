"""Path classification policies for diff roles and production/test collaboration."""

from __future__ import annotations

VALID_PATH_MODES = frozenset({"netbox", "generic"})

_TEST_SEGMENTS = frozenset({"test", "tests", "unittest", "unittests"})
_EXCLUDED_SEGMENTS = frozenset({
    "doc",
    "docs",
    "alembic",
    "migration",
    "migrations",
    "generated",
    "static",
    "config",
    "configs",
    "configuration",
    "settings",
    "template",
    "templates",
    "locale",
    "locales",
    "fixture",
    "fixtures",
    ".github",
})
_NON_PRODUCTION_FILENAMES = frozenset({
    "license",
    "notice",
    "readme",
    "changelog",
    "authors",
    "contributing",
    ".gitignore",
    ".dockerignore",
    ".editorconfig",
})
_NON_PRODUCTION_SUFFIXES = (
    ".md",
    ".rst",
    ".html",
    ".htm",
    ".tpl",
    ".jinja",
    ".jinja2",
    ".css",
    ".scss",
    ".sass",
    ".less",
    ".map",
    ".json",
    ".yaml",
    ".yml",
    ".xml",
    ".csv",
    ".txt",
    ".po",
    ".mo",
    ".pot",
    ".svg",
    ".png",
    ".jpg",
    ".jpeg",
    ".gif",
    ".ico",
    ".webp",
    ".woff",
    ".woff2",
    ".ttf",
    ".eot",
    ".sh",
    ".bash",
    ".service",
    ".timer",
    ".conf",
    ".ini",
    ".cfg",
)
_PRODUCTION_SUFFIXES = (".py", ".pyi", ".js", ".jsx", ".ts", ".tsx")


def classify_path(path: str | None, *, path_mode: str = "generic") -> str:
    """Classify a repository-relative path into ``test``, ``business``, or ``other``."""
    if path_mode not in VALID_PATH_MODES:
        raise ValueError(f"不支持的路径分类模式: {path_mode}")
    normalized = (path or "").replace("\\", "/").lower()
    base = normalized.rsplit("/", 1)[-1]
    padded = f"/{normalized}"
    if (
        "/tests/" in padded
        or "/test/" in padded
        or "/unittests/" in padded
        or "/unittest/" in padded
        or base in {"tests.py", "test.py"}
        or base.startswith("test_")
        or base.endswith("_test.py")
    ):
        return "test"
    if path_mode == "generic":
        if normalized.endswith(".py") and "/static/" not in padded:
            return "business"
        return "other"
    if normalized.startswith("netbox/") and normalized.endswith(".py") and "/static/" not in padded:
        return "business"
    return "other"


def _segments(path: str) -> list[str]:
    normalized = path.replace("\\", "/").strip()
    while normalized.startswith("./"):
        normalized = normalized[2:]
    return [part for part in normalized.strip("/").split("/") if part not in {"", "."}]


def classify_collaboration_path(path: str | None) -> str:
    """Return ``test``, ``production``, ``non_production``, or ``unknown``."""
    if not path or not str(path).strip():
        return "unknown"
    parts = _segments(str(path))
    if not parts:
        return "unknown"
    lowered = [part.casefold() for part in parts]
    if any(part in _TEST_SEGMENTS for part in lowered):
        return "test"
    filename = lowered[-1]
    if filename in {"tests.py", "test.py"}:
        return "test"
    if filename.startswith("test_") and (filename.endswith(".py") or filename.endswith(".pyi")):
        return "test"
    if filename.endswith("_test.py") or filename.endswith("_test.pyi"):
        return "test"
    directories = lowered[:-1]
    if any(part in _EXCLUDED_SEGMENTS or part.endswith("_migrations") for part in directories):
        return "non_production"
    if "revisions" in directories and "versions" in directories:
        return "non_production"
    if filename in _EXCLUDED_SEGMENTS or filename in _NON_PRODUCTION_FILENAMES:
        return "non_production"
    if filename == "settings.py" or (filename.startswith("configuration") and filename.endswith(".py")):
        return "non_production"
    if filename.endswith(_NON_PRODUCTION_SUFFIXES):
        return "non_production"
    if filename.endswith(_PRODUCTION_SUFFIXES):
        return "production"
    return "unknown"
