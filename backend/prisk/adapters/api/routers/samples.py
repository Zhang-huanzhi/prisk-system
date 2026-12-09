"""Frozen 48-PR NetBox sample dataset routes."""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Depends, HTTPException, Query

from ..dependencies import AppState, get_app_state
from ..schemas import SampleAnalyzeRequest


router = APIRouter(prefix="/api/samples", tags=["samples"])


def _require_samples(state: AppState) -> Any:
    if state.sample_bundle is None:
        raise HTTPException(
            status_code=503,
            detail={"code": "samples_unavailable", "message": "未加载冻结样本包"},
        )
    return state.sample_bundle


@router.get("")
def list_samples(
    preset: str | None = Query(default=None, description="可选评分预设名"),
    state: AppState = Depends(get_app_state),
) -> dict[str, Any]:
    bundle = _require_samples(state)
    config = {"preset": preset} if preset else None
    return bundle.dataset(config)


@router.get("/{pr_number}")
def get_sample(
    pr_number: int,
    preset: str | None = Query(default=None, description="可选评分预设名"),
    state: AppState = Depends(get_app_state),
) -> dict[str, Any]:
    bundle = _require_samples(state)
    config = {"preset": preset} if preset else None
    return bundle.analyze(pr_number, config)


@router.post("/{pr_number}/analyze")
def analyze_sample(
    pr_number: int,
    body: SampleAnalyzeRequest,
    state: AppState = Depends(get_app_state),
) -> dict[str, Any]:
    bundle = _require_samples(state)
    cfg = body.config.to_domain_dict() if body.config else None
    return bundle.analyze(pr_number, cfg)
