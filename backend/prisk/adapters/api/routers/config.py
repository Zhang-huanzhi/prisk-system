"""Configuration presets and canonical multi-pack rule catalog routes under /api/v1."""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter

from ....domain.rules import (
    BREAKING_IMPACT_LABELS,
    DEFAULT_PACK_REGISTRY,
    DEFAULT_RULE_REGISTRY,
    DOMAIN_LABELS,
    QUALITY_ATTR_LABELS,
    enriched_rule_catalog,
    enriched_rule_detail,
)
from ....domain.scoring import DEFAULT_PRESET, PRESETS, list_presets
from ..errors import ApiException, error_responses
from ..schemas import PresetsResponse, RuleCatalogResponse, RuleDetailResponse


router = APIRouter(tags=["config"])


def _pack_summaries() -> list[dict[str, Any]]:
    summaries: list[dict[str, Any]] = []
    for manifest in DEFAULT_PACK_REGISTRY.manifests():
        gk_count = sum(
            1
            for binding in manifest.bindings
            if (spec := DEFAULT_RULE_REGISTRY.spec(binding.rule_id)) is not None and spec.gatekeeper
        )
        summaries.append({
            "pack_id": manifest.pack_id,
            "display_name": manifest.display_name,
            "description": manifest.description,
            "always_on": manifest.always_on,
            "requires": list(manifest.requires),
            "pypi_packages": list(manifest.pypi_packages),
            "rule_count": len(manifest.bindings),
            "gatekeeper_count": gk_count,
        })
    return summaries


@router.get(
    "/config/presets",
    summary="获取 4 套声明式场景评分预设",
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
    summary="获取全量活跃规则卡片、规则包清单与三轴分类元数据目录",
    response_model=RuleCatalogResponse,
    responses=error_responses(500),
)
def get_rule_catalog() -> dict[str, Any]:
    default_cfg = PRESETS[DEFAULT_PRESET]
    rules = enriched_rule_catalog(
        default_weights=default_cfg["rule_weights"],
        default_enabled=set(default_cfg["enabled_rules"]),
        presets=PRESETS,
    )
    return {
        "status": "ok",
        "count": len(rules),
        "domains": DOMAIN_LABELS,
        "packs": _pack_summaries(),
        "quality_attrs": QUALITY_ATTR_LABELS,
        "breaking_impacts": BREAKING_IMPACT_LABELS,
        "rules": rules,
    }


@router.get(
    "/rules/{rule_id}",
    summary="获取单条活跃研究规则的完整规则卡片元数据",
    response_model=RuleDetailResponse,
    responses=error_responses(404, 500),
)
def get_rule_detail(rule_id: str) -> dict[str, Any]:
    default_cfg = PRESETS[DEFAULT_PRESET]
    rule = enriched_rule_detail(
        rule_id,
        default_weights=default_cfg["rule_weights"],
        default_enabled=set(default_cfg["enabled_rules"]),
        presets=PRESETS,
    )
    if rule is None:
        raise ApiException(
            status_code=404,
            code="rule_not_found",
            message=f"未找到活跃规则: {rule_id}",
        )
    return {
        "status": "ok",
        "rule": rule,
    }
