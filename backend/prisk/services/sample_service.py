"""Interactive frozen sample bundle service for v1.4 NetBox PR evaluation in Web UI."""

from __future__ import annotations

import gzip
import json
from collections import Counter
from pathlib import Path
from typing import Any

from ..domain.config import (
    PRESET_BALANCED,
    PRESETS,
    build_config_snapshot,
    normalize_audit_config,
)
from ..domain.evaluation import collaboration_points, summed_rule_points
from ..domain.gatekeeper import apply_gatekeeper_lift
from ..domain.rules import RULE_CATALOG, evaluate_rules, rule_domain
from .demo_service import RULE_SCOPES

_THRESHOLD_SENSITIVE_RULES = frozenset({
    "code.deep_control_flow",
    "code.hardcoded_secret",
})
_DEFAULT_DEEP_CONTROL_MAX_DEPTH = 4
_DEFAULT_HARDCODED_SECRET_MIN_LEN = 8
_LEVEL_RANK = {"high": 0, "medium": 1, "low": 2}


def _load_bundle_records(bundle_path: Path) -> list[dict[str, Any]]:
    opener = gzip.open if bundle_path.suffix == ".gz" else Path.open
    with opener(bundle_path, "rt", encoding="utf-8") as handle:
        return [json.loads(line) for line in handle if line.strip()]


class SampleBundleData:
    """Serve real frozen v1.4 NetBox PRs with full diffs, three-state outcomes, and live rescoring."""

    def __init__(self, bundle_path: Path, *, default_preset: str = PRESET_BALANCED) -> None:
        self.bundle_path = bundle_path
        self.default_preset = default_preset
        raw_records = _load_bundle_records(bundle_path)
        self.records: dict[int, dict[str, Any]] = {
            int(item["pr_number"]): item
            for item in raw_records
            if isinstance(item, dict) and isinstance(item.get("pr_number"), int)
        }

    def pr_numbers(self) -> list[int]:
        return sorted(self.records)

    def _resolve_config(self, config: dict[str, Any] | None) -> tuple[dict[str, Any], dict[str, Any]]:
        effective_input = config if config is not None else {"preset": self.default_preset}
        config_value = normalize_audit_config(effective_input, default_preset=self.default_preset)
        config_snapshot = build_config_snapshot(effective_input, default_preset=self.default_preset)
        return config_value, config_snapshot

    def _needs_threshold_rerun(self, config_value: dict[str, Any]) -> bool:
        rule_thresholds = config_value.get("rule_thresholds") or {}
        cf_depth = (rule_thresholds.get("code.deep_control_flow") or {}).get("max_depth", _DEFAULT_DEEP_CONTROL_MAX_DEPTH)
        sec_len = (rule_thresholds.get("code.hardcoded_secret") or {}).get("min_length", _DEFAULT_HARDCODED_SECRET_MIN_LEN)
        return cf_depth != _DEFAULT_DEEP_CONTROL_MAX_DEPTH or sec_len != _DEFAULT_HARDCODED_SECRET_MIN_LEN

    def _resolve_findings_and_outcomes(
        self,
        record: dict[str, Any],
        config_value: dict[str, Any],
    ) -> tuple[list[dict[str, Any]], list[dict[str, Any]], str, bool]:
        all_findings = list(record.get("all_findings") or record.get("findings") or [])
        all_outcomes = list(record.get("all_rule_outcomes") or record.get("rule_outcomes") or [])

        threshold_stage04 = record.get("threshold_stage04")
        if self._needs_threshold_rerun(config_value) and isinstance(threshold_stage04, dict):
            rerun_cfg = {
                **config_value,
                "enabled_rules": sorted(_THRESHOLD_SENSITIVE_RULES),
            }
            rerun_res = evaluate_rules(threshold_stage04, rerun_cfg)
            fresh_findings = [
                f for f in rerun_res.get("findings", [])
                if isinstance(f, dict) and f.get("rule_id") in _THRESHOLD_SENSITIVE_RULES
            ]
            fresh_outcomes_by_id = {
                str(o["rule_id"]): o
                for o in rerun_res.get("rule_outcomes", [])
                if isinstance(o, dict) and o.get("rule_id") in _THRESHOLD_SENSITIVE_RULES
            }
            merged_findings = [
                f for f in all_findings
                if isinstance(f, dict) and f.get("rule_id") not in _THRESHOLD_SENSITIVE_RULES
            ] + fresh_findings
            merged_outcomes = [
                fresh_outcomes_by_id.get(str(o.get("rule_id")), o)
                for o in all_outcomes
                if isinstance(o, dict)
            ]
            return merged_findings, merged_outcomes, "stage05_rules_rerun", False

        return all_findings, all_outcomes, "stage07_rescore_only", True

    def analyze(
        self,
        pr_number: int,
        config: dict[str, Any] | None = None,
        *,
        include_diff: bool = True,
    ) -> dict[str, Any]:
        record = self.records.get(pr_number)
        if record is None:
            raise KeyError(f"PR #{pr_number} 不存在")

        config_value, config_snapshot = self._resolve_config(config)
        all_findings, all_outcomes, rerun_tier, rules_reused = self._resolve_findings_and_outcomes(
            record, config_value
        )

        enabled = set(config_value["enabled_rules"])
        selected = [
            finding for finding in all_findings
            if isinstance(finding, dict) and finding.get("rule_id") in enabled
        ]
        found_rule_ids = {str(finding["rule_id"]) for finding in selected if finding.get("rule_id")}
        max_points = summed_rule_points(enabled, config_value["rule_weights"])
        earned = summed_rule_points(found_rule_ids, config_value["rule_weights"])
        summary = dict(record.get("summary") or {})
        collaboration = bool(summary.get("test_collaboration_gap") or summary.get("test_collaboration"))
        collab_max, collab_earned = collaboration_points(config_value, collaboration)
        max_points += collab_max
        earned += collab_earned

        score = round(100 * earned / max_points) if max_points else 0
        thresholds = config_value["thresholds"]
        level = "high" if score >= thresholds["high"] else "medium" if score >= thresholds["medium"] else "low"
        level, gatekeeper_basis = apply_gatekeeper_lift(
            risk_level=level,
            findings=selected,
            stage_record={},
        )

        rule_outcomes = [
            item for item in all_outcomes
            if isinstance(item, dict) and item.get("rule_id") in enabled
        ]
        domains = sorted({rule_domain(str(item["rule_id"])) for item in selected if item.get("rule_id")})

        raw_files = record.get("files") or []
        files_out = [
            {
                "path": item.get("path"),
                "old_path": item.get("old_path"),
                "new_path": item.get("new_path"),
                "status": item.get("status"),
                "role": item.get("role"),
                "is_python": bool(item.get("is_python", False)),
                "additions": int(item.get("additions") or 0),
                "deletions": int(item.get("deletions") or 0),
                "binary": bool(item.get("binary", False)),
                "hunks": item.get("hunks", []) if include_diff else [],
                "parse_status": item.get("parse_status") or {},
                "parse_errors": item.get("parse_errors") or [],
            }
            for item in raw_files
            if isinstance(item, dict)
        ]

        return {
            "schema_version": "stage07.report.v2",
            "snapshot_meta": {
                "cache_hit": True,
                "rerun_tier": rerun_tier,
                "diff_reused": True,
                "ast_reused": True,
                "rules_reused": rules_reused,
                "cache_key": f"netbox-sample:pr_{pr_number}",
            },
            "config_snapshot": config_snapshot,
            "status": record.get("status", "ok"),
            "repo": record.get("repo", "netbox-community/netbox"),
            "pr_number": pr_number,
            "track": record.get("track"),
            "cohort": record.get("cohort"),
            "title": record.get("title") or f"Pull Request #{pr_number}",
            "author": record.get("author") or "NetBox contributor",
            "url": record.get("url"),
            "merged_at": record.get("merged_at"),
            "base_sha": record.get("base_sha"),
            "head_sha": record.get("head_sha"),
            "score": score,
            "risk_level": level,
            "score_label": "复核优先级（v1.4 校准结构评分）",
            "score_basis": {
                "earned_points": earned,
                "maximum_points": max_points,
                "matched_rule_ids": sorted(found_rule_ids),
                "test_collaboration": collaboration,
                "configuration": config_value,
                **gatekeeper_basis,
            },
            "summary": {
                **summary,
                "finding_count": len(selected),
                "domains": domains,
                "files_changed": summary.get("files_changed", len(files_out)),
                "business_files": summary.get("business_files", 0),
                "test_files": summary.get("test_files", 0),
                "additions": summary.get("additions", 0),
                "deletions": summary.get("deletions", 0),
                "business_changed": summary.get("business_changed", False),
                "test_changed": summary.get("test_changed", False),
                "test_cochanged": summary.get("test_cochanged", False),
                "test_collaboration_gap": collaboration,
                "parse_degraded": summary.get("parse_degraded", False),
                "unanalyzed": summary.get("unanalyzed", []),
            },
            "files": files_out,
            "findings": selected,
            "rule_outcomes": rule_outcomes,
            "rule_outcome_availability": "recorded",
            "limitations": [
                "分数用于排列人工复核优先级，不是缺陷概率或安全结论。",
                "当前默认采用 v1.4 经 76 条四轨隔离真实 PR 校准后的均衡基线预设（23 条活跃研究规则），可随时切换场景预设或微调权重并实时重算。",
                "规则命中仅表示对应静态结构值得人工复核，需结合业务上下文确认。",
                "未发现仅表示该规则在适用上下文中完整执行且未命中；无法分析（Unanalyzed）不是通过，也不表示代码安全。",
            ],
        }

    def catalog(self) -> list[dict[str, Any]]:
        preset_cfg = PRESETS[self.default_preset]
        enabled_set = set(preset_cfg["enabled_rules"])
        weights = preset_cfg["rule_weights"]
        return [
            {
                **rule,
                "applicable_scope": RULE_SCOPES.get(rule["rule_id"], ""),
                "default_weight": weights.get(rule["rule_id"], 0),
                "enabled_by_default": rule["rule_id"] in enabled_set,
            }
            for rule in RULE_CATALOG
        ]

    def dataset(self, config: dict[str, Any] | None = None) -> dict[str, Any]:
        _, config_snapshot = self._resolve_config(config)
        analyses = [self.analyze(number, config, include_diff=False) for number in self.pr_numbers()]
        ok_analyses = [item for item in analyses if item["status"] == "ok"]
        level_counts = Counter(item["risk_level"] for item in ok_analyses)
        cohort_counts = Counter(str(item.get("cohort") or "unknown") for item in ok_analyses)
        hit_count = sum(item["summary"]["finding_count"] > 0 for item in ok_analyses)
        gatekeeper_count = sum(bool(item["score_basis"].get("gatekeeper_lift")) for item in ok_analyses)

        prs = [
            {
                "pr_number": item["pr_number"],
                "repo": item.get("repo"),
                "cohort": item.get("cohort"),
                "title": item["title"],
                "author": item.get("author"),
                "url": item.get("url"),
                "status": item["status"],
                "score": item["score"],
                "risk_level": item["risk_level"],
                "gatekeeper_lift": bool(item["score_basis"].get("gatekeeper_lift")),
                "finding_count": item["summary"]["finding_count"],
                "domains": item["summary"]["domains"],
                "additions": item["summary"]["additions"],
                "deletions": item["summary"]["deletions"],
            }
            for item in analyses
        ]
        prs.sort(
            key=lambda item: (
                _LEVEL_RANK.get(str(item["risk_level"]), 9),
                -int(item["score"]),
                int(item["pr_number"]),
            )
        )
        default_pr = next((item["pr_number"] for item in prs if item["status"] == "ok"), None)

        return {
            "schema_version": "stage06.dataset.v2",
            "sample_source": "netbox-v1.4",
            "default_preset": config_snapshot["preset"],
            "default_pr_number": default_pr,
            "config_snapshot": config_snapshot,
            "counts": {
                "records": len(analyses),
                "analyzable": len(ok_analyses),
                "excluded": sum(item["status"] == "excluded" for item in analyses),
                "with_findings": hit_count,
                "without_findings": sum(item["summary"]["finding_count"] == 0 for item in ok_analyses),
                "levels": {lv: level_counts.get(lv, 0) for lv in ("high", "medium", "low")},
                "gatekeeper_lift_prs": gatekeeper_count,
                "cohorts": dict(sorted(cohort_counts.items())),
            },
            "rules": self.catalog(),
            "prs": prs,
        }
