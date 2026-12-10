"""Local Git branch analysis routes under /api/v1/analysis."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from fastapi import APIRouter, Depends

from ....services.analysis_service import analyze_branches
from ..dependencies import AppState, get_app_state
from ..errors import error_responses
from ..schemas import BranchAnalysisRequest, BranchReportResponse


router = APIRouter(prefix="/analysis", tags=["analysis"])


@router.post(
    "/branches",
    summary="对本地 Git 仓库的 base...head 已提交快照执行三态结构审计",
    response_model=BranchReportResponse,
    responses=error_responses(400, 404, 422, 500),
)
def run_branch_analysis(
    body: BranchAnalysisRequest,
    state: AppState = Depends(get_app_state),
) -> dict[str, Any]:
    project = state.project_registry.get(body.project_id)
    cfg = body.config.to_domain_dict() if body.config else None
    return analyze_branches(
        Path(project["path"]),
        body.base_ref,
        body.head_ref,
        project=project,
        config=cfg,
        refresh=body.refresh,
        cache=state.cache,
    )
