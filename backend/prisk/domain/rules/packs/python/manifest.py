"""Manifest for the always-on Python language Rule Pack (12 active rules)."""

from __future__ import annotations

from typing import Any

from ...core.base import REASON_DETAILS, run_file_collectors
from ...core.contracts import (
    CollectorBatchResult,
    PackCollectorSpec,
    PackManifest,
    RuleParamSpec,
    RuntimeRuleBinding,
)
from .quality import PYTHON_QUALITY_COLLECTORS, SMELL_TRACE_RULE_IDS, collect_code_smell_findings
from .security import PYTHON_SECURITY_COLLECTORS


_EXTRA_COLLECTORS = {
    **PYTHON_QUALITY_COLLECTORS,
    **PYTHON_SECURITY_COLLECTORS,
}


def _collect_python_pack(
    structure_record: dict[str, Any],
    enabled: set[str],
    *,
    rule_thresholds: dict[str, dict[str, Any]] | None = None,
) -> CollectorBatchResult:
    smell_findings, smell_gaps, smell_trace = collect_code_smell_findings(
        structure_record,
        enabled,
        rule_thresholds=rule_thresholds,
    )
    # Preserve smell_trace semantics: normalize trace-level gap reasons to REASON_DETAILS
    # without altering summary.unanalyzed (smell_gaps) or parse_failures in core.engine.
    normalized_smell_trace: dict[str, dict[str, Any]] = {}
    for rule_id, info in smell_trace.items():
        if rule_id in SMELL_TRACE_RULE_IDS:
            raw_gaps = info.get("gaps") or []
            normalized_gaps = [
                {**gap, "reason": REASON_DETAILS} if isinstance(gap, dict) else gap
                for gap in raw_gaps
            ]
            normalized_smell_trace[rule_id] = {
                "examined": info.get("examined", 0),
                "gaps": normalized_gaps,
            }
        else:
            normalized_smell_trace[rule_id] = info

    extra_findings, extra_gaps, extra_trace = run_file_collectors(
        structure_record,
        enabled,
        _EXTRA_COLLECTORS,
    )
    return CollectorBatchResult(
        findings=[*smell_findings, *extra_findings],
        gaps=[*smell_gaps, *extra_gaps],
        traces={**normalized_smell_trace, **extra_trace},
    )


PYTHON_PACK_MANIFEST = PackManifest(
    pack_id="python",
    display_name="Python 通用代码与安全",
    description="Python 语言级通用质量、可靠性与安全基线规则（always_on）。",
    always_on=True,
    requires=(),
    pypi_packages=(),
    import_markers=(),
    bindings=(
        RuntimeRuleBinding(
            rule_id="code.swallowed_exception",
            suggested_action="复核该分支是否应记录、恢复或重新抛出，并确认忽略是否明确。",
        ),
        RuntimeRuleBinding(
            rule_id="code.bare_exception",
            suggested_action="复核捕获范围、处理体和执行边界；裸 except 与 BaseException 会捕获 KeyboardInterrupt 和 SystemExit。",
        ),
        RuntimeRuleBinding(
            rule_id="code.dynamic_execution",
            suggested_action="复核动态代码的来源和调用绑定。",
        ),
        RuntimeRuleBinding(
            rule_id="code.unmanaged_open",
            suggested_action="复核该 open 是否应由 with 关闭，或是否已有明确的关闭路径。",
        ),
        RuntimeRuleBinding(
            rule_id="code.deep_control_flow",
            suggested_action="复核该嵌套是否应拆分；默认深度阈值为 4，可在运行时配置 rule_thresholds.max_depth（范围 2..10）调整。",
            params=(RuleParamSpec(name="max_depth", value_type=int, min_value=2, max_value=10, default_value=4),),
        ),
        RuntimeRuleBinding(
            rule_id="code.hardcoded_secret",
            suggested_action="复核该字面量是示例、测试夹具还是应移出仓库的秘密；命中不是秘密已确认。",
            params=(RuleParamSpec(name="min_length", value_type=int, min_value=4, max_value=32, default_value=8),),
        ),
        RuntimeRuleBinding(
            rule_id="code.global_mutable_state",
            suggested_action="已自动过滤 Django/DRF 声明式类属性、Meta 与迁移容器；复核此共享可变绑定或 global 语句是否跨请求串扰。",
            enabled_by_default=True,
        ),
        RuntimeRuleBinding(
            rule_id="code.assert_in_production",
            suggested_action="复核该 assert 是否承担业务或权限校验，生产环境优化模式（python -O）下会被跳过。命中不表示优化已开启。",
        ),
        RuntimeRuleBinding(
            rule_id="code.mutable_default_argument",
            suggested_action="复核默认参数是否在函数调用间共享状态并引发串扰，建议使用 None 作为默认值并在函数体内初始化。命中不表示已发生串扰。",
        ),
        RuntimeRuleBinding(
            rule_id="code.http_request_without_timeout",
            suggested_action="为外部 HTTP 请求显式配置合理的连接与读取超时（如 timeout=(3, 10)），防止上游阻塞耗尽后端 Worker。",
        ),
        RuntimeRuleBinding(
            rule_id="code.tls_verification_disabled",
            suggested_action="移除 verify=False / CERT_NONE / check_hostname=False 等禁用证书校验配置；如需信任内网证书，请配置显式 CA 证书路径。",
        ),
        RuntimeRuleBinding(
            rule_id="code.unsafe_subprocess_or_deserialization",
            suggested_action="避免 shell=True、os.system 与 pickle/不安全 yaml.load；改用参数列表 subprocess.run([...], shell=False) 及 JSON / yaml.safe_load。",
        ),
    ),
    collectors=(PackCollectorSpec(name="python", collector=_collect_python_pack),),
    gatekeeper_hooks=(),
)
