"""Manifest for the Django Rule Pack (12 active rules, 2 GatekeeperHooks)."""

from __future__ import annotations

from typing import Any

from ...core.base import run_file_collectors
from ...core.contracts import (
    CollectorBatchResult,
    PackCollectorSpec,
    PackManifest,
    RuntimeRuleBinding,
)
from .migrations import DJANGO_MIGRATION_COLLECTORS, DjangoDestructiveMigrationHook
from .models import DJANGO_MODEL_FILE_COLLECTORS, RAW_SQL_RULE_ID, collect_django_raw_sql
from .settings import DJANGO_SETTINGS_COLLECTORS, DrfGlobalPermissionHook
from .signals import DJANGO_SIGNAL_COLLECTORS
from .urls import DJANGO_URL_COLLECTORS


_FILE_COLLECTORS = {
    **DJANGO_MODEL_FILE_COLLECTORS,
    **DJANGO_MIGRATION_COLLECTORS,
    **DJANGO_SIGNAL_COLLECTORS,
    **DJANGO_URL_COLLECTORS,
    **DJANGO_SETTINGS_COLLECTORS,
}


def _collect_django_pack(
    structure_record: dict[str, Any],
    enabled: set[str],
    *,
    rule_thresholds: dict[str, dict[str, Any]] | None = None,
) -> CollectorBatchResult:
    _ = rule_thresholds
    findings, gaps, traces = run_file_collectors(structure_record, enabled, _FILE_COLLECTORS)
    if RAW_SQL_RULE_ID in enabled:
        raw_findings, raw_gaps, raw_trace = collect_django_raw_sql(structure_record, enabled)
        findings.extend(raw_findings)
        gaps.extend(raw_gaps)
        traces[RAW_SQL_RULE_ID] = raw_trace
    return CollectorBatchResult(findings=findings, gaps=gaps, traces=traces)


DJANGO_PACK_MANIFEST = PackManifest(
    pack_id="django",
    display_name="Django 核心与迁移",
    description="Django URL 路由、CSRF、ORM 原生 SQL、模型迁移完整性、信号与全局安全配置规则。",
    always_on=False,
    requires=(),
    pypi_packages=("django",),
    import_markers=("django",),
    bindings=(
        RuntimeRuleBinding(
            rule_id="api.django_url_pattern_changed",
            suggested_action="复核路由删除或路径/视图/名称变更是否影响外部 API 契约，确认是否需要重定向或发布说明。纯新增路由不触发本规则。",
        ),
        RuntimeRuleBinding(
            rule_id="auth.django_csrf_exempt_added",
            suggested_action="复核豁免是否有意、方法是否改状态，以及是否还有其他来源校验。命中不表示跨站请求已发生。",
        ),
        RuntimeRuleBinding(
            rule_id="data.django_raw_sql_execution",
            suggested_action="复核调用位于迁移、管理命令还是请求处理，以及参数是序列还是拼进字符串。命中不是注入已经发生。",
        ),
        RuntimeRuleBinding(
            rule_id="data.django_destructive_migration",
            suggested_action="复核迁移依赖、数据备份与是否另有数据迁移。命中不表示生产库已丢数据。",
        ),
        RuntimeRuleBinding(
            rule_id="data.django_non_null_constraint_tightened",
            suggested_action="复核 default= 是否覆盖已有行，以及后端差异。看见 default= 记 NotFound。命中不表示迁移已失败。",
        ),
        RuntimeRuleBinding(
            rule_id="data.django_signal_receiver_leak",
            suggested_action="复核接收器是函数还是绑定方法，以及连接是否在 ready()。命中不表示已重复执行。",
        ),
        RuntimeRuleBinding(
            rule_id="data.django_field_rename_without_db_column",
            suggested_action="复核生成的迁移是 RenameField 还是 RemoveField+AddField。命中不表示列数据已丢失。",
        ),
        RuntimeRuleBinding(
            rule_id="data.django_irreversible_migration",
            suggested_action="为 RunPython 补充 reverse_code（如 RunPython.noop 或逆向回滚函数）或为 RunSQL 补充 reverse_sql，确保发布可回滚。",
        ),
        RuntimeRuleBinding(
            rule_id="data.django_unique_constraint_added",
            suggested_action="上线前先核查生产表是否存在重复历史数据，并评估大表创建唯一索引的锁表窗口或并发建索引方案。",
        ),
        RuntimeRuleBinding(
            rule_id="data.django_cascade_delete_introduced",
            suggested_action="确认将外键删除保护策略改为 CASCADE 是否有意，防止删除父记录时意外级联清除关联业务数据。",
        ),
        RuntimeRuleBinding(
            rule_id="config.django_sensitive_settings_changed",
            suggested_action="复核该文件是开发默认还是生产模块。收紧方向不生成 Finding。命中不表示密钥已泄露。",
        ),
        RuntimeRuleBinding(
            rule_id="config.drf_global_settings_weakened",
            suggested_action="复核 REST_FRAMEWORK 全局默认权限/认证/限流/分页及 CORS_ALLOW_ALL_ORIGINS 放宽是否仅限本地开发环境，避免影响生产全站接口。",
        ),
    ),
    collectors=(PackCollectorSpec(name="django", collector=_collect_django_pack),),
    gatekeeper_hooks=(
        DjangoDestructiveMigrationHook(),
        DrfGlobalPermissionHook(),
    ),
)
