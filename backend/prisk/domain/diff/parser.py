"""Pure unified diff parser and change-object builder."""

from __future__ import annotations

import re
import shlex
from typing import Any, Callable, Iterable

from ..ports import DiffProvider, SourceAccessError
from .path_classifier import VALID_PATH_MODES, classify_path


DIFF_SCHEMA_VERSION = "prisk.diff.v2"
SCHEMA_VERSION = DIFF_SCHEMA_VERSION
SHA_RE = re.compile(r"^[0-9a-fA-F]{40}$")
HUNK_RE = re.compile(
    r"^@@ -(?P<old_start>\d+)(?:,(?P<old_count>\d+))? "
    r"\+(?P<new_start>\d+)(?:,(?P<new_count>\d+))? @@"
)
REQUIRED_FIELDS = ("repo", "pr_number", "base_sha", "head_sha")


def _strip_diff_path(value: str, prefix: str) -> str | None:
    value = value.strip()
    if value == "/dev/null":
        return None
    if value.startswith('"') and value.endswith('"'):
        try:
            value = bytes(value[1:-1], "utf-8").decode("unicode_escape")
        except UnicodeDecodeError:
            value = value[1:-1]
    if value.startswith(prefix):
        value = value[len(prefix):]
    if "\t" in value:
        value = value.split("\t", 1)[0]
    return value.replace("\\", "/")


def _diff_header_paths(line: str) -> tuple[str | None, str | None]:
    try:
        tokens = shlex.split(line)
    except ValueError:
        tokens = line.split()
    if len(tokens) < 4:
        return None, None
    return _strip_diff_path(tokens[2], "a/"), _strip_diff_path(tokens[3], "b/")


def _hunk_counts(match: re.Match[str]) -> tuple[int, int, int, int]:
    old_start = int(match.group("old_start"))
    old_count = int(match.group("old_count") or "1")
    new_start = int(match.group("new_start"))
    new_count = int(match.group("new_count") or "1")
    return old_start, old_count, new_start, new_count


def _status_for_paths(
    status_items: Iterable[dict[str, str | None]],
    old_path: str | None,
    new_path: str | None,
) -> dict[str, str | None] | None:
    for item in status_items:
        if item.get("new_path") == new_path or item.get("old_path") == old_path:
            return item
    return None


def parse_unified_diff(
    diff_text: str,
    status_items: Iterable[dict[str, str | None]] = (),
    *,
    path_mode: str = "generic",
) -> list[dict[str, Any]]:
    """Parse Git unified diff output into structured file/hunk/line records."""
    if path_mode not in VALID_PATH_MODES:
        raise ValueError(f"不支持的路径分类模式: {path_mode}")
    statuses = list(status_items)
    files: list[dict[str, Any]] = []
    current: dict[str, Any] | None = None
    current_hunk: dict[str, Any] | None = None
    old_line = 0
    new_line = 0

    def finalize() -> None:
        nonlocal current, current_hunk
        if current is None:
            return
        additions = 0
        deletions = 0
        for hunk in current["hunks"]:
            for item in hunk["lines"]:
                if item["kind"] == "add":
                    additions += 1
                elif item["kind"] == "delete":
                    deletions += 1
        current["additions"] = additions
        current["deletions"] = deletions
        files.append(current)
        current = None
        current_hunk = None

    for raw_line in diff_text.splitlines():
        if raw_line.startswith("diff --git "):
            finalize()
            header_old, header_new = _diff_header_paths(raw_line)
            status_item = _status_for_paths(statuses, header_old, header_new) or {}
            old_path = status_item.get("old_path") or header_old
            new_path = status_item.get("new_path") or header_new
            role = classify_path(str(new_path or old_path or ""), path_mode=path_mode)
            current = {
                "old_path": old_path,
                "new_path": new_path,
                "status": status_item.get("status") or "modified",
                "role": role,
                "is_python": str(new_path or old_path or "").lower().endswith(".py"),
                "additions": 0,
                "deletions": 0,
                "binary": False,
                "hunks": [],
            }
            current_hunk = None
            continue

        if current is None:
            continue
        if raw_line.startswith("rename from "):
            current["old_path"] = raw_line[len("rename from "):].replace("\\", "/")
            continue
        if raw_line.startswith("rename to "):
            current["new_path"] = raw_line[len("rename to "):].replace("\\", "/")
            current["role"] = classify_path(current["new_path"] or current["old_path"], path_mode=path_mode)
            current["is_python"] = str(current["new_path"] or current["old_path"] or "").lower().endswith(".py")
            continue
        if raw_line.startswith("Binary files ") or raw_line.startswith("GIT binary patch"):
            current["binary"] = True
            continue
        if raw_line.startswith("--- ") and current_hunk is None:
            current["old_path"] = _strip_diff_path(raw_line[4:], "a/")
            continue
        if raw_line.startswith("+++ ") and current_hunk is None:
            path = _strip_diff_path(raw_line[4:], "b/")
            current["new_path"] = path
            if path is not None:
                current["role"] = classify_path(path, path_mode=path_mode)
                current["is_python"] = path.lower().endswith(".py")
            continue

        hunk_match = HUNK_RE.match(raw_line)
        if hunk_match:
            old_start, old_count, new_start, new_count = _hunk_counts(hunk_match)
            old_line = old_start
            new_line = new_start
            current_hunk = {
                "old_start": old_start,
                "old_count": old_count,
                "new_start": new_start,
                "new_count": new_count,
                "lines": [],
            }
            current["hunks"].append(current_hunk)
            continue

        if current_hunk is None or raw_line.startswith("\\ No newline"):
            continue
        if raw_line.startswith("+") and not raw_line.startswith("+++"):
            current_hunk["lines"].append(
                {"kind": "add", "old_line": None, "new_line": new_line, "text": raw_line[1:]}
            )
            new_line += 1
        elif raw_line.startswith("-") and not raw_line.startswith("---"):
            current_hunk["lines"].append(
                {"kind": "delete", "old_line": old_line, "new_line": None, "text": raw_line[1:]}
            )
            old_line += 1
        elif raw_line.startswith(" "):
            current_hunk["lines"].append(
                {"kind": "context", "old_line": old_line, "new_line": new_line, "text": raw_line[1:]}
            )
            old_line += 1
            new_line += 1

    finalize()

    known = {(item.get("old_path"), item.get("new_path")) for item in files}
    for status_item in statuses:
        key = (status_item.get("old_path"), status_item.get("new_path"))
        if key in known:
            continue
        path = status_item.get("new_path") or status_item.get("old_path")
        role = classify_path(path, path_mode=path_mode)
        files.append({
            "old_path": status_item.get("old_path"),
            "new_path": status_item.get("new_path"),
            "status": status_item.get("status") or "modified",
            "role": role,
            "is_python": str(path or "").lower().endswith(".py"),
            "additions": 0,
            "deletions": 0,
            "binary": False,
            "hunks": [],
        })

    canonical: dict[tuple[str, str | None, str | None], dict[str, Any]] = {}
    for item in files:
        status_item = _status_for_paths(statuses, item.get("old_path"), item.get("new_path"))
        status = str(item.get("status") or (status_item or {}).get("status") or "modified")
        item["status"] = status
        if status == "added":
            item["old_path"] = None
        elif status == "deleted":
            item["new_path"] = None
        item["role"] = classify_path(item.get("new_path") or item.get("old_path"), path_mode=path_mode)
        item["is_python"] = str(item.get("new_path") or item.get("old_path") or "").lower().endswith(".py")
        key = (status, item.get("old_path"), item.get("new_path"))
        previous = canonical.get(key)
        if previous is None or len(item.get("hunks", [])) > len(previous.get("hunks", [])):
            canonical[key] = item

    return sorted(canonical.values(), key=lambda item: (item.get("new_path") or item.get("old_path") or ""))


def _source(record: dict[str, Any]) -> dict[str, Any]:
    return {
        key: record.get(key)
        for key in ("pr_number", "title", "url", "author", "merged_at", "sample_window", "size_band")
        if key in record
    }


def _error_object(record: dict[str, Any], errors: list[dict[str, str]]) -> dict[str, Any]:
    return {
        "schema_version": SCHEMA_VERSION,
        "status": "error",
        "repo": record.get("repo"),
        "pr_number": record.get("pr_number"),
        "source": _source(record),
        "errors": errors,
    }


def build_change_object(
    record: dict[str, Any],
    diff_provider: DiffProvider | None = None,
    *,
    path_mode: str = "generic",
    diff_reader: Callable[[str, str], str] | None = None,
    status_reader: Callable[[str, str], list[dict[str, str | None]]] | None = None,
    commit_verifier: Callable[[str], None] | None = None,
    merge_base_resolver: Callable[[str, str], str] | None = None,
) -> dict[str, Any]:
    """Build a three-dot unified change object via a DiffProvider port or injected readers."""
    if path_mode not in VALID_PATH_MODES:
        raise ValueError(f"不支持的路径分类模式: {path_mode}")
    if "_input_error" in record:
        return _error_object(record, [record["_input_error"]])

    errors: list[dict[str, str]] = []
    for field in REQUIRED_FIELDS:
        if field not in record or record.get(field) in (None, ""):
            errors.append({"code": "missing_field", "message": f"缺少字段: {field}"})
    for field in ("base_sha", "head_sha"):
        if field in record and record.get(field) and not SHA_RE.fullmatch(str(record[field])):
            errors.append({"code": "invalid_sha", "message": f"{field} 不是 40 位提交 SHA"})
    if errors:
        return _error_object(record, errors)

    availability = record.get("availability")
    if isinstance(availability, dict):
        exclusion_reason = availability.get("exclusion_reason")
        if exclusion_reason or availability.get("diff_ok") is False:
            return {
                "schema_version": DIFF_SCHEMA_VERSION,
                "status": "excluded",
                "repo": record.get("repo"),
                "pr_number": record.get("pr_number"),
                "source": _source(record),
                "exclusion_reason": exclusion_reason or "unavailable",
                "errors": [],
            }

    verify_fn = commit_verifier or (diff_provider.verify_commit if diff_provider is not None else None)
    merge_base_fn = merge_base_resolver or (diff_provider.resolve_merge_base if diff_provider is not None else None)
    status_fn = status_reader or (diff_provider.read_name_status if diff_provider is not None else None)
    diff_fn = diff_reader or (diff_provider.read_diff_text if diff_provider is not None else None)
    if verify_fn is None or merge_base_fn is None or status_fn is None or diff_fn is None:
        raise ValueError("必须提供 diff_provider 或完整的 diff/status/commit 读取回调")

    base_sha = str(record["base_sha"])
    head_sha = str(record["head_sha"])
    try:
        verify_fn(base_sha)
        verify_fn(head_sha)
        merge_base = merge_base_fn(base_sha, head_sha)
        status_items = status_fn(base_sha, head_sha)
        diff_text = diff_fn(base_sha, head_sha)
        files = parse_unified_diff(diff_text, status_items, path_mode=path_mode)
    except SourceAccessError as exc:
        return _error_object(record, [{"code": "git_error", "message": str(exc)}])

    business_files = sum(item["role"] == "business" for item in files)
    test_files = sum(item["role"] == "test" for item in files)
    other_files = sum(item["role"] == "other" for item in files)
    additions = sum(int(item["additions"]) for item in files)
    deletions = sum(int(item["deletions"]) for item in files)
    business_changed = business_files > 0
    test_changed = test_files > 0
    summary = {
        "files_changed": len(files),
        "business_files": business_files,
        "test_files": test_files,
        "other_files": other_files,
        "additions": additions,
        "deletions": deletions,
        "business_changed": business_changed,
        "test_changed": test_changed,
        "test_cochanged": business_changed and test_changed,
    }
    return {
        "schema_version": SCHEMA_VERSION,
        "status": "ok",
        "repo": record.get("repo"),
        "pr_number": record.get("pr_number"),
        "base_sha": base_sha,
        "head_sha": head_sha,
        "merge_base_sha": merge_base,
        "diff_mode": "three_dot",
        "source": _source(record),
        "files": files,
        "summary": summary,
        "errors": [],
    }
