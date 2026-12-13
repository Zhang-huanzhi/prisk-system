"""Configuration presets and canonical 36-rule catalog routes under /api/v1."""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter

from ....domain.rules import DOMAIN_LABELS, enriched_rule_catalog
from ....domain.scoring import DEFAULT_PRESET, PRESETS, list_presets
from ..errors import error_responses
from ..schemas import PresetsResponse, RuleCatalogResponse


router = APIRouter(tags=["config"])


@router.get(
    "/config/presets",
    summary="获取 4 套 DRF 场景评分预设",
    response_model=PresetsResponse,
    responses=error_responses(500),
)
def get_presets() -> dict[str, Any]:
    return {
        "status": "ok",
        "default_preset": DEFAULT_PRESET,
        "presets": list_presets(),
    }


@router.get(
    "/rules/catalog",
    summary="获取 36 条活跃研究规则单一事实源目录",
    response_model=RuleCatalogResponse,
    responses=error_responses(500),
)
def get_rule_catalog() -> dict[str, Any]:
    default_cfg = PRESETS[DEFAULT_PRESET]
    rules = enriched_rule_catalog(
        default_weights=default_cfg["rule_weights"],
        default_enabled=set(default_cfg["enabled_rules"]),
    )
    return {
        "status": "ok",
        "count": len(rules),
        "domains": DOMAIN_LABELS,
        "rules": rules,
    }
