"""Interactive multi-stack curated sample bundle service (Django/DRF + FastAPI)."""

from __future__ import annotations

from collections import Counter
from pathlib import Path
from typing import Any

from ..adapters.jsonl_store import load_jsonl
from ..domain.rules import (
    DEFAULT_RULE_REGISTRY,
    RULE_ID_SET,
    enriched_rule_catalog,
    evaluate_rules,
    rule_domain,
)
from ..domain.scoring import (
    DEFAULT_PRESET,
    PRESETS,
    V2_1_BASELINE_PACKS,
    build_config_snapshot,
    normalize_audit_config,
    score_rule_results,
)


SAMPLE_REPORT_SCHEMA_VERSION = "prisk.sample-report.v2"
SAMPLE_DATASET_SCHEMA_VERSION = "prisk.sample-dataset.v2"

_THRESHOLD_SENSITIVE_RULES = frozenset({
    "code.deep_control_flow",
    "code.hardcoded_secret",
})
_DEFAULT_DEEP_CONTROL_MAX_DEPTH = 4
_DEFAULT_HARDCODED_SECRET_MIN_LEN = 8
_LEVEL_RANK = {"high": 0, "medium": 1, "low": 2}


class SampleBundleData:
    """Serve curated multi-stack PRs with full diffs, per-stack three-state outcomes, and live rescoring."""

    def __init__(self, bundle_path: Path, *, default_preset: str = DEFAULT_PRESET) -> None:
        self.bundle_path = bundle_path
        self.default_preset = default_preset
        raw_records = load_jsonl(bundle_path)
        records: dict[int, dict[str, Any]] = {}
        for item in raw_records:
            if not isinstance(item, dict) or not isinstance(item.get("pr_number"), int):
                continue
            pr_num = int(item["pr_number"])
            if pr_num in records:
                prev_repo = records[pr_num].get("repo")
                curr_repo = item.get("repo")
                raise ValueError(f"样本包存在冲突的 PR 编号 #{pr_num}: {prev_repo} vs {curr_repo}")
            records[pr_num] = item
        self.records = records

    def pr_numbers(self) -> list[int]:
        return sorted(self.records)

    def _record_pack_context(
        self,
        record: dict[str, Any],
    ) -> tuple[tuple[str, ...], dict[str, Any] | None]:
        summary = record.get("summary")
        raw_pr = summary.get("pack_resolution") if isinstance(summary, dict) else None
        if isinstance(raw_pr, dict) and isinstance(raw_pr.get("active_packs"), list) and raw_pr["active_packs"]:
            active_packs = tuple(str(pid) for pid in raw_pr["active_packs"])
            excluded = [str(rid) for rid in (raw_pr.get("excluded_by_stack") or [])]
            return active_packs, {
                "active_packs": list(active_packs),
                "skipped_packs": [str(pid) for pid in (raw_pr.get("skipped_packs") or [])],
                "excluded_by_stack": excluded,
                "excluded_by_stack_count": int(raw_pr.get("excluded_by_stack_count") or len(excluded)),
                "source": str(raw_pr.get("source") or "manifest"),
                "manifest_files": [str(p) for p in (raw_pr.get("manifest_files") or [])],
                "detected_packages": [str(pkg) for pkg in (raw_pr.get("detected_packages") or [])],
                "detected_unsupported_deps": [
                    str(pkg) for pkg in (raw_pr.get("detected_unsupported_deps") or [])
                ],
            }
        return V2_1_BASELINE_PACKS, None

    def _adapt_config_for_packs(
        self,
        effective_input: dict[str, Any],
        active_packs: tuple[str, ...] | None,
    ) -> dict[str, Any]:
        adapted = dict(effective_input)
        adapted.pop("packs", None)
        if active_packs is None:
            return adapted

        active_set = set(active_packs)
        pool_ids = {
            spec.rule_id
            for spec in DEFAULT_RULE_REGISTRY.specs()
            if spec.pack in active_set
        }

        raw_enabled = adapted.get("enabled_rules")
        if (
            isinstance(raw_enabled, list)
            and all(isinstance(rid, str) and rid in RULE_ID_SET for rid in raw_enabled)
            and any(rid not in pool_ids for rid in raw_enabled)
        ):
            # Cross-stack PR switch (e.g., DRF -> FastAPI): re-project the requested preset
            # cleanly onto the target PR's active packs rather than disabling target-stack rules.
            adapted.pop("enabled_rules", None)

        for key in ("enable_rules", "disable_rules"):
            raw_list = adapted.get(key)
            if isinstance(raw_list, list) and all(
                isinstance(rid, str) and rid in RULE_ID_SET for rid in raw_list
            ):
                adapted[key] = [rid for rid in raw_list if rid in pool_ids]

        return adapted

    def _resolve_config(
        self,
        config: dict[str, Any] | None,
        *,
        active_packs: tuple[str, ...] | None = V2_1_BASELINE_PACKS,
        pack_resolution: dict[str, Any] | None = None,
    ) -> tuple[dict[str, Any], dict[str, Any]]:
        raw_input = config if config is not None else {"preset": self.default_preset}
        effective_input = self._adapt_config_for_packs(raw_input, active_packs)
        config_value = normalize_audit_config(
            effective_input,
            default_preset=self.default_preset,
            active_packs=active_packs,
        )
        config_snapshot = build_config_snapshot(
            effective_input,
            default_preset=self.default_preset,
            active_packs=active_packs,
            pack_resolution=pack_resolution,
        )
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
        all_findings = [
            f for f in (record.get("all_findings") or record.get("findings") or [])
            if isinstance(f, dict) and f.get("rule_id") in RULE_ID_SET
        ]
        all_outcomes = [
            o for o in (record.get("all_rule_outcomes") or record.get("rule_outcomes") or [])
            if isinstance(o, dict) and o.get("rule_id") in RULE_ID_SET
        ]

        threshold_structure = record.get("threshold_structure")
        if self._needs_threshold_rerun(config_value) and isinstance(threshold_structure, dict):
            rerun_cfg = {
                **config_value,
                "enabled_rules": sorted(_THRESHOLD_SENSITIVE_RULES),
            }
            rerun_res = evaluate_rules(threshold_structure, rerun_cfg)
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
                if f.get("rule_id") not in _THRESHOLD_SENSITIVE_RULES
            ] + fresh_findings
            merged_outcomes = [
                fresh_outcomes_by_id.get(str(o.get("rule_id")), o)
                for o in all_outcomes
            ]
            return merged_findings, merged_outcomes, "rules_rerun", False

        return all_findings, all_outcomes, "rescore_only", True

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

        active_packs, record_pack_res = self._record_pack_context(record)
        config_value, config_snapshot = self._resolve_config(
            config,
            active_packs=active_packs,
            pack_resolution=record_pack_res,
        )
        all_findings, all_outcomes, rerun_tier, rules_reused = self._resolve_findings_and_outcomes(
            record, config_value
        )

        enabled = set(config_value["enabled_rules"])
        selected = [finding for finding in all_findings if finding.get("rule_id") in enabled]
        summary = dict(record.get("summary") or {})
        score, level, score_basis = score_rule_results(
            findings=selected,
            config=config_value,
            structure_record={},
        )
        collaboration = bool(score_basis.get("test_collaboration"))

        rule_outcomes = [item for item in all_outcomes if item.get("rule_id") in enabled]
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

        active_pack_count = len(config_snapshot.get("active_packs") or [])
        active_rule_pool = int(config_snapshot.get("active_pack_rule_count") or len(all_outcomes))

        return {
            "schema_version": SAMPLE_REPORT_SCHEMA_VERSION,
            "snapshot_meta": {
                "cache_hit": True,
                "rerun_tier": rerun_tier,
                "diff_reused": True,
                "ast_reused": True,
                "rules_reused": rules_reused,
                "cache_key": f"sample:pr_{pr_number}",
            },
            "config_snapshot": config_snapshot,
            "status": record.get("status", "ok"),
            "repo": record.get("repo", "netbox-community/netbox"),
            "pr_number": pr_number,
            "track": record.get("track"),
            "cohort": record.get("cohort"),
            "title": record.get("title") or f"Pull Request #{pr_number}",
            "author": record.get("author") or "Open-source contributor",
            "url": record.get("url"),
            "merged_at": record.get("merged_at"),
            "base_sha": record.get("base_sha"),
            "head_sha": record.get("head_sha"),
            "score": score,
            "risk_level": level,
            "score_label": "复核优先级（校准结构评分）",
            "score_basis": score_basis,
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
                "pack_resolution": {
                    "active_packs": list(config_snapshot.get("active_packs") or []),
                    "skipped_packs": list(config_snapshot.get("skipped_packs") or []),
                    "excluded_by_stack": list(config_snapshot.get("excluded_by_stack") or []),
                    "excluded_by_stack_count": int(config_snapshot.get("excluded_by_stack_count") or 0),
                    "source": str(config_snapshot.get("pack_resolution_source") or "explicit"),
                    "manifest_files": list(record_pack_res.get("manifest_files") or [])
                    if record_pack_res
                    else [],
                    "detected_packages": list(record_pack_res.get("detected_packages") or [])
                    if record_pack_res
                    else [],
                    "detected_unsupported_deps": list(
                        config_snapshot.get("detected_unsupported_deps") or []
                    ),
                },
            },
            "files": files_out,
            "findings": selected,
            "rule_outcomes": rule_outcomes,
            "rule_outcome_availability": "recorded",
            "limitations": [
                "分数用于排列人工复核优先级，不是缺陷概率或安全结论。",
                (
                    f"默认采用均衡全量基线预设（当前技术栈激活 {active_pack_count} 个规则包共 "
                    f"{active_rule_pool} 条活跃规则），可随时切换 4 套场景预设或微调权重与阈值并实时重算。"
                ),
                "规则命中仅表示对应静态结构值得人工复核，需结合业务上下文确认。",
                "未发现仅表示该规则在适用上下文中完整执行且未命中；无法分析（Unanalyzed）不是通过，也不表示代码安全。",
            ],
        }

    def catalog(self) -> list[dict[str, Any]]:
        preset_cfg = PRESETS[self.default_preset]
        return enriched_rule_catalog(
            default_weights=preset_cfg["rule_weights"],
            default_enabled=set(preset_cfg["enabled_rules"]),
            presets=PRESETS,
        )

    def dataset(self, config: dict[str, Any] | None = None) -> dict[str, Any]:
        _, config_snapshot = self._resolve_config(config, active_packs=None)
        analyses = [self.analyze(number, config, include_diff=False) for number in self.pr_numbers()]
        ok_analyses = [item for item in analyses if item["status"] == "ok"]
        level_counts = Counter(item["risk_level"] for item in ok_analyses)
        cohort_counts = Counter(str(item.get("cohort") or "unknown") for item in ok_analyses)
        repo_counts = Counter(str(item.get("repo") or "unknown") for item in ok_analyses)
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
                "active_packs": list(item["config_snapshot"].get("active_packs") or []),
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
            "schema_version": SAMPLE_DATASET_SCHEMA_VERSION,
            "sample_source": "multi-stack-v2",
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
                "repos": dict(sorted(repo_counts.items())),
            },
            "rules": self.catalog(),
            "prs": prs,
        }
