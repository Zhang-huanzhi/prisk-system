"""System health and cache inspection routes."""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Depends

from ..dependencies import AppState, get_app_state


router = APIRouter(prefix="/api", tags=["system"])


@router.get("/health")
def health(state: AppState = Depends(get_app_state)) -> dict[str, Any]:
    return {
        "status": "ok",
        "version": "2.0.0",
        "samples_loaded": len(state.sample_bundle.pr_numbers()) if state.sample_bundle else 0,
    }


@router.get("/cache/stats")
def cache_stats(state: AppState = Depends(get_app_state)) -> dict[str, Any]:
    return {"status": "ok", "cache": state.cache.stats()}


@router.delete("/cache")
def clear_cache(state: AppState = Depends(get_app_state)) -> dict[str, Any]:
    state.cache.clear()
    return {"status": "ok", "cache": state.cache.stats()}
