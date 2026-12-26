"""Manifest for the Alembic Rule Pack (4 active rules, 1 GatekeeperHook)."""

from __future__ import annotations

from typing import Any

from ...core.base import run_file_collectors
from ...core.contracts import (
    CollectorBatchResult,
    PackCollectorSpec,
    PackManifest,
    RuntimeRuleBinding,
)
from .migrations import ALEMBIC_MIGRATION_COLLECTORS, AlembicDestructiveMigrationHook


def _collect_alembic_pack(
    structure_record: dict[str, Any],
    enabled: set[str],
    *,
    rule_thresholds: dict[str, dict[str, Any]] | None = None,
) -> CollectorBatchResult:
    _ = rule_thresholds
    findings, gaps, traces = run_file_collectors(structure_record, enabled, ALEMBIC_MIGRATION_COLLECTORS)
    return CollectorBatchResult(findings=findings, gaps=gaps, traces=traces)


ALEMBIC_PACK_MANIFEST = PackManifest(
    pack_id="alembic",
    display_name="Alembic 数据库迁移",
    description="Alembic 迁移脚本破坏性删表/删列门禁、不可逆 downgrade 函数、非空约束收紧及原生 SQL / 唯一索引锁表规则。",
    always_on=False,
    requires=(),
    pypi_packages=("alembic",),
    import_markers=("alembic",),
    bindings=(
        RuntimeRuleBinding(
            rule_id="data.alembic_destructive_migration",
            suggested_action="确认已完成生产备份并采用先停读写再删列的滚动发布策略，避免旧版本实例访问已删除表/列导致线上故障。",
        ),
        RuntimeRuleBinding(
            rule_id="data.alembic_irreversible_migration",
            suggested_action="在 downgrade() 中补齐对称回滚操作，或在确属不可逆数据变更时记录备份与应急回退预案。",
        ),
        RuntimeRuleBinding(
            rule_id="data.alembic_non_null_constraint_tightened",
            suggested_action="为新增或收紧的 NOT NULL 列配置 server_default，或拆分为先加可空列、回填历史数据后再收紧约束的两步迁移。",
        ),
        RuntimeRuleBinding(
            rule_id="data.alembic_raw_sql_or_unique_lock",
            suggested_action="人工复核 op.execute 原生 SQL 的幂等性与锁范围；对已有表创建唯一索引/约束前先排查重复数据并评估在线建索引（如 CONCURRENTLY）窗口。",
        ),
    ),
    collectors=(PackCollectorSpec(name="alembic", collector=_collect_alembic_pack),),
    gatekeeper_hooks=(AlembicDestructiveMigrationHook(),),
)
