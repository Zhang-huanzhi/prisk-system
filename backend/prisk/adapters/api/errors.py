"""Unified FastAPI error model, domain-to-HTTP exception mapping, and OpenAPI response definitions."""

from __future__ import annotations

from typing import Any

from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

from .schemas import ErrorResponse


_HTTP_STATUS_CODES: dict[int, str] = {
    400: "bad_request",
    401: "unauthorized",
    403: "forbidden",
    404: "not_found",
    405: "method_not_allowed",
    409: "conflict",
    422: "validation_error",
    500: "internal_error",
    503: "service_unavailable",
}


class ApiException(Exception):
    """Structured HTTP API exception mapped directly to the unified ErrorResponse envelope."""

    def __init__(
        self,
        status_code: int,
        code: str,
        message: str,
        *,
        details: list[dict[str, Any]] | None = None,
    ) -> None:
        super().__init__(message)
        self.status_code = status_code
        self.code = code
        self.message = message
        self.details = list(details) if details else []


def build_error_payload(
    *,
    code: str,
    message: str,
    status: int,
    details: list[dict[str, Any]] | None = None,
) -> dict[str, Any]:
    return {
        "error": {
            "code": code,
            "message": message,
            "status": status,
            "details": list(details) if details else [],
        }
    }


def error_json_response(
    *,
    status_code: int,
    code: str,
    message: str,
    details: list[dict[str, Any]] | None = None,
    headers: dict[str, str] | None = None,
) -> JSONResponse:
    return JSONResponse(
        status_code=status_code,
        content=build_error_payload(
            code=code,
            message=message,
            status=status_code,
            details=details,
        ),
        headers=headers,
    )


def map_starlette_http_exception(exc: StarletteHTTPException) -> JSONResponse:
    status_code = int(exc.status_code)
    default_code = _HTTP_STATUS_CODES.get(status_code, "http_error")
    detail = exc.detail
    details: list[dict[str, Any]] = []
    if isinstance(detail, dict):
        code = str(detail.get("code") or default_code)
        message = str(detail.get("message") or detail.get("detail") or "请求失败")
        raw_details = detail.get("details")
        if isinstance(raw_details, list):
            details = [item for item in raw_details if isinstance(item, dict)]
    else:
        code = default_code
        message = str(detail) if detail else "请求失败"
    headers = dict(exc.headers) if exc.headers else None
    return error_json_response(
        status_code=status_code,
        code=code,
        message=message,
        details=details,
        headers=headers,
    )


def error_responses(*status_codes: int) -> dict[int | str, dict[str, Any]]:
    """Build reusable FastAPI OpenAPI error response declarations."""
    descriptions: dict[int, str] = {
        400: "请求参数或仓库状态无效",
        404: "请求的项目、引用、样本或接口不存在",
        405: "不支持当前 HTTP 方法",
        422: "请求载荷 Pydantic 校验失败",
        500: "服务内部错误",
        503: "依赖资源不可用（例如未加载冻结样本包）",
    }
    return {
        code: {
            "model": ErrorResponse,
            "description": descriptions.get(code, "请求错误"),
        }
        for code in status_codes
    }
