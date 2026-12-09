"""Local Git project discovery and branch listing routes."""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Depends

from ..dependencies import AppState, get_app_state
from ..schemas import ProjectLoadRequest


router = APIRouter(prefix="/api/projects", tags=["projects"])


@router.post("/load")
def load_project(
    body: ProjectLoadRequest,
    state: AppState = Depends(get_app_state),
) -> dict[str, Any]:
    project = state.project_registry.load(body.path)
    return {"status": "ok", "project": project, "errors": []}


@router.get("/{project_id}/branches")
def refresh_project_branches(
    project_id: str,
    state: AppState = Depends(get_app_state),
) -> dict[str, Any]:
    project = state.project_registry.refresh(project_id)
    return {"status": "ok", "project": project}
