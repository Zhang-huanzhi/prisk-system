"""Pydantic v2 request and response schemas for the Prisk FastAPI layer."""

from __future__ import annotations

from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field


class ThresholdsModel(BaseModel):
    medium: int = Field(..., ge=0, le=99)
    high: int = Field(..., ge=1, le=100)


class AuditConfigRequest(BaseModel):
    """Runtime audit configuration override payload."""

    model_config = ConfigDict(extra="ignore")

    preset: str | None = None
    enabled_rules: list[str] | None = None
    rule_weights: dict[str, int] | None = None
    thresholds: ThresholdsModel | None = None
    rule_thresholds: dict[str, dict[str, Any]] | None = None

    def to_domain_dict(self) -> dict[str, Any]:
        return self.model_dump(exclude_none=True)


class ProjectLoadRequest(BaseModel):
    path: str = Field(..., min_length=1, description="本地 Git 仓库工作树根目录绝对路径")


class BranchAnalysisRequest(BaseModel):
    project_id: str = Field(..., min_length=1)
    base_ref: str = Field(..., min_length=1)
    head_ref: str = Field(..., min_length=1)
    config: AuditConfigRequest | None = None
    refresh: bool = False


class SampleAnalyzeRequest(BaseModel):
    config: AuditConfigRequest | None = None


class ReportExportRequest(BaseModel):
    format: Literal["md", "json"] = "md"
    report: dict[str, Any]
