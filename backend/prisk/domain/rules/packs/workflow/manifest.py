"""Manifest for the always-on workflow collaboration Rule Pack (1 active rule)."""

from __future__ import annotations

from typing import Any

from ...core.contracts import (
    CollectorBatchResult,
    PackCollectorSpec,
    PackManifest,
    RuntimeRuleBinding,
)
from .test_collaboration import (
    COLLABORATION_RULE_ID,
    collaboration_terminal,
    collect_workflow_findings,
)


def _collect_workflow_pack(
    structure_record: dict[str, Any],
    enabled: set[str],
    *,
    rule_thresholds: dict[str, dict[str, Any]] | None = None,
) -> CollectorBatchResult:
    _ = rule_thresholds
    if COLLABORATION_RULE_ID not in enabled:
        return CollectorBatchResult(findings=[], gaps=[], traces={})
    finding, gaps = collect_workflow_findings(structure_record, enabled)
    findings = [finding] if finding is not None else []
    terminal = collaboration_terminal(structure_record, finding, gaps)
    return CollectorBatchResult(
        findings=findings,
        gaps=list(gaps),
        traces={},
        workflow_terminals={COLLABORATION_RULE_ID: terminal},
        summary_flags={"test_collaboration": finding is not None},
    )


WORKFLOW_PACK_MANIFEST = PackManifest(
    pack_id="workflow",
    display_name="过程协同规则包",
    description="PR 级生产代码与测试变更协同提示规则（always_on）。",
    always_on=True,
    requires=(),
    pypi_packages=(),
    import_markers=(),
    bindings=(
        RuntimeRuleBinding(
            rule_id=COLLABORATION_RULE_ID,
            suggested_action="复核这些生产代码路径是否仍有相应测试计划。本规则不判断已有测试是否足够。",
        ),
    ),
    collectors=(PackCollectorSpec(name="workflow", collector=_collect_workflow_pack),),
    gatekeeper_hooks=(),
)
