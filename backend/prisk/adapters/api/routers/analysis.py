"""Local Git branch analysis routes."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from fastapi import APIRouter, Depends

from ....services.analysis_service import analyze_branches
from ..dependencies import AppState, get_app_state
from ..schemas import BranchAnalysisRequest


router = APIRouter(prefix="/api/analysis", tags=["analysis"])


@router.post("/branches")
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
