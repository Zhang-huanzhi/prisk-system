"""Local Git project discovery and branch listing routes under /api/v1/projects."""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Depends

from ..dependencies import AppState, get_app_state
from ..errors import error_responses
from ..schemas import ProjectBranchesResponse, ProjectLoadRequest, ProjectLoadResponse


router = APIRouter(prefix="/projects", tags=["projects"])


@router.post(
    "/load",
    summary="只读校验本地 Git 工作树根目录并枚举分支",
    response_model=ProjectLoadResponse,
    responses=error_responses(400, 422, 500),
)
def load_project(
    body: ProjectLoadRequest,
    state: AppState = Depends(get_app_state),
) -> dict[str, Any]:
    project = state.project_registry.load(body.path)
    return {"status": "ok", "project": project, "errors": []}


@router.get(
    "/{project_id}/branches",
    summary="刷新已加载本地 Git 项目的分支清单",
    response_model=ProjectBranchesResponse,
    responses=error_responses(400, 404, 500),
)
def refresh_project_branches(
    project_id: str,
    state: AppState = Depends(get_app_state),
) -> dict[str, Any]:
    project = state.project_registry.refresh(project_id)
    return {"status": "ok", "project": project}
