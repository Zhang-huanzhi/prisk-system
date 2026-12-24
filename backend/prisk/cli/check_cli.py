"""Developer CLI ``prisk check`` for local terminal reviews and CI gate checks."""

from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path
from typing import Any

from ..adapters.git_client import ProjectError, resolve_repository_root
from ..domain.rules import RULE_ID_SET, rule_name
from ..domain.scoring import (
    DEFAULT_PRESET,
    PRESETS,
    SATURATION_ANCHOR,
    load_config_payload,
    render_json_report,
    render_markdown_report,
)
from ..services.analysis_service import analyze_branches


EXIT_OK = 0
EXIT_GATE_FAILED = 1
EXIT_ERROR = 2

VALID_FORMATS = ("text", "json", "markdown")
VALID_FAIL_ON = ("high", "medium", "gatekeeper", "none")

_RISK_LABELS: dict[str, str] = {
    "high": "HIGH (优先复核)",
    "medium": "MEDIUM (建议复核)",
    "low": "LOW (常规)",
}


def parse_ref_range(
    range_spec: str | None,
    *,
    base_ref: str | None = None,
    head_ref: str | None = None,
) -> tuple[str, str]:
    """Parse ``base..head``, ``base...head``, ``<base>``, or ``--base/--head`` into ``(base, head)``."""
    if range_spec and (base_ref or head_ref):
        raise ValueError("不能同时传入位置范围参数和 --base/--head 参数")
    if base_ref or head_ref:
        if not base_ref:
            raise ValueError("使用 --head 时必须同时提供 --base")
        return base_ref.strip(), (head_ref or "HEAD").strip()
    if not range_spec:
        raise ValueError("请提供提交范围（如 main..HEAD）或通过 --base / --head 指定基准与目标引用")

    raw = range_spec.strip()
    if not raw:
        raise ValueError("提交范围不能为空")

    if "..." in raw:
        base, head = raw.split("...", 1)
    elif ".." in raw:
        base, head = raw.split("..", 1)
    else:
        return raw, "HEAD"

    base = base.strip()
    head = head.strip() or "HEAD"
    if not base:
        raise ValueError(f"提交范围缺少基准引用 base: {range_spec}")
    if ".." in base or ".." in head:
        raise ValueError(f"无效的提交范围语法: {range_spec}")
    return base, head


def _resolve_cli_config(
    *,
    preset: str | None,
    config_path: Path | None,
    packs: list[str] | None,
    enable_rules: list[str] | None,
    disable_rules: list[str] | None,
) -> dict[str, Any] | None:
    payload: dict[str, Any] = {}
    if config_path is not None:
        if not config_path.is_file():
            raise ValueError(f"配置文件不存在: {config_path}")
        raw_loaded = load_config_payload(config_path=config_path) or {}
        if (
            isinstance(raw_loaded.get("config_snapshot"), dict)
            and "enabled_rules" not in raw_loaded
            and "rule_weights" not in raw_loaded
        ):
            payload.update(raw_loaded["config_snapshot"])
        else:
            payload.update(raw_loaded)

    if preset is not None:
        payload["preset"] = preset

    enable_list = list(enable_rules or [])
    disable_list = list(disable_rules or [])
    for rule_id in [*enable_list, *disable_list]:
        if rule_id not in RULE_ID_SET:
            raise ValueError(f"未知规则 ID: {rule_id}")

    if packs:
        payload["packs"] = list(dict.fromkeys(p.strip() for p in packs if p.strip()))
    # Defer L1-L5 normalization into analyze_branches so active_packs is resolved first.
    if enable_list:
        existing_enable = list(payload.get("enable_rules") or [])
        payload["enable_rules"] = list(dict.fromkeys([*existing_enable, *enable_list]))
    if disable_list:
        existing_disable = list(payload.get("disable_rules") or [])
        payload["disable_rules"] = list(dict.fromkeys([*existing_disable, *disable_list]))

    return payload or None


def evaluate_gate(
    report: dict[str, Any],
    *,
    fail_on: str,
    max_score: int | None = None,
) -> tuple[bool, list[str]]:
    """Evaluate CI gate rules against an audit report and return ``(passed, failure_reasons)``."""
    score = int(report.get("score") or 0)
    level = str(report.get("risk_level") or "low").lower()
    score_basis = report.get("score_basis") or {}
    gatekeeper_lift = bool(score_basis.get("gatekeeper_lift"))
    gatekeeper_rules = sorted(
        set(score_basis.get("gatekeeper_finding_rule_ids") or [])
        | set(score_basis.get("gatekeeper_structural_rule_ids") or [])
    )

    reasons: list[str] = []
    if fail_on == "high" and level == "high":
        if gatekeeper_lift:
            reasons.append(
                f"risk_level=high (Gatekeeper 一票抬升: {', '.join(gatekeeper_rules) or 'triggered'})"
            )
        else:
            reasons.append(f"risk_level=high (score={score}/100 >= high 阈值)")
    elif fail_on == "medium" and level in {"medium", "high"}:
        reasons.append(f"risk_level={level} (触发 --fail-on medium 门禁, score={score}/100)")
    elif fail_on == "gatekeeper" and gatekeeper_lift:
        reasons.append(f"Gatekeeper 一票抬升触发 ({', '.join(gatekeeper_rules) or 'triggered'})")

    if max_score is not None and score > max_score:
        reasons.append(f"score={score} 超过 --max-score={max_score}")

    return len(reasons) == 0, reasons


def _should_use_color(*, no_color: bool, stream: Any) -> bool:
    if no_color or os.environ.get("NO_COLOR"):
        return False
    return bool(getattr(stream, "isatty", lambda: False)())


def _paint(text: str, ansi_code: str, *, use_color: bool) -> str:
    if not use_color:
        return text
    return f"\033[{ansi_code}m{text}\033[0m"


def render_terminal_report(
    report: dict[str, Any],
    *,
    gate_passed: bool,
    gate_reasons: list[str],
    fail_on: str,
    max_score: int | None = None,
    show_outcomes: bool = False,
    use_color: bool = False,
) -> str:
    """Render a concise, scannable terminal audit summary for local devs and CI logs."""
    repo = str(report.get("repo") or "unknown")
    base_ref = str(report.get("base_ref") or "base")
    head_ref = str(report.get("head_ref") or "head")
    base_sha = str(report.get("base_sha") or "")[:7]
    head_sha = str(report.get("head_sha") or "")[:7]
    score = int(report.get("score") or 0)
    risk_level = str(report.get("risk_level") or "low").lower()
    score_basis = report.get("score_basis") or {}
    snapshot = report.get("config_snapshot") or {}
    summary = report.get("summary") or {}
    findings = report.get("findings") or []
    outcomes = report.get("rule_outcomes") or []

    level_color = {"high": "1;31", "medium": "1;33", "low": "1;32"}.get(risk_level, "1")
    level_label = _paint(_RISK_LABELS.get(risk_level, risk_level.upper()), level_color, use_color=use_color)

    gatekeeper_lift = bool(score_basis.get("gatekeeper_lift"))
    gatekeeper_rules = sorted(
        set(score_basis.get("gatekeeper_finding_rule_ids") or [])
        | set(score_basis.get("gatekeeper_structural_rule_ids") or [])
    )
    gk_text = (
        _paint(f"TRIGGERED ({', '.join(gatekeeper_rules)})", "1;31", use_color=use_color)
        if gatekeeper_lift
        else "none"
    )

    hit_count = sum(1 for item in outcomes if item.get("state") == "Hit")
    not_found_count = sum(1 for item in outcomes if item.get("state") == "NotFound")
    unanalyzed_items = [item for item in outcomes if item.get("state") == "Unanalyzed"]

    anchor = int(score_basis.get("saturation_anchor") or SATURATION_ANCHOR)
    lines: list[str] = [
        _paint(f"Prisk Code Audit  {repo}", "1;36", use_color=use_color),
        f"Range:      {base_ref} ({base_sha}) ... {head_ref} ({head_sha})  [three-dot committed snapshot]",
        f"Priority:   {score}/100  {level_label}  (risk pts {score_basis.get('earned_points', 0)}, anchor k={anchor})",
        f"Policy:     preset={snapshot.get('preset', DEFAULT_PRESET)}  digest={snapshot.get('config_digest', '')}  customized={bool(snapshot.get('customized'))}",
        f"Gatekeeper: {gk_text}",
        (
            f"Changes:    {summary.get('files_changed', 0)} files "
            f"(+{summary.get('additions', 0)} / -{summary.get('deletions', 0)})  "
            f"Rules: {hit_count} Hit / {not_found_count} NotFound / {len(unanalyzed_items)} Unanalyzed"
        ),
    ]

    active_packs = snapshot.get("active_packs") or []
    if active_packs:
        pack_src = str(snapshot.get("pack_resolution_source") or "auto")
        excl_count = int(snapshot.get("excluded_by_stack_count") or 0)
        unsupported = snapshot.get("detected_unsupported_deps") or []
        pack_line = f"Packs:      {', '.join(active_packs)}  [source={pack_src}, excluded_by_stack={excl_count}]"
        if unsupported:
            shown = ", ".join(unsupported[:6])
            suffix = f" (+{len(unsupported) - 6})" if len(unsupported) > 6 else ""
            pack_line += f"  unsupported_deps={shown}{suffix}"
        lines.append(pack_line)

    fw_res = summary.get("framework_resolution")
    if isinstance(fw_res, dict) and (
        fw_res.get("total_classes", 0) > 0 or str(fw_res.get("config_source") or "none") != "none"
    ):
        cfg_src = str(fw_res.get("config_source") or "none")
        cfg_label = "零配置自动模式" if cfg_src == "none" else cfg_src
        lines.append(
            "Framework:  "
            f"native={fw_res.get('native_resolved', 0)}  "
            f"auto={fw_res.get('auto_resolved', 0)}  "
            f"configured={fw_res.get('project_configured', 0)}  "
            f"unresolved={fw_res.get('unresolved', 0)}  "
            f"[config={cfg_label}]"
        )

    if findings:
        lines.append("")
        lines.append(_paint(f"Findings ({len(findings)}):", "1", use_color=use_color))
        for finding in findings:
            rule_id = str(finding.get("rule_id") or "")
            sev = str(finding.get("severity") or "medium").upper()
            sev_color = {"HIGH": "1;31", "MEDIUM": "1;33", "LOW": "36"}.get(sev, "1")
            badge = _paint(f"[{sev}]", sev_color, use_color=use_color)
            lines.append(f"  {badge} {rule_id} — {rule_name(rule_id)}")
            if finding.get("message"):
                lines.append(f"         {finding['message']}")
            if finding.get("suggested_action"):
                lines.append(f"         Action: {finding['suggested_action']}")
            evidence = finding.get("evidence") or []
            for ev in evidence[:5]:
                ev_path = ev.get("path") or "<unknown>"
                ev_lines = ",".join(str(x) for x in (ev.get("lines") or []))
                loc = f"{ev_path}:{ev_lines}" if ev_lines else str(ev_path)
                qual = ev.get("qualified_name") or ev.get("node_id") or ""
                suffix = f" ({qual})" if qual else ""
                lines.append(f"         at {loc}{suffix}")
            if len(evidence) > 5:
                lines.append(f"         ... (+{len(evidence) - 5} more evidence items)")
    else:
        lines.append("")
        lines.append("Findings (0): 未命中已启用规则（未发现不代表安全结论，请结合业务复核）。")

    if unanalyzed_items and not show_outcomes:
        lines.append("")
        lines.append(_paint(f"Unanalyzed ({len(unanalyzed_items)} — 无法分析不是通过):", "33", use_color=use_color))
        for item in unanalyzed_items[:8]:
            rid = str(item.get("rule_id") or "")
            reason_codes = sorted({str(r.get("reason") or "") for r in (item.get("reasons") or []) if r.get("reason")})
            reason_str = ", ".join(reason_codes) if reason_codes else "context_not_established"
            lines.append(f"  - {rid} ({rule_name(rid)}): {reason_str}")
        if len(unanalyzed_items) > 8:
            lines.append(f"  ... (+{len(unanalyzed_items) - 8} more; pass --show-outcomes to list all)")

    if show_outcomes and outcomes:
        lines.append("")
        lines.append(_paint(f"Rule Outcomes ({len(outcomes)}):", "1", use_color=use_color))
        for item in outcomes:
            rid = str(item.get("rule_id") or "")
            state = str(item.get("state") or "")
            reason_codes = sorted({str(r.get("reason") or "") for r in (item.get("reasons") or []) if r.get("reason")})
            note = f" [{', '.join(reason_codes)}]" if state == "Unanalyzed" and reason_codes else ""
            lines.append(f"  - {state:<10} {rid} ({rule_name(rid)}){note}")

    lines.append("")
    gate_spec = f"fail_on={fail_on}" + (f", max_score={max_score}" if max_score is not None else "")
    if gate_passed:
        verdict = _paint("PASS", "1;32", use_color=use_color)
        lines.append(f"Gate: {verdict} ({gate_spec})")
    else:
        verdict = _paint("FAIL", "1;31", use_color=use_color)
        lines.append(f"Gate: {verdict} ({gate_spec}) — {'; '.join(gate_reasons)}")

    return "\n".join(lines) + "\n"


def configure_parser(parser: argparse.ArgumentParser) -> argparse.ArgumentParser:
    parser.add_argument(
        "range_spec",
        nargs="?",
        default=None,
        help="Git 提交范围，支持 base..head、base...head 或单个 base（默认 head=HEAD；内部执行只读三点 Diff）",
    )
    parser.add_argument("--base", dest="base_ref", default=None, help="显式指定基准分支、Tag 或提交 SHA")
    parser.add_argument("--head", dest="head_ref", default=None, help="显式指定目标分支、Tag 或提交 SHA（默认 HEAD）")
    parser.add_argument(
        "--repo",
        type=Path,
        default=Path("."),
        help="本地 Git 仓库路径或其内部子目录（默认当前目录）",
    )
    parser.add_argument(
        "--preset",
        choices=sorted(PRESETS.keys()),
        default=None,
        help=f"评分预设（默认 {DEFAULT_PRESET}）",
    )
    parser.add_argument(
        "--config",
        type=Path,
        default=None,
        help="可选 JSON 策略文件（兼容 AuditConfig、config_snapshot 或导出的 JSON 报告）",
    )
    parser.add_argument(
        "--project-config",
        type=Path,
        default=None,
        help="可选项目框架配置文件（.prisk.toml 或含 [tool.prisk] 的 pyproject.toml；默认自动发现，零配置可用）",
    )
    parser.add_argument(
        "--pack",
        action="append",
        default=[],
        metavar="PACK_ID",
        help="显式指定激活的规则包 ID（覆盖自动探测，仍合并 always_on 与 requires 闭包，可重复）",
    )
    parser.add_argument(
        "--enable-rule",
        action="append",
        default=[],
        metavar="RULE_ID",
        help="在当前策略基础上额外启用指定规则（可重复）",
    )
    parser.add_argument(
        "--disable-rule",
        action="append",
        default=[],
        metavar="RULE_ID",
        help="在当前策略基础上禁用指定规则（可重复）",
    )
    parser.add_argument(
        "--format",
        choices=VALID_FORMATS,
        default="text",
        help="输出格式：text（默认终端摘要）、json 或 markdown",
    )
    parser.add_argument(
        "--output",
        type=Path,
        default=None,
        help="将完整报告写入指定文件（未指定时直接输出到 stdout）",
    )
    parser.add_argument(
        "--fail-on",
        choices=VALID_FAIL_ON,
        default="high",
        help="CI 门禁阻断条件（默认 high；命中条件时退出码为 1）",
    )
    parser.add_argument(
        "--max-score",
        type=int,
        default=None,
        help="可选附加分值上限（0..100），超过该分值时返回退出码 1",
    )
    parser.add_argument(
        "--show-outcomes",
        action="store_true",
        help="在 text 模式下展开全部规则三态终态清单",
    )
    parser.add_argument(
        "--no-color",
        action="store_true",
        help="禁用终端 ANSI 颜色输出（也自动响应 NO_COLOR 环境变量）",
    )
    return parser


def run_check(args: argparse.Namespace) -> int:
    try:
        if args.max_score is not None and not 0 <= args.max_score <= 100:
            raise ValueError("--max-score 必须在 0 到 100 之间")

        base_ref, head_ref = parse_ref_range(
            args.range_spec,
            base_ref=args.base_ref,
            head_ref=args.head_ref,
        )
        repo_root = resolve_repository_root(args.repo)
        config_payload = _resolve_cli_config(
            preset=args.preset,
            config_path=args.config,
            packs=args.pack,
            enable_rules=args.enable_rule,
            disable_rules=args.disable_rule,
        )
        report = analyze_branches(
            repo_root,
            base_ref,
            head_ref,
            config=config_payload,
            project_config_path=args.project_config,
            refresh=True,
        )
    except (ProjectError, ValueError, json.JSONDecodeError, OSError) as exc:
        print(f"prisk check error: {exc}", file=sys.stderr)
        return EXIT_ERROR

    gate_passed, gate_reasons = evaluate_gate(
        report,
        fail_on=args.fail_on,
        max_score=args.max_score,
    )

    if args.format == "json":
        rendered = render_json_report(report)
    elif args.format == "markdown":
        rendered = render_markdown_report(report)
    else:
        use_color = False if args.output is not None else _should_use_color(no_color=args.no_color, stream=sys.stdout)
        rendered = render_terminal_report(
            report,
            gate_passed=gate_passed,
            gate_reasons=gate_reasons,
            fail_on=args.fail_on,
            max_score=args.max_score,
            show_outcomes=bool(args.show_outcomes),
            use_color=use_color,
        )

    if args.output is not None:
        try:
            args.output.parent.mkdir(parents=True, exist_ok=True)
            args.output.write_text(rendered, encoding="utf-8")
        except OSError as exc:
            print(f"prisk check error: 无法写入报告文件 {args.output}: {exc}", file=sys.stderr)
            return EXIT_ERROR
        verdict = "PASS" if gate_passed else f"FAIL ({'; '.join(gate_reasons)})"
        print(
            f"Prisk report written to {args.output} "
            f"[score={report.get('score', 0)}/100, risk={report.get('risk_level', 'low')}, gate={verdict}]"
        )
    else:
        sys.stdout.write(rendered)

    return EXIT_OK if gate_passed else EXIT_GATE_FAILED


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="prisk check",
        description="对本地 Git 仓库的 base..head 已提交变更执行只读结构审计与 CI 门禁检查",
    )
    return configure_parser(parser)


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    return run_check(args)
