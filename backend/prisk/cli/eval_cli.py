"""CLI entrypoint for v1.4 formal empirical evaluation, isolation checks, sampling, and preset comparison."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

from ..domain.scoring import PRESETS
from ..evaluation.metrics import DEFAULT_TARGET_REPO, VALID_TRACKS
from ..evaluation.runner import (
    GhRunner,
    build_sample_bundle,
    check_isolation_files,
    load_exclusion_numbers,
    run_branch_report_batch,
    run_calibration_report,
    run_distribution_audit,
    run_empirical_aggregation,
    run_preset_comparison,
    run_v2_validation_report,
    run_v22_validation_report,
    sample_github_prs,
    sync_exclusion_list,
)
from ..evaluation.golden_benchmark import (
    render_golden_benchmark_markdown,
    run_golden_benchmark,
)


def _parse_windows(raw_windows: list[str] | None) -> list[tuple[str, str]] | None:
    if not raw_windows:
        return None
    parsed: list[tuple[str, str]] = []
    for item in raw_windows:
        if ".." not in item:
            raise ValueError(f"时间窗口格式必须为 YYYY-MM-DD..YYYY-MM-DD: {item}")
        start, end = item.split("..", 1)
        if not start or not end:
            raise ValueError(f"时间窗口起止日期不能为空: {item}")
        parsed.append((start.strip(), end.strip()))
    return parsed


def _parse_local_repos(raw_items: list[str] | None) -> dict[str, Path] | None:
    if not raw_items:
        return None
    mapping: dict[str, Path] = {}
    for item in raw_items:
        if "=" not in item:
            raise ValueError(f"--local-repo 参数格式必须为 owner/repo=PATH: {item}")
        repo_name, repo_path = item.split("=", 1)
        repo_name = repo_name.strip()
        repo_path = repo_path.strip()
        if not repo_name or not repo_path:
            raise ValueError(f"--local-repo 参数不能为空: {item}")
        mapping[repo_name] = Path(repo_path)
    return mapping


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Prisk v1.4 正式实证评估与隔离校验工具")
    subparsers = parser.add_subparsers(dest="command", required=True)

    sync_parser = subparsers.add_parser("sync-exclusion", help="生成或校验 136 条历史 PR 永久排除清单")
    sync_parser.add_argument("--survey", type=Path, help="v1.0.0 netbox-survey.jsonl 路径")
    sync_parser.add_argument("--pilot-manifest", type=Path, help="v1.1.0 pilot manifest.json 路径")
    sync_parser.add_argument("--output", type=Path, help="输出 exclusion-list.json 路径")
    sync_parser.add_argument("--check", action="store_true", help="仅校验现存 exclusion-list.json 是否与源一致")

    iso_parser = subparsers.add_parser("check-isolation", help="校验候选数据集与永久排除清单零重叠")
    iso_parser.add_argument("datasets", nargs="*", type=Path, help="待校验的数据集 JSONL 或 manifest JSON")
    iso_parser.add_argument("--exclusion", type=Path, help="exclusion-list.json 路径")
    iso_parser.add_argument("--survey", type=Path, help="v1.0.0 netbox-survey.jsonl 路径")
    iso_parser.add_argument("--pilot-manifest", type=Path, help="v1.1.0 pilot manifest.json 路径")
    iso_parser.add_argument("--require-track", action="store_true", help="强制每条记录包含合法 track 字段")
    iso_parser.add_argument("--no-require-sha", action="store_true", help="跳过 SHA-1 40 位 hex 校验")

    sample_parser = subparsers.add_parser("sample", help="按双轨分层协议从 GitHub 抽取非重复且隔离的 PR 候选集")
    sample_parser.add_argument("--repo", default=DEFAULT_TARGET_REPO, help="目标 GitHub 仓库 owner/name")
    sample_parser.add_argument("--track", choices=sorted(VALID_TRACKS), default="track_a_random", help="抽样轨道")
    sample_parser.add_argument("--cohort", help="可选队列标识（如 netbox_random / netbox_targeted / saleor_non_drf / defectdojo_drf）")
    sample_parser.add_argument("--count", type=int, default=36, help="目标抽取 PR 数量")
    sample_parser.add_argument("--seed", type=int, default=20261113, help="确定性随机种子")
    sample_parser.add_argument("--window", action="append", help="时间窗口 YYYY-MM-DD..YYYY-MM-DD（可重复）")
    sample_parser.add_argument("--term", action="append", help="Track B 靶向检索词（可重复）")
    sample_parser.add_argument("--per-query-limit", type=int, default=30, help="每个查询分页上限")
    sample_parser.add_argument("--max-changed-files", type=int, default=80, help="单 PR 最大变更文件数上限（避免分页截断）")
    sample_parser.add_argument("--exclude-from", action="append", type=Path, help="额外排除数据集 JSONL/JSON（如已采集 Track A）")
    sample_parser.add_argument("--output", type=Path, help="输出候选集 JSONL 路径")
    sample_parser.add_argument("--manifest", type=Path, help="输出抽样清单 JSON 路径")
    sample_parser.add_argument("--dry-run", action="store_true", help="仅打印抽样摘要而不落盘文件")

    batch_parser = subparsers.add_parser("run-batch", help="校验物理隔离并基于 analyze_branches 批跑正式 PR 样本")
    batch_parser.add_argument("datasets", nargs="+", type=Path, help="一个或多个隔离样本 JSONL/JSON 路径")
    batch_parser.add_argument("--output", required=True, type=Path, help="输出精简 prisk.branch-report.v2 JSONL 路径")
    batch_parser.add_argument("--preset", choices=sorted(PRESETS), default="balanced", help="批跑使用的命名预设（默认 balanced）")
    batch_parser.add_argument("--config", type=Path, help="可选自定义配置 JSON 覆盖")
    batch_parser.add_argument("--local-repo", action="append", help="可选本地 Git 克隆映射 owner/repo=PATH（支持 --bare，可重复）")
    batch_parser.add_argument("--project-config", type=Path, help="可选 .prisk.toml 项目配置文件（如 A/B 消融配置）")
    batch_parser.add_argument("--disable-cross-file-resolution", action="store_true", help="禁用跨文件基类追踪（仅单文件基线，用于 A/B 盲区消融）")
    batch_parser.add_argument("--no-resume", action="store_true", help="禁用断点续跑，强制全量重跑")
    batch_parser.add_argument("--exclusion", type=Path, help="可选自定义 exclusion-list.json 路径")

    agg_parser = subparsers.add_parser("aggregate", help="汇总规则三态分布、Unanalyzed 原因、Hit 切片清单与预设对比")
    agg_group = agg_parser.add_mutually_exclusive_group(required=True)
    agg_group.add_argument("--reports", type=Path, help="prisk.branch-report.v2 批跑报告 JSONL（推荐）")
    agg_group.add_argument("--rule-results", dest="rule_results", type=Path, help="规则评估结果 JSONL 路径")
    agg_parser.add_argument("--structures", dest="structures", type=Path, help="可选 AST 结构对象 JSONL")
    agg_parser.add_argument("--dataset", type=Path, help="可选抽样/数据集 JSONL（用于绑定 track / cohort）")
    agg_parser.add_argument("--annotations", type=Path, help="可选人工核验 annotations.jsonl")
    agg_parser.add_argument("--preset", action="append", choices=sorted(PRESETS), help="附带对比的预设名称（可重复）")
    agg_parser.add_argument("--config", action="append", type=Path, help="附带对比的自定义配置 JSON（可重复）")
    agg_parser.add_argument("--json-output", type=Path, help="输出 JSON 汇总报告路径")
    agg_parser.add_argument("--markdown-output", type=Path, help="输出 Markdown 汇总报告路径")
    agg_parser.add_argument("--hit-slices-output", type=Path, help="输出 24 条研究规则真实 Hit 切片透明审阅 Markdown 路径")

    cmp_parser = subparsers.add_parser("compare-presets", help="在同一批跑报告或规则评估数据集上对比多套预设与自定义权重分布")
    cmp_group = cmp_parser.add_mutually_exclusive_group(required=True)
    cmp_group.add_argument("--reports", type=Path, help="prisk.branch-report.v2 批跑报告 JSONL（推荐）")
    cmp_group.add_argument("--rule-results", dest="rule_results", type=Path, help="规则评估结果 JSONL 路径")
    cmp_parser.add_argument("--structures", dest="structures", type=Path, help="可选 AST 结构对象 JSONL")
    cmp_parser.add_argument("--preset", action="append", choices=sorted(PRESETS), help="对比预设名（默认全部 4 套校准预设）")
    cmp_parser.add_argument("--config", action="append", type=Path, help="对比自定义配置 JSON（可重复）")
    cmp_parser.add_argument("--json-output", type=Path, help="输出 JSON 对比报告路径")
    cmp_parser.add_argument("--markdown-output", type=Path, help="输出 Markdown 对比报告路径")

    bench_parser = subparsers.add_parser("golden-bench", help="运行全部活跃规则端到端闭集黄金验证集并输出核验报告")
    bench_parser.add_argument("--json-output", type=Path, help="输出 JSON 黄金验证报告路径")
    bench_parser.add_argument("--markdown-output", type=Path, help="输出 Markdown 黄金验证报告路径")

    cal_parser = subparsers.add_parser("calibration-report", help="基于固化批跑快照生成校准前后对比与 Gatekeeper 单刀消融报告")
    cal_parser.add_argument("--reports", required=True, type=Path, help="prisk.branch-report.v2 批跑报告 JSONL 路径")
    cal_parser.add_argument("--json-output", type=Path, help="输出 JSON 校准报告路径")
    cal_parser.add_argument("--markdown-output", type=Path, help="输出 Markdown 校准报告路径")

    dist_parser = subparsers.add_parser("distribution-audit", help="执行风险分分布形态、样本外稳定性、权重消融与 ±1 扰动敏感性审计")
    dist_parser.add_argument("--reports", required=True, type=Path, help="合并后的全量批跑报告 JSONL 路径")
    dist_parser.add_argument("--batch1-reports", type=Path, help="可选 Batch 1 报告 JSONL，用于自动拆分样本外盲测对比")
    dist_parser.add_argument("--trials", type=int, default=10, help="±1 随机权重扰动试验次数（默认 10）")
    dist_parser.add_argument("--seed", type=int, default=20261202, help="扰动试验确定性随机种子")
    dist_parser.add_argument("--json-output", type=Path, help="输出 JSON 审计报告路径")
    dist_parser.add_argument("--markdown-output", type=Path, help="输出 Markdown 审计报告路径")

    bundle_parser = subparsers.add_parser("build-samples", help="构建含行级 Diff 与全量活跃规则原始命中的交互式体验样本包（.jsonl / .jsonl.gz）")
    bundle_parser.add_argument("datasets", nargs="+", type=Path, help="一个或多个隔离样本 JSONL/JSON 路径")
    bundle_parser.add_argument("--output", required=True, type=Path, help="输出样本包路径（推荐 .jsonl.gz）")
    bundle_parser.add_argument("--max-hunk-lines", type=int, default=600, help="单文件最大保留 Diff 行数（默认 600）")
    bundle_parser.add_argument("--local-repo", action="append", help="可选本地 Git 克隆映射 owner/repo=PATH（支持 --bare，可重复）")
    bundle_parser.add_argument("--project-config", type=Path, help="可选 .prisk.toml 项目配置文件")
    bundle_parser.add_argument("--no-resume", action="store_true", help="禁用断点续跑，强制全量重建")
    bundle_parser.add_argument("--exclusion", type=Path, help="可选自定义 exclusion-list.json 路径")

    v2_parser = subparsers.add_parser("v2-report", help="生成 v2.0 多 DRF 仓实证简报（盲区压降 A/B、36 规则分布、4 预设区分度）")
    v2_parser.add_argument("--reports", required=True, type=Path, help="默认零配置批跑报告 JSONL 路径")
    v2_parser.add_argument("--single-file-reports", type=Path, help="可选单文件基线 (max_depth=0) 批跑报告 JSONL 路径")
    v2_parser.add_argument("--json-output", type=Path, help="输出 JSON 实证简报路径")
    v2_parser.add_argument("--markdown-output", type=Path, help="输出 Markdown 实证简报路径")
    v2_parser.add_argument("--hit-slices-output", type=Path, help="可选真实 Hit 切片透明审阅清单 Markdown 路径")

    v22_parser = subparsers.add_parser("v22-report", help="生成 v2.2 多规则包公开 FastAPI 仓实证简报（栈探测、零误启用、四层守恒与跨范式对照）")
    v22_parser.add_argument("--reports", required=True, type=Path, help="默认零配置批跑报告 JSONL 路径")
    v22_parser.add_argument("--drf-baseline-reports", type=Path, help="可选冻结 formal-v2.0 DRF 批跑报告 JSONL，用于跨范式对照")
    v22_parser.add_argument("--json-output", type=Path, help="输出 JSON 实证简报路径")
    v22_parser.add_argument("--markdown-output", type=Path, help="输出 Markdown 实证简报路径")
    v22_parser.add_argument("--hit-slices-output", type=Path, help="可选真实 Hit 切片透明审阅清单 Markdown 路径")

    return parser


def _handle_command(args: argparse.Namespace, *, gh_runner: GhRunner | None = None) -> tuple[int, dict[str, Any]]:
    if args.command == "sync-exclusion":
        payload = sync_exclusion_list(
            survey_path=args.survey,
            pilot_manifest_path=args.pilot_manifest,
            output_path=args.output,
            check_only=args.check,
        )
        return 0, payload

    if args.command == "check-isolation":
        if not args.datasets:
            exclusion = load_exclusion_numbers(
                survey_path=args.survey,
                pilot_manifest_path=args.pilot_manifest,
                exclusion_json_path=args.exclusion,
            )
            return 0, {
                "ok": True,
                "excluded_count": exclusion["count"],
                "excluded_by_repo": exclusion["excluded_by_repo"],
                "sources": exclusion["sources"],
                "datasets_checked": 0,
            }
        result = check_isolation_files(
            list(args.datasets),
            exclusion_json_path=args.exclusion,
            survey_path=args.survey,
            pilot_manifest_path=args.pilot_manifest,
            require_sha=not args.no_require_sha,
            require_track=args.require_track,
        )
        return (0 if result["ok"] else 1), result

    if args.command == "sample":
        output = None if args.dry_run else args.output
        manifest_path = None if args.dry_run else args.manifest
        result = sample_github_prs(
            repo=args.repo,
            track=args.track,
            cohort=args.cohort,
            target_count=args.count,
            seed=args.seed,
            windows=_parse_windows(args.window),
            query_terms=args.term,
            per_query_limit=args.per_query_limit,
            max_changed_files=args.max_changed_files,
            extra_exclude_paths=args.exclude_from,
            output_path=output,
            manifest_path=manifest_path,
            gh_runner=gh_runner,
        )
        summary = {k: v for k, v in result.items() if k != "records"}
        if args.dry_run:
            summary["dry_run"] = True
            summary["preview_pr_numbers"] = [item["pr_number"] for item in result["records"]]
        return 0, summary

    if args.command == "run-batch":
        summary = run_branch_report_batch(
            list(args.datasets),
            output_path=args.output,
            preset=args.preset,
            config_path=args.config,
            resume=not args.no_resume,
            gh_runner=gh_runner,
            local_repos=_parse_local_repos(args.local_repo),
            project_config_path=args.project_config,
            disable_cross_file_resolution=args.disable_cross_file_resolution,
            exclusion_json_path=args.exclusion,
        )
        return 0, summary

    if args.command == "aggregate":
        report = run_empirical_aggregation(
            args.rule_results,
            reports_path=args.reports,
            structures_path=args.structures,
            dataset_path=args.dataset,
            annotations_path=args.annotations,
            presets=args.preset,
            config_paths=args.config,
            json_output=args.json_output,
            markdown_output=args.markdown_output,
            hit_slices_output=args.hit_slices_output,
        )
        return 0, report

    if args.command == "compare-presets":
        comparison = run_preset_comparison(
            args.rule_results,
            reports_path=args.reports,
            structures_path=args.structures,
            presets=args.preset,
            config_paths=args.config,
            json_output=args.json_output,
            markdown_output=args.markdown_output,
        )
        return 0, comparison

    if args.command == "golden-bench":
        report = run_golden_benchmark()
        if args.json_output is not None:
            args.json_output.parent.mkdir(parents=True, exist_ok=True)
            args.json_output.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")
        if args.markdown_output is not None:
            args.markdown_output.parent.mkdir(parents=True, exist_ok=True)
            args.markdown_output.write_text(render_golden_benchmark_markdown(report), encoding="utf-8", newline="\n")
        exit_code = 0 if report["summary"]["all_passed"] else 1
        return exit_code, {
            "schema_version": report["schema_version"],
            "summary": report["summary"],
            "by_family": report["by_family"],
            "json_output": str(args.json_output) if args.json_output else None,
            "markdown_output": str(args.markdown_output) if args.markdown_output else None,
        }

    if args.command == "calibration-report":
        report = run_calibration_report(
            args.reports,
            json_output=args.json_output,
            markdown_output=args.markdown_output,
        )
        return 0, {
            "schema_version": report["schema_version"],
            "ok_prs": report["ok_prs"],
            "calibrated_balanced_digest": report["calibrated_balanced_digest"],
            "noise_governance": report["noise_governance"],
            "gatekeeper_ablation": {
                k: v for k, v in report["gatekeeper_ablation"].items() if k != "lifted_prs"
            },
            "by_cohort_calibrated": report["by_cohort_calibrated"],
            "json_output": str(args.json_output) if args.json_output else None,
            "markdown_output": str(args.markdown_output) if args.markdown_output else None,
        }

    if args.command == "distribution-audit":
        report = run_distribution_audit(
            args.reports,
            batch1_reports_path=args.batch1_reports,
            json_output=args.json_output,
            markdown_output=args.markdown_output,
            perturbation_trials=args.trials,
            perturbation_seed=args.seed,
        )
        return 0, {
            "schema_version": report["schema_version"],
            "ok_prs": report["ok_prs"],
            "calibrated_distribution": report["schemes"]["calibrated_balanced_23"]["distribution"],
            "targeted_vs_random_lift": report["schemes"]["calibrated_balanced_23"]["targeted_vs_random_lift"],
            "mann_whitney": report["schemes"]["calibrated_balanced_23"]["mann_whitney_targeted_vs_random"],
            "perturbation_sensitivity": report["perturbation_sensitivity"],
            "gatekeeper_ablation": report["gatekeeper_ablation"],
            "rule_coverage_summary": {
                k: v for k, v in report["rule_coverage"].items() if k != "per_rule"
            },
            "weight_decision_gate": report["weight_decision_gate"],
            "json_output": str(args.json_output) if args.json_output else None,
            "markdown_output": str(args.markdown_output) if args.markdown_output else None,
        }

    if args.command == "build-samples":
        summary = build_sample_bundle(
            list(args.datasets),
            output_path=args.output,
            max_hunk_lines_per_file=args.max_hunk_lines,
            resume=not args.no_resume,
            gh_runner=gh_runner,
            local_repos=_parse_local_repos(args.local_repo),
            project_config_path=args.project_config,
            exclusion_json_path=args.exclusion,
        )
        return 0, summary

    if args.command == "v2-report":
        report = run_v2_validation_report(
            args.reports,
            single_file_reports_path=args.single_file_reports,
            json_output=args.json_output,
            markdown_output=args.markdown_output,
            hit_slices_output=args.hit_slices_output,
        )
        return 0, {
            "schema_version": report["schema_version"],
            "total_prs": report["total_prs"],
            "ok_prs": report["ok_prs"],
            "triggered_rule_count": report["triggered_rule_count"],
            "active_rule_count": report["active_rule_count"],
            "ab_overall": (report["framework_resolution"].get("ab_vs_single_file") or {}).get("overall"),
            "json_output": str(args.json_output) if args.json_output else None,
            "markdown_output": str(args.markdown_output) if args.markdown_output else None,
            "hit_slices_output": str(args.hit_slices_output) if args.hit_slices_output else None,
        }

    if args.command == "v22-report":
        report = run_v22_validation_report(
            args.reports,
            drf_baseline_reports_path=args.drf_baseline_reports,
            json_output=args.json_output,
            markdown_output=args.markdown_output,
            hit_slices_output=args.hit_slices_output,
        )
        return 0, {
            "schema_version": report["schema_version"],
            "total_prs": report["total_prs"],
            "ok_prs": report["ok_prs"],
            "active_stack_rule_count": report["active_stack_rule_count"],
            "triggered_active_rule_count": report["triggered_active_rule_count"],
            "v22_new_triggered_count": report["v22_new_triggered_count"],
            "zero_misactivation_passed": report["stack_detection"]["zero_misactivation"]["passed"],
            "four_layer_conservation_passed": report["stack_detection"]["four_layer_conservation"]["passed"],
            "json_output": str(args.json_output) if args.json_output else None,
            "markdown_output": str(args.markdown_output) if args.markdown_output else None,
            "hit_slices_output": str(args.hit_slices_output) if args.hit_slices_output else None,
        }

    raise ValueError(f"未知子命令: {args.command}")


def main(argv: list[str] | None = None, *, gh_runner: GhRunner | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        exit_code, payload = _handle_command(args, gh_runner=gh_runner)
    except (OSError, ValueError, RuntimeError, KeyError) as exc:
        print(f"评估命令执行失败: {exc}", file=sys.stderr)
        return 1
    print(json.dumps(payload, ensure_ascii=False, indent=2))
    return exit_code


if __name__ == "__main__":
    raise SystemExit(main())
