"""Unified backend report export route (Markdown and JSON with sealed config snapshot)."""

from __future__ import annotations

from fastapi import APIRouter
from fastapi.responses import PlainTextResponse

from ....domain.scoring import render_json_report, render_markdown_report
from ..schemas import ReportExportRequest


router = APIRouter(prefix="/api/reports", tags=["reports"])


@router.post("/export")
def export_report(body: ReportExportRequest) -> PlainTextResponse:
    if body.format == "json":
        content = render_json_report(body.report)
        media_type = "application/json; charset=utf-8"
    else:
        content = render_markdown_report(body.report)
        media_type = "text/markdown; charset=utf-8"
    return PlainTextResponse(content=content, media_type=media_type)
