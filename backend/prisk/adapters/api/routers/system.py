"""System health and cache inspection routes under /api/v1."""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Depends, Request

from ..dependencies import AppState, get_app_state
from ..errors import error_responses
from ..schemas import CacheStatsResponse, HealthResponse


router = APIRouter(tags=["system"])


@router.get(
    "/health",
    summary="检查服务健康状态与样本包加载情况",
    response_model=HealthResponse,
    responses=error_responses(500),
)
def health(request: Request, state: AppState = Depends(get_app_state)) -> dict[str, Any]:
    return {
        "status": "ok",
        "version": request.app.version,
        "api_version": "v1",
        "samples_loaded": len(state.sample_bundle.pr_numbers()) if state.sample_bundle else 0,
    }


@router.get(
    "/cache/stats",
    summary="查看三级分析快照缓存统计",
    response_model=CacheStatsResponse,
    responses=error_responses(500),
)
def cache_stats(state: AppState = Depends(get_app_state)) -> dict[str, Any]:
    return {"status": "ok", "cache": state.cache.stats()}


@router.delete(
    "/cache",
    summary="清空三级分析快照缓存",
    response_model=CacheStatsResponse,
    responses=error_responses(500),
)
def clear_cache(state: AppState = Depends(get_app_state)) -> dict[str, Any]:
    state.cache.clear()
    return {"status": "ok", "cache": state.cache.stats()}
