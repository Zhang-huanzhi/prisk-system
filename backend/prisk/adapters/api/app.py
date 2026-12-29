"""FastAPI application factory with /api/v1 routing, unified error envelope, and OpenAPI docs."""

from __future__ import annotations

import os
from pathlib import Path
from typing import Any

from fastapi import APIRouter, FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

from ...adapters.git_client import ProjectError
from ...paths import default_samples_path
from ...services.analysis_cache import AnalysisSnapshotCache
from ...services.project_service import ProjectRegistry
from ...services.sample_service import SampleBundleData
from .dependencies import build_app_state
from .errors import ApiException, error_json_response, map_starlette_http_exception
from .routers import analysis, config, projects, reports, samples, system


API_V1_PREFIX = "/api/v1"
APP_VERSION = "2.2.0"

OPENAPI_TAGS: list[dict[str, str]] = [
    {"name": "system", "description": "服务健康检查与三级快照缓存管理"},
    {"name": "config", "description": "4 套场景预设与 57 条活跃研究规则（8 个规则包）单一事实源目录"},
    {"name": "samples", "description": "随仓 48 条双栈精选体验样本（Django / DRF + FastAPI）与实时重算"},
    {"name": "projects", "description": "本地 Git 工作树只读登记与分支枚举"},
    {"name": "analysis", "description": "本地 Git 分支三点 Diff 结构化审计与局部重跑"},
    {"name": "reports", "description": "带固化配置快照的 Markdown / JSON 报告导出"},
]


def _format_validation_details(exc: RequestValidationError) -> tuple[str, list[dict[str, Any]]]:
    details: list[dict[str, Any]] = []
    for err in exc.errors():
        loc = ".".join(str(part) for part in err.get("loc", []))
        msg = str(err.get("msg") or "请求参数校验失败")
        err_type = str(err.get("type") or "value_error")
        details.append({"loc": loc or None, "message": msg, "type": err_type})
    if details:
        first = details[0]
        summary = f"{first['loc']}: {first['message']}" if first.get("loc") else first["message"]
    else:
        summary = "请求参数校验失败"
    return summary, details


def create_app(
    *,
    sample_bundle: SampleBundleData | None = None,
    project_registry: ProjectRegistry | None = None,
    cache: AnalysisSnapshotCache | None = None,
) -> FastAPI:
    app = FastAPI(
        title="Prisk-System API",
        version=APP_VERSION,
        description=(
            "本地 Git 分支结构化变更审计与风险复核优先级评估 API"
            "（/api/v1 标准边界 · 57 条活跃研究规则 · 8 个规则包 · 4 套场景预设 · 统一错误契约）"
        ),
        openapi_tags=OPENAPI_TAGS,
    )
    app.state.prisk = build_app_state(
        sample_bundle=sample_bundle,
        project_registry=project_registry,
        cache=cache,
    )

    @app.exception_handler(ApiException)
    async def handle_api_exception(_request: Request, exc: ApiException) -> JSONResponse:
        return error_json_response(
            status_code=exc.status_code,
            code=exc.code,
            message=exc.message,
            details=exc.details,
        )

    @app.exception_handler(ProjectError)
    async def handle_project_error(_request: Request, exc: ProjectError) -> JSONResponse:
        status = 404 if exc.code in {"project_not_loaded", "ref_not_found"} else 400
        return error_json_response(
            status_code=status,
            code=exc.code,
            message=str(exc),
        )

    @app.exception_handler(KeyError)
    async def handle_key_error(_request: Request, exc: KeyError) -> JSONResponse:
        message = exc.args[0] if exc.args else str(exc)
        return error_json_response(
            status_code=404,
            code="not_found",
            message=str(message),
        )

    @app.exception_handler(ValueError)
    async def handle_value_error(_request: Request, exc: ValueError) -> JSONResponse:
        return error_json_response(
            status_code=400,
            code="invalid_request",
            message=str(exc),
        )

    @app.exception_handler(RequestValidationError)
    async def handle_validation_error(_request: Request, exc: RequestValidationError) -> JSONResponse:
        summary, details = _format_validation_details(exc)
        return error_json_response(
            status_code=422,
            code="validation_error",
            message=summary,
            details=details,
        )

    @app.exception_handler(StarletteHTTPException)
    async def handle_http_exception(_request: Request, exc: StarletteHTTPException) -> JSONResponse:
        return map_starlette_http_exception(exc)

    @app.exception_handler(Exception)
    async def handle_unexpected_error(_request: Request, _exc: Exception) -> JSONResponse:
        return error_json_response(
            status_code=500,
            code="internal_error",
            message="服务内部错误，请查看服务端日志",
        )

    v1_router = APIRouter(prefix=API_V1_PREFIX)
    v1_router.include_router(system.router)
    v1_router.include_router(config.router)
    v1_router.include_router(samples.router)
    v1_router.include_router(projects.router)
    v1_router.include_router(analysis.router)
    v1_router.include_router(reports.router)
    app.include_router(v1_router)

    return app


def create_default_app() -> FastAPI:
    """Zero-argument FastAPI factory for Uvicorn ``--factory`` / ``--reload`` workflows."""
    bundle: SampleBundleData | None = None
    disable_samples = os.environ.get("PRISK_DISABLE_SAMPLES", "").strip().lower() in {"1", "true", "yes"}
    if not disable_samples:
        configured = os.environ.get("PRISK_SAMPLES_PATH", "").strip()
        sample_path = Path(configured) if configured else default_samples_path()
        if sample_path.is_file():
            bundle = SampleBundleData(sample_path)
    return create_app(sample_bundle=bundle)
