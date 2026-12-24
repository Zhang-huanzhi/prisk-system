"""Dynamic branch audit pipeline orchestrating diff, AST, active rules, 3-tier cache, and scoring."""

from __future__ import annotations

from pathlib import Path
from typing import Any, Iterable

from ..adapters.git_client import LocalGitProvider, ProjectError, resolve_commit
from ..adapters.project_config import load_project_config
from ..domain.ast import extract_changed_structures
from ..domain.diff import build_change_object, classify_path
from ..domain.rules import (
    DEFAULT_PACK_REGISTRY,
    evaluate_rules,
    resolve_active_packs,
    rule_domain,
)
from ..domain.scoring import (
    DEFAULT_PRESET,
    build_config_snapshot,
    normalize_audit_config,
    score_rule_results,
)
from .analysis_cache import AnalysisSnapshotCache, get_analysis_cache


BRANCH_REPORT_SCHEMA_VERSION = "prisk.branch-report.v2"


def analyze_branches(
    repo_path: Path,
    base_ref: str,
    head_ref: str,
    *,
    project: dict[str, Any] | None = None,
    config: dict[str, Any] | None = None,
    packs: Iterable[str] | None = None,
    project_config_path: Path | None = None,
    disable_cross_file_resolution: bool = False,
    refresh: bool = False,
    cache: AnalysisSnapshotCache | None = None,
) -> dict[str, Any]:
    """Analyze a committed ``base_ref...head_ref`` diff on a local Git repository."""
    repo = repo_path.expanduser().resolve()
    base_sha = resolve_commit(repo, base_ref)
    head_sha = resolve_commit(repo, head_ref)
    if base_sha == head_sha:
        raise ProjectError("same_ref", "base 和 head 指向同一个提交")

    git_provider = LocalGitProvider(repo)
    try:
        return _analyze_branches_with_provider(
            repo=repo,
            base_ref=base_ref,
            head_ref=head_ref,
            base_sha=base_sha,
            head_sha=head_sha,
            git_provider=git_provider,
            project=project,
            config=config,
            packs=packs,
            project_config_path=project_config_path,
            disable_cross_file_resolution=disable_cross_file_resolution,
            refresh=refresh,
            cache=cache,
        )
    finally:
        git_provider.close()


def _validate_explicit_packs(raw: Any) -> tuple[str, ...] | None:
    if raw is None:
        return None
    if isinstance(raw, (str, bytes)) or not isinstance(raw, Iterable):
        raise ValueError("packs 必须是字符串列表")
    items = list(raw)
    if not all(isinstance(item, str) for item in items):
        raise ValueError("packs 必须是字符串列表")
    return tuple(item.strip() for item in items)


def _analyze_branches_with_provider(
    *,
    repo: Path,
    base_ref: str,
    head_ref: str,
    base_sha: str,
    head_sha: str,
    git_provider: LocalGitProvider,
    project: dict[str, Any] | None,
    config: dict[str, Any] | None,
    packs: Iterable[str] | None,
    project_config_path: Path | None,
    disable_cross_file_resolution: bool,
    refresh: bool,
    cache: AnalysisSnapshotCache | None,
) -> dict[str, Any]:
    project_config = load_project_config(
        repo,
        head_sha=head_sha,
        source_loader=git_provider.read_source,
        explicit_config_path=project_config_path,
    )
    framework_config = project_config.framework
    fw_fp = framework_config.fingerprint()

    active_cache = cache or get_analysis_cache()
    # Intentionally exclude active_packs from cache_key so switching packs triggers Tier 1 rules_rerun.
    cache_key = (
        f"{repo}:{base_sha}..{head_sha}"
        if fw_fp == "default"
        else f"{repo}:{base_sha}..{head_sha}:fw={fw_fp}"
    )
    if disable_cross_file_resolution:
        cache_key = f"{cache_key}:no_cross_file"

    supplied_config = config or {}
    explicit_packs = _validate_explicit_packs(packs if packs is not None else supplied_config.get("packs"))

    cached = None if refresh else active_cache.get(cache_key)
    diff_reused = False
    ast_reused = False
    rules_reused = False

    if cached is None:
        rerun_tier = "full_run"
        record = {
            "repo": project.get("name", repo.name) if project else repo.name,
            "pr_number": 0,
            "base_sha": base_sha,
            "head_sha": head_sha,
            "source": {"base_ref": base_ref, "head_ref": head_ref},
        }
        change = build_change_object(record, git_provider, path_mode="generic")
        if change.get("status") != "ok":
            errors = change.get("errors", [])
            message = errors[0].get("message", "无法读取分支差异") if errors else "无法读取分支差异"
            raise ProjectError("diff_error", message)
        for file_item in change.get("files", []):
            path = str(file_item.get("new_path") or file_item.get("old_path") or "")
            role = classify_path(path, path_mode="generic")
            file_item["role"] = role
        counts = {
            role: sum(item.get("role") == role for item in change["files"])
            for role in ("business", "test", "other")
        }
        change["summary"].update({
            "business_files": counts["business"],
            "test_files": counts["test"],
            "other_files": counts["other"],
            "business_changed": counts["business"] > 0,
            "test_changed": counts["test"] > 0,
            "test_cochanged": counts["business"] > 0 and counts["test"] > 0,
        })
        structure = None
    else:
        diff_reused = True
        ast_reused = True
        change = cached.change
        structure = cached.structure

    pack_resolution = resolve_active_packs(
        DEFAULT_PACK_REGISTRY,
        explicit_packs=explicit_packs,
        config_packs=project_config.packs.enabled,
        head_sha=head_sha,
        base_sha=base_sha,
        source_loader=git_provider.read_source,
        file_lister=git_provider.list_files,
        changed_files=change["files"],
    )
    pack_resolution_dict = pack_resolution.to_dict()

    config_value = normalize_audit_config(
        supplied_config or None,
        default_preset=DEFAULT_PRESET,
        active_packs=pack_resolution.active_packs,
    )
    config_snapshot = build_config_snapshot(
        supplied_config or config_value,
        default_preset=DEFAULT_PRESET,
        active_packs=pack_resolution.active_packs,
        pack_resolution=pack_resolution_dict,
    )

    if cached is None:
        structure = extract_changed_structures(
            change,
            source_loader=git_provider.read_source,
            framework_config=framework_config,
            disable_cross_file_resolution=disable_cross_file_resolution,
        )
        rules = evaluate_rules(structure, config_value)
        active_cache.put(cache_key, change, structure, rules, config_value)
    else:
        assert structure is not None
        rules_config_changed = (
            set(config_value.get("active_packs", [])) != set(cached.config.get("active_packs", []))
            or set(config_value.get("enabled_rules", [])) != set(cached.config.get("enabled_rules", []))
            or config_value.get("rule_thresholds") != cached.config.get("rule_thresholds")
        )
        if rules_config_changed:
            rerun_tier = "rules_rerun"
            active_cache.record_tier1()
            rules = evaluate_rules(structure, config_value)
            active_cache.update_rules(cache_key, rules, config_value)
        else:
            rerun_tier = "rescore_only"
            active_cache.record_tier2()
            rules_reused = True
            rules = cached.rule_record

    score, level, score_basis = score_rule_results(
        findings=rules.get("findings", []),
        config=config_value,
        structure_record=structure,
    )
    collaboration = bool(score_basis.get("test_collaboration"))

    nodes_by_path_id: dict[tuple[str | None, str], dict[str, Any]] = {}
    nodes_by_id: dict[str, dict[str, Any]] = {}
    for file_item in structure.get("files", []):
        file_path = file_item.get("path") or file_item.get("new_path") or file_item.get("old_path")
        for node in file_item.get("nodes", []):
            node_id = node.get("node_id")
            if node_id:
                nodes_by_path_id[(file_path, node_id)] = node
                nodes_by_id.setdefault(node_id, node)

    enabled = set(config_value["enabled_rules"])
    findings: list[dict[str, Any]] = []
    for finding in rules.get("findings", []):
        if finding.get("rule_id") not in enabled:
            continue
        evidence = []
        for item in finding.get("evidence", []):
            ev_path = item.get("path")
            ev_node_id = item.get("node_id")
            node = nodes_by_path_id.get((ev_path, ev_node_id)) if ev_node_id else None
            if node is None and ev_node_id:
                node = nodes_by_id.get(ev_node_id, {})
            if node is None:
                node = {}
            node_source = node.get("source_segment")
            source_segment = node_source if node_source is not None else item.get("source_segment")
            evidence.append({
                **item,
                "source_segment": source_segment,
                "qualified_name": node.get("qualified_name") or item.get("qualified_name"),
                "node_start_line": node.get("start_line", item.get("start_line")),
                "node_end_line": node.get("end_line", item.get("end_line")),
            })
        findings.append({**finding, "evidence": evidence})

    struct_by_path = {
        (s.get("path") or s.get("new_path") or s.get("old_path")): s
        for s in structure.get("files", [])
    }

    return {
        "schema_version": BRANCH_REPORT_SCHEMA_VERSION,
        "status": "ok",
        "snapshot_meta": {
            "cache_hit": cached is not None,
            "rerun_tier": rerun_tier,
            "diff_reused": diff_reused,
            "ast_reused": ast_reused,
            "rules_reused": rules_reused,
            "cache_key": cache_key,
        },
        "config_snapshot": config_snapshot,
        "project": project or {"name": repo.name, "path": str(repo)},
        "repo": (project.get("name") if project else repo.name),
        "title": f"{base_ref} → {head_ref}",
        "author": "本地 Git 分支",
        "base_ref": base_ref,
        "head_ref": head_ref,
        "base_sha": base_sha,
        "head_sha": head_sha,
        "merge_base_sha": change.get("merge_base_sha"),
        "diff_mode": "three_dot",
        "score": score,
        "risk_level": level,
        "score_basis": score_basis,
        "summary": {
            **change.get("summary", {}),
            "finding_count": len(findings),
            "domains": sorted({rule_domain(str(item["rule_id"])) for item in findings if item.get("rule_id")}),
            "test_collaboration_gap": collaboration,
            "unanalyzed": rules.get("summary", {}).get("unanalyzed", []),
            "parse_degraded": structure.get("summary", {}).get("files_degraded", 0) > 0,
            "structures": structure.get("summary", {}),
            "framework_resolution": structure.get("summary", {}).get("framework_resolution"),
            "pack_resolution": pack_resolution_dict,
        },
        "files": [
            {
                **item,
                "path": item.get("new_path") or item.get("old_path"),
                "parse_status": (struct_by_path.get(item.get("new_path") or item.get("old_path")) or {}).get("parse_status", {}),
                "parse_errors": (struct_by_path.get(item.get("new_path") or item.get("old_path")) or {}).get("errors", []),
            }
            for item in change.get("files", [])
        ],
        "findings": findings,
        "rule_outcomes": rules.get("rule_outcomes", []),
        "rule_outcome_availability": "recorded",
        "limitations": [
            "分支分析只读取已提交的 base/head 快照，不纳入未提交工作区。",
            "评分用于排列人工复核优先级，不是缺陷概率或安全结论。",
            "规则命中仅表示对应结构值得检查，需结合业务上下文人工确认。",
            "未发现只表示该规则已在适用上下文中完整执行；无法分析不是通过，也不表示代码安全。",
        ],
        "errors": [],
    }
