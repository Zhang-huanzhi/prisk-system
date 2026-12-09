"""Pure domain port protocols and exceptions (zero dependency on adapters/services)."""

from __future__ import annotations

from typing import Protocol, runtime_checkable


class SourceAccessError(RuntimeError):
    """Raised when an external VCS or source provider fails to supply diff or source text."""


@runtime_checkable
class SourceLoader(Protocol):
    """Read raw source text at a given commit SHA and repository-relative path."""

    def __call__(self, sha: str, rel_path: str) -> str: ...


@runtime_checkable
class DiffProvider(Protocol):
    """Read-only commit and three-dot diff provider port consumed by the diff domain."""

    def verify_commit(self, sha: str) -> None: ...

    def resolve_merge_base(self, base_sha: str, head_sha: str) -> str: ...

    def read_name_status(self, base_sha: str, head_sha: str) -> list[dict[str, str | None]]: ...

    def read_diff_text(self, base_sha: str, head_sha: str) -> str: ...
