"""Manifest for the FastAPI Rule Pack (7 active rules, 1 GatekeeperHook)."""

from __future__ import annotations

from typing import Any

from ...core.base import run_file_collectors
from ...core.contracts import (
    CollectorBatchResult,
    PackCollectorSpec,
    PackManifest,
    RuntimeRuleBinding,
)
from .dependencies import FASTAPI_DEPENDENCY_COLLECTORS, FastapiAuthDependencyRemovedHook
from .middleware import FASTAPI_MIDDLEWARE_COLLECTORS
from .response_model import FASTAPI_RESPONSE_MODEL_COLLECTORS
from .routes import FASTAPI_ROUTE_COLLECTORS


_FILE_COLLECTORS = {
    **FASTAPI_DEPENDENCY_COLLECTORS,
    **FASTAPI_ROUTE_COLLECTORS,
    **FASTAPI_RESPONSE_MODEL_COLLECTORS,
    **FASTAPI_MIDDLEWARE_COLLECTORS,
}


def _collect_fastapi_pack(
    structure_record: dict[str, Any],
    enabled: set[str],
    *,
    rule_thresholds: dict[str, dict[str, Any]] | None = None,
) -> CollectorBatchResult:
    _ = rule_thresholds
    findings, gaps, traces = run_file_collectors(structure_record, enabled, _FILE_COLLECTORS)
    return CollectorBatchResult(findings=findings, gaps=gaps, traces=traces)


FASTAPI_PACK_MANIFEST = PackManifest(
    pack_id="fastapi",
    display_name="FastAPI Web 路由与依赖注入",
    description="FastAPI 路由契约、鉴权依赖注入、response_model 出参裁剪、异步事件循环阻塞、CORS 与中间件挂载规则。",
    always_on=False,
    requires=(),
    pypi_packages=("fastapi",),
    import_markers=("fastapi",),
    bindings=(
        RuntimeRuleBinding(
            rule_id="auth.fastapi_auth_dependency_removed",
            suggested_action="复核该 FastAPI 端点是否已迁至 APIRouter 级 dependencies 或全局鉴权中间件，确认移出或降级鉴权依赖是否有意。",
        ),
        RuntimeRuleBinding(
            rule_id="auth.fastapi_router_dependencies_weakened",
            suggested_action="复核 APIRouter / include_router 被移除的路由级依赖是否已下沉到各子端点或由网关/中间件兜底。",
        ),
        RuntimeRuleBinding(
            rule_id="api.fastapi_route_contract_changed",
            suggested_action="复核路由路径、HTTP 方法或请求参数变化是否影响外部客户端，确认是否需要版本兼容、默认值或发布说明。",
        ),
        RuntimeRuleBinding(
            rule_id="api.fastapi_response_model_removed",
            suggested_action="保留显式 response_model（含泛型响应模型）或强类型出参模型注解，防止底层 ORM/内部敏感字段意外序列化暴露。",
        ),
        RuntimeRuleBinding(
            rule_id="code.fastapi_blocking_call_in_async_route",
            suggested_action="将 async def 路由内的同步阻塞 I/O 或 sleep 替换为异步客户端/asyncio.sleep，或改用同步 def 端点由线程池执行。",
        ),
        RuntimeRuleBinding(
            rule_id="config.fastapi_cors_wildcard_credentials",
            suggested_action="将 CORSMiddleware 的 allow_origins 收紧为显式受信域名白名单，或在确需公开匿名访问时关闭 allow_credentials。",
        ),
        RuntimeRuleBinding(
            rule_id="api.fastapi_router_or_middleware_removed",
            suggested_action="复核被移除的 include_router / 中间件或变更后的 prefix 是否有意，确认不影响对外接口路径与全局安全/观测中间件。",
        ),
    ),
    collectors=(PackCollectorSpec(name="fastapi", collector=_collect_fastapi_pack),),
    gatekeeper_hooks=(FastapiAuthDependencyRemovedHook(),),
)
