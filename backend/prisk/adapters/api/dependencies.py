"""FastAPI dependency container for Prisk application state."""

from __future__ import annotations

from dataclasses import dataclass

from fastapi import Request

from ...services.analysis_cache import AnalysisSnapshotCache, get_analysis_cache
from ...services.project_service import ProjectRegistry
from ...services.sample_service import SampleBundleData


@dataclass
class AppState:
    sample_bundle: SampleBundleData | None
    project_registry: ProjectRegistry
    cache: AnalysisSnapshotCache


def build_app_state(
    *,
    sample_bundle: SampleBundleData | None = None,
    project_registry: ProjectRegistry | None = None,
    cache: AnalysisSnapshotCache | None = None,
) -> AppState:
    return AppState(
        sample_bundle=sample_bundle,
        project_registry=project_registry or ProjectRegistry(),
        cache=cache or get_analysis_cache(),
    )


def get_app_state(request: Request) -> AppState:
    return request.app.state.prisk
