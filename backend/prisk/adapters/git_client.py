"""Read-only Git adapter consolidating all subprocess interactions."""

from __future__ import annotations

import hashlib
import re
import subprocess
from pathlib import Path
from typing import Any

from ..domain.ports import SourceAccessError


SHA_RE = re.compile(r"^[0-9a-fA-F]{40}$")


class GitError(SourceAccessError):
    """Low-level Git execution error."""


class ProjectError(ValueError):
    """Structured domain/application error for local Git repositories and refs."""

    def __init__(self, code: str, message: str) -> None:
        super().__init__(message)
        self.code = code


def run_git(repo: Path, args: list[str], *, text: bool = True) -> str | bytes:
    """Execute a read-only Git command inside ``repo``."""
    result = subprocess.run(
        ["git", *args],
        cwd=repo,
        capture_output=True,
        text=text,
        encoding="utf-8" if text else None,
        errors="replace" if text else None,
        check=False,
    )
    if result.returncode:
        raw_err = result.stderr or result.stdout
        if isinstance(raw_err, bytes):
            detail = raw_err.decode("utf-8", errors="replace").strip()
        else:
            detail = str(raw_err or "").strip()
        raise GitError(detail or "Git 命令失败")
    return result.stdout


def project_id(path: Path) -> str:
    resolved = str(path.expanduser().resolve())
    return hashlib.sha256(resolved.casefold().encode("utf-8")).hexdigest()[:16]


def resolve_repository_root(value: str | Path) -> Path:
    """Resolve any directory inside a local Git working tree to its worktree root."""
    raw_path = Path(value).expanduser()
    if not raw_path.exists() or not raw_path.is_dir():
        raise ProjectError("invalid_path", f"仓库路径不存在或不是文件夹: {raw_path}")
    path = raw_path.resolve()
    try:
        inside = str(run_git(path, ["rev-parse", "--is-inside-work-tree"])).strip()
    except GitError as exc:
        raise ProjectError("not_git_repository", f"指定目录不是 Git 工作树: {path}") from exc
    if inside != "true":
        raise ProjectError("not_git_repository", f"指定目录不是 Git 工作树: {path}")
    try:
        top_level = str(run_git(path, ["rev-parse", "--show-toplevel"])).strip()
    except GitError as exc:
        raise ProjectError("not_git_repository", f"无法定位 Git 工作树根目录: {path}") from exc
    return Path(top_level).resolve()


def inspect_repository(value: str | Path) -> dict[str, Any]:
    """Validate a local Git working tree root and list its local/remote branches."""
    raw_path = Path(value).expanduser()
    if not raw_path.exists() or not raw_path.is_dir():
        raise ProjectError("invalid_path", "项目路径不存在或不是文件夹")
    path = raw_path.resolve()
    try:
        inside = str(run_git(path, ["rev-parse", "--is-inside-work-tree"])).strip()
    except GitError as exc:
        raise ProjectError("not_git_repository", "指定目录不是 Git 工作树") from exc
    if inside != "true":
        raise ProjectError("not_git_repository", "指定目录不是 Git 工作树")
    try:
        top_level = Path(str(run_git(path, ["rev-parse", "--show-toplevel"])).strip()).resolve()
    except GitError as exc:
        raise ProjectError("not_git_repository", "指定目录不是 Git 工作树") from exc
    if top_level != path:
        raise ProjectError("not_git_repository", "请提供 Git 工作树根目录")

    try:
        branches_output = str(
            run_git(
                path,
                [
                    "for-each-ref",
                    "--format=%(refname:short)%09%(refname)%09%(objectname)%09%(subject)%09%(committerdate:iso-strict)",
                    "refs/heads",
                    "refs/remotes",
                ],
            )
        ).strip()
    except GitError as exc:
        raise ProjectError("git_error", str(exc)) from exc

    branches: list[dict[str, str]] = []
    seen: set[str] = set()
    for line in branches_output.splitlines():
        fields = line.split("\t", 4)
        if len(fields) < 5:
            continue
        ref, full_ref, sha, subject, committed_at = fields
        if ref.endswith("/HEAD") or ref in seen:
            continue
        seen.add(ref)
        branches.append({
            "ref": ref,
            "kind": "local" if full_ref.startswith("refs/heads/") else "remote",
            "sha": sha,
            "short_sha": sha[:7],
            "subject": subject,
            "committed_at": committed_at,
        })
    branches.sort(key=lambda item: (item["kind"] != "local", item["ref"].casefold()))
    if not branches:
        raise ProjectError("no_branches", "仓库没有可分析的本地或远程跟踪分支")

    try:
        symbolic_default = str(
            run_git(path, ["symbolic-ref", "--quiet", "--short", "refs/remotes/origin/HEAD"])
        ).strip()
    except GitError:
        symbolic_default = ""
    default_branch = symbolic_default if any(item["ref"] == symbolic_default for item in branches) else ""
    if not default_branch:
        default_branch = next(
            (name for name in ("main", "master") if any(item["ref"] == name for item in branches)),
            "",
        )
    if not default_branch:
        try:
            current = str(run_git(path, ["branch", "--show-current"])).strip()
        except GitError:
            current = ""
        default_branch = current if any(item["ref"] == current for item in branches) else branches[0]["ref"]

    try:
        current_head = str(run_git(path, ["rev-parse", "HEAD"])).strip()
        current_branch = str(run_git(path, ["branch", "--show-current"])).strip()
    except GitError:
        current_head = ""
        current_branch = ""
    if not current_branch and current_head:
        current_branch = next(
            (item["ref"] for item in branches if item["sha"] == current_head and item["kind"] == "local"),
            "",
        )

    return {
        "project_id": project_id(path),
        "name": path.name,
        "path": str(path),
        "default_branch": default_branch,
        "current_head": current_head,
        "current_branch": current_branch,
        "branches": branches,
    }


def resolve_commit(repo: Path, ref: str) -> str:
    """Resolve a branch/tag/SHA ref to its 40-char commit SHA."""
    value = ref.strip()
    if not value or value.startswith("-"):
        raise ProjectError("invalid_ref", "分支 ref 不能为空")
    try:
        sha = str(run_git(repo, ["rev-parse", "--verify", f"{value}^{{commit}}"])).strip()
    except GitError as exc:
        raise ProjectError("ref_not_found", f"找不到分支或提交: {value}") from exc
    return sha


def verify_commit(repo: Path, sha: str) -> None:
    if not SHA_RE.fullmatch(sha):
        raise GitError(f"提交 SHA 格式无效: {sha!r}")
    run_git(repo, ["cat-file", "-e", f"{sha}^{{commit}}"])


def resolve_merge_base(repo: Path, base_sha: str, head_sha: str) -> str:
    merge_base = str(run_git(repo, ["merge-base", base_sha, head_sha])).strip()
    if not SHA_RE.fullmatch(merge_base):
        raise GitError("无法解析 base/head 的 merge-base")
    return merge_base


def read_diff_text(repo: Path, base_sha: str, head_sha: str) -> str:
    output = run_git(
        repo,
        [
            "-c",
            "core.quotepath=false",
            "diff",
            "--no-ext-diff",
            "--no-textconv",
            "--no-color",
            "--find-renames",
            "--find-copies",
            "-U0",
            f"{base_sha}...{head_sha}",
        ],
    )
    return str(output)


def _decode_path(value: bytes) -> str:
    return value.decode("utf-8", errors="replace").replace("\\", "/")


def read_name_status(repo: Path, base_sha: str, head_sha: str) -> list[dict[str, str | None]]:
    raw = run_git(
        repo,
        [
            "-c",
            "core.quotepath=false",
            "diff",
            "--no-ext-diff",
            "--no-textconv",
            "--find-renames",
            "--find-copies",
            "--name-status",
            "-z",
            f"{base_sha}...{head_sha}",
        ],
        text=False,
    )
    parts = bytes(raw).split(b"\0")
    items: list[dict[str, str | None]] = []
    index = 0
    while index < len(parts):
        token = parts[index]
        index += 1
        if not token:
            continue
        decoded = _decode_path(token)
        if "\t" in decoded:
            status, path = decoded.split("\t", 1)
        else:
            status = decoded
            if index >= len(parts):
                raise GitError("Git name-status 输出不完整")
            path = _decode_path(parts[index])
            index += 1
        kind = status[:1]
        if kind in {"R", "C"}:
            if index >= len(parts):
                raise GitError("Git 重命名状态缺少旧路径")
            old_path = path
            new_path = _decode_path(parts[index])
            index += 1
            items.append({
                "status": "renamed" if kind == "R" else "copied",
                "old_path": old_path,
                "new_path": new_path,
            })
        else:
            items.append({
                "status": {
                    "A": "added",
                    "D": "deleted",
                    "M": "modified",
                    "T": "type_changed",
                    "U": "unmerged",
                }.get(kind, "modified"),
                "old_path": path if kind != "A" else None,
                "new_path": path if kind != "D" else None,
            })
    return items


def read_source_at_commit(repo: Path, sha: str, path: str) -> str:
    raw = run_git(repo, ["show", f"{sha}:{path}"], text=False)
    return bytes(raw).decode("utf-8", errors="replace")


class LocalGitProvider:
    """Adapter binding a local Git repository path to domain DiffProvider and SourceLoader ports."""

    def __init__(self, repo_path: Path) -> None:
        self.repo_path = repo_path.expanduser().resolve()

    def verify_commit(self, sha: str) -> None:
        verify_commit(self.repo_path, sha)

    def resolve_merge_base(self, base_sha: str, head_sha: str) -> str:
        return resolve_merge_base(self.repo_path, base_sha, head_sha)

    def read_name_status(self, base_sha: str, head_sha: str) -> list[dict[str, str | None]]:
        return read_name_status(self.repo_path, base_sha, head_sha)

    def read_diff_text(self, base_sha: str, head_sha: str) -> str:
        return read_diff_text(self.repo_path, base_sha, head_sha)

    def read_source(self, sha: str, rel_path: str) -> str:
        return read_source_at_commit(self.repo_path, sha, rel_path)
