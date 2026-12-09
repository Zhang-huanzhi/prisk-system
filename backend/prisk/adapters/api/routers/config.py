"""Configuration presets and canonical 24-rule catalog routes."""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter

from ....domain.rules import DOMAIN_LABELS, enriched_rule_catalog
from ....domain.scoring import DEFAULT_PRESET, PRESETS, list_presets


router = APIRouter(prefix="/api", tags=["config"])


@router.get("/config/presets")
def get_presets() -> dict[str, Any]:
    return {
        "status": "ok",
        "default_preset": DEFAULT_PRESET,
        "presets": list_presets(),
    }


@router.get("/rules/catalog")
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
