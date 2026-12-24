"""Manifest for the Django REST Framework Rule Pack (11 active rules, requires django, 1 GatekeeperHook)."""

from __future__ import annotations

from typing import Any

from ...core.base import run_file_collectors
from ...core.contracts import (
    CollectorBatchResult,
    PackCollectorSpec,
    PackManifest,
    RuntimeRuleBinding,
)
from .api import DRF_API_COLLECTORS
from .auth import DRF_AUTH_COLLECTORS, DrfPermissionPolicyHook
from .serializers import DRF_SERIALIZER_COLLECTORS


_FILE_COLLECTORS = {
    **DRF_API_COLLECTORS,
    **DRF_AUTH_COLLECTORS,
    **DRF_SERIALIZER_COLLECTORS,
}


def _collect_drf_pack(
    structure_record: dict[str, Any],
    enabled: set[str],
    *,
    rule_thresholds: dict[str, dict[str, Any]] | None = None,
) -> CollectorBatchResult:
    _ = rule_thresholds
    findings, gaps, traces = run_file_collectors(structure_record, enabled, _FILE_COLLECTORS)
    return CollectorBatchResult(findings=findings, gaps=gaps, traces=traces)


DRF_PACK_MANIFEST = PackManifest(
    pack_id="drf",
    display_name="Django REST Framework",
    description="DRF ViewSet、Serializer、权限/认证/限流策略与查询集收紧规则。",
    always_on=False,
    requires=("django",),
    pypi_packages=("djangorestframework",),
    import_markers=("rest_framework",),
    bindings=(
        RuntimeRuleBinding(
            rule_id="api.drf_viewset_action_changed",
            suggested_action="复核 router 是否登记该类，以及动作集合变化是否有意。命中不表示 URL 已变。",
        ),
        RuntimeRuleBinding(
            rule_id="api.drf_public_parameter_added",
            suggested_action="复核路由登记、partial 更新与发布说明。命中不表示线上客户端已失败。",
        ),
        RuntimeRuleBinding(
            rule_id="api.drf_public_parameter_removed",
            suggested_action="复核发布说明与继承链。命中不表示客户端已失败。",
        ),
        RuntimeRuleBinding(
            rule_id="api.drf_serializer_fields_all_exposed",
            suggested_action="将 Meta.fields = '__all__' 或空 Meta.exclude 改为显式字段白名单，防止后续模型新增敏感字段被自动暴露或批量赋值。",
        ),
        RuntimeRuleBinding(
            rule_id="api.drf_pagination_disabled",
            suggested_action="复核该列表视图结果集规模是否有硬性上限，建议保留全局分页或配置受控分页类以防大表全量拉取导致 OOM。",
        ),
        RuntimeRuleBinding(
            rule_id="auth.drf_permission_decorator_removed",
            suggested_action="复核装饰器是否改成类属性、全局默认权限，以及该视图是否挂在 URL 上。命中不表示请求已越权。",
        ),
        RuntimeRuleBinding(
            rule_id="auth.drf_permission_policy_downgrade",
            suggested_action="复核全局默认与继承来的权限，以及该视图或 @action 是否对外公开。命中不表示请求已匿名可写。",
        ),
        RuntimeRuleBinding(
            rule_id="auth.drf_queryset_scope_tighten_bypassed",
            suggested_action="复核父类实现、permission_classes，以及该视图是否挂在路由上。命中不表示行已对外可见。",
        ),
        RuntimeRuleBinding(
            rule_id="auth.drf_authentication_bypassed",
            suggested_action="复核清空 authentication_classes 是否有意（切勿仅因绕过 CSRF 而关闭认证），并确认接口的公开访问与权限边界。",
        ),
        RuntimeRuleBinding(
            rule_id="auth.drf_throttle_bypassed",
            suggested_action="复核清空 throttle_classes 是否有网关层限流兜底，防止公开或高成本接口被暴力探测或刷爆资源。",
        ),
        RuntimeRuleBinding(
            rule_id="auth.drf_serializer_readonly_relaxed",
            suggested_action="复核被撤销只读保护的字段是否允许客户端通过 POST/PUT/PATCH 直接写入，防止对象属性级越权（BOPLA/Mass Assignment）。",
        ),
    ),
    collectors=(PackCollectorSpec(name="drf", collector=_collect_drf_pack),),
    gatekeeper_hooks=(DrfPermissionPolicyHook(),),
)
