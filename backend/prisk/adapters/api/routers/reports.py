"""Unified backend report export route under /api/v1/reports."""

from __future__ import annotations

from fastapi import APIRouter
from fastapi.responses import PlainTextResponse

from ....domain.scoring import render_json_report, render_markdown_report
from ..errors import error_responses
from ..schemas import ReportExportRequest


router = APIRouter(prefix="/reports", tags=["reports"])


@router.post(
    "/export",
    summary="渲染并导出带固化配置快照的 Markdown 或 JSON 审计报告",
    response_class=PlainTextResponse,
    responses={
        200: {
            "description": "渲染完成的 Markdown 或 JSON 文本",
            "content": {
                "text/markdown; charset=utf-8": {},
                "application/json; charset=utf-8": {},
            },
        },
        **error_responses(400, 422, 500),
    },
)
def export_report(body: ReportExportRequest) -> PlainTextResponse:
    if body.format == "json":
        content = render_json_report(body.report)
        media_type = "application/json; charset=utf-8"
    else:
        content = render_markdown_report(body.report)
        media_type = "text/markdown; charset=utf-8"
    return PlainTextResponse(content=content, media_type=media_type)
