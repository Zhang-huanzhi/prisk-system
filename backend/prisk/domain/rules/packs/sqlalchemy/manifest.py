"""Manifest for the SQLAlchemy Rule Pack (5 active rules)."""

from __future__ import annotations

from typing import Any

from ...core.base import run_file_collectors
from ...core.contracts import (
    CollectorBatchResult,
    PackCollectorSpec,
    PackManifest,
    RuntimeRuleBinding,
)
from .constraints import SQLALCHEMY_CONSTRAINT_COLLECTORS
from .models import SQLALCHEMY_MODEL_COLLECTORS
from .queries import SQLALCHEMY_QUERY_COLLECTORS


_FILE_COLLECTORS = {
    **SQLALCHEMY_QUERY_COLLECTORS,
    **SQLALCHEMY_CONSTRAINT_COLLECTORS,
    **SQLALCHEMY_MODEL_COLLECTORS,
}


def _collect_sqlalchemy_pack(
    structure_record: dict[str, Any],
    enabled: set[str],
    *,
    rule_thresholds: dict[str, dict[str, Any]] | None = None,
) -> CollectorBatchResult:
    _ = rule_thresholds
    findings, gaps, traces = run_file_collectors(structure_record, enabled, _FILE_COLLECTORS)
    return CollectorBatchResult(findings=findings, gaps=gaps, traces=traces)


SQLALCHEMY_PACK_MANIFEST = PackManifest(
    pack_id="sqlalchemy",
    display_name="SQLAlchemy ORM 与数据访问",
    description="SQLAlchemy 1.4/2.0 动态原生 SQL 注入、ORM 列非空收紧、外键级联删除、唯一约束新增及列删除/改名兼容规则。",
    always_on=False,
    requires=(),
    pypi_packages=("sqlalchemy",),
    import_markers=("sqlalchemy",),
    bindings=(
        RuntimeRuleBinding(
            rule_id="data.sqlalchemy_raw_sql_execution",
            suggested_action="改用 SQLAlchemy 参数绑定（text('... :param') + params 字典）或 ORM select()/where() 表达式，避免将外部输入直接拼接进 SQL 字符串。",
        ),
        RuntimeRuleBinding(
            rule_id="data.sqlalchemy_non_null_tightened",
            suggested_action="为新增或收紧的非空列补充数据库级 server_default，或采用先加可空列 → 回填历史数据 → 再加 NOT NULL 的两阶段迁移方案。",
        ),
        RuntimeRuleBinding(
            rule_id="data.sqlalchemy_cascade_delete_introduced",
            suggested_action="确认将外键删除策略设为 CASCADE 是否有意，核实父记录删除时是否允许自动级联清理全部关联子表数据。",
        ),
        RuntimeRuleBinding(
            rule_id="data.sqlalchemy_unique_constraint_added",
            suggested_action="上线前核查生产表是否存在重复历史数据，并评估大表创建唯一索引的锁表窗口或并发建索引方案。",
        ),
        RuntimeRuleBinding(
            rule_id="data.sqlalchemy_column_removed_or_renamed",
            suggested_action="若仅重命名 Python 属性，请通过 mapped_column('old_name', ...) 保留原数据库列名；若确需删列，请确认滚动发布期间旧版本代码不再读取该列。",
        ),
    ),
    collectors=(PackCollectorSpec(name="sqlalchemy", collector=_collect_sqlalchemy_pack),),
    gatekeeper_hooks=(),
)
