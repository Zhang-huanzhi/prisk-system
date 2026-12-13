"""Curated multi-repo DRF sample dataset routes under /api/v1/samples."""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Depends, Query

from ..dependencies import AppState, get_app_state
from ..errors import ApiException, error_responses
from ..schemas import SampleAnalyzeRequest, SampleDatasetResponse, SampleReportResponse


router = APIRouter(prefix="/samples", tags=["samples"])


def _require_samples(state: AppState) -> Any:
    if state.sample_bundle is None:
        raise ApiException(
            status_code=503,
            code="samples_unavailable",
            message="未加载冻结样本包",
        )
    return state.sample_bundle


@router.get(
    "",
    summary="列出随仓多仓精选 DRF 体验样本集",
    response_model=SampleDatasetResponse,
    responses=error_responses(400, 500, 503),
)
def list_samples(
    preset: str | None = Query(default=None, description="可选评分预设名"),
    state: AppState = Depends(get_app_state),
) -> dict[str, Any]:
    bundle = _require_samples(state)
    config = {"preset": preset} if preset else None
    return bundle.dataset(config)


@router.get(
    "/{pr_number}",
    summary="获取单个冻结样本 PR 的完整审计报告",
    response_model=SampleReportResponse,
    responses=error_responses(400, 404, 422, 500, 503),
)
def get_sample(
    pr_number: int,
    preset: str | None = Query(default=None, description="可选评分预设名"),
    state: AppState = Depends(get_app_state),
) -> dict[str, Any]:
    bundle = _require_samples(state)
    config = {"preset": preset} if preset else None
    return bundle.analyze(pr_number, config)


@router.post(
    "/{pr_number}/analyze",
    summary="按自定义运行时策略重算单个冻结样本 PR",
    response_model=SampleReportResponse,
    responses=error_responses(400, 404, 422, 500, 503),
)
def analyze_sample(
    pr_number: int,
    body: SampleAnalyzeRequest,
    state: AppState = Depends(get_app_state),
) -> dict[str, Any]:
    bundle = _require_samples(state)
    cfg = body.config.to_domain_dict() if body.config else None
    return bundle.analyze(pr_number, cfg)
