"""FastAPI application factory with structured error mapping and OpenAPI docs."""

from __future__ import annotations

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse

from ...adapters.git_client import ProjectError
from ...services.analysis_cache import AnalysisSnapshotCache
from ...services.project_service import ProjectRegistry
from ...services.sample_service import SampleBundleData
from .dependencies import build_app_state
from .routers import analysis, config, projects, reports, samples, system


def create_app(
    *,
    sample_bundle: SampleBundleData | None = None,
    project_registry: ProjectRegistry | None = None,
    cache: AnalysisSnapshotCache | None = None,
) -> FastAPI:
    app = FastAPI(
        title="Prisk-System API",
        version="2.0.0",
        description="本地 Git 分支结构化变更审计与风险复核优先级评估 API（24 条研究规则 · 4 套校准预设）",
    )
    app.state.prisk = build_app_state(
        sample_bundle=sample_bundle,
        project_registry=project_registry,
        cache=cache,
    )

    @app.exception_handler(ProjectError)
    async def handle_project_error(_request: Request, exc: ProjectError) -> JSONResponse:
        status = 404 if exc.code in {"project_not_loaded", "ref_not_found"} else 400
        return JSONResponse(
            status_code=status,
            content={"error": {"code": exc.code, "message": str(exc)}},
        )

    @app.exception_handler(KeyError)
    async def handle_key_error(_request: Request, exc: KeyError) -> JSONResponse:
        message = exc.args[0] if exc.args else str(exc)
        return JSONResponse(
            status_code=404,
            content={"error": {"code": "not_found", "message": str(message)}},
        )

    @app.exception_handler(ValueError)
    async def handle_value_error(_request: Request, exc: ValueError) -> JSONResponse:
        return JSONResponse(
            status_code=400,
            content={"error": {"code": "invalid_request", "message": str(exc)}},
        )

    @app.exception_handler(RequestValidationError)
    async def handle_validation_error(_request: Request, exc: RequestValidationError) -> JSONResponse:
        first = exc.errors()[0] if exc.errors() else {}
        loc = ".".join(str(part) for part in first.get("loc", []))
        msg = first.get("msg", "请求参数校验失败")
        return JSONResponse(
            status_code=422,
            content={"error": {"code": "validation_error", "message": f"{loc}: {msg}" if loc else msg}},
        )

    app.include_router(system.router)
    app.include_router(config.router)
    app.include_router(samples.router)
    app.include_router(projects.router)
    app.include_router(analysis.router)
    app.include_router(reports.router)

    return app
