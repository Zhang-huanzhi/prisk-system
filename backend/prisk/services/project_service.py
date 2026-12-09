"""In-memory registry for local Git projects backed by the read-only Git adapter."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from ..adapters.git_client import ProjectError, inspect_repository, project_id


inspect_project = inspect_repository


class ProjectRegistry:
    """Track loaded local Git repositories for branch analysis sessions."""

    def __init__(self) -> None:
        self._projects: dict[str, dict[str, Any]] = {}

    def load(self, path: str | Path) -> dict[str, Any]:
        project = inspect_repository(path)
        self._projects[project["project_id"]] = project
        return project

    def get(self, key: str) -> dict[str, Any]:
        project = self._projects.get(key)
        if project is None:
            raise ProjectError("project_not_loaded", "项目未加载或服务已重启，请重新加载项目")
        return project

    def refresh(self, key: str) -> dict[str, Any]:
        project = self.get(key)
        return self.load(project["path"])


__all__ = ["ProjectError", "ProjectRegistry", "inspect_project", "project_id"]
