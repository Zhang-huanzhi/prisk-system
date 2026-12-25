"""Manifest for the Pydantic Rule Pack (5 active rules)."""

from __future__ import annotations

from typing import Any

from ...core.base import run_file_collectors
from ...core.contracts import (
    CollectorBatchResult,
    PackCollectorSpec,
    PackManifest,
    RuntimeRuleBinding,
)
from .models import PYDANTIC_MODEL_COLLECTORS
from .settings import PYDANTIC_SETTINGS_COLLECTORS
from .validators import PYDANTIC_VALIDATOR_COLLECTORS


_FILE_COLLECTORS = {
    **PYDANTIC_MODEL_COLLECTORS,
    **PYDANTIC_VALIDATOR_COLLECTORS,
    **PYDANTIC_SETTINGS_COLLECTORS,
}


def _collect_pydantic_pack(
    structure_record: dict[str, Any],
    enabled: set[str],
    *,
    rule_thresholds: dict[str, dict[str, Any]] | None = None,
) -> CollectorBatchResult:
    _ = rule_thresholds
    findings, gaps, traces = run_file_collectors(structure_record, enabled, _FILE_COLLECTORS)
    return CollectorBatchResult(findings=findings, gaps=gaps, traces=traces)


PYDANTIC_PACK_MANIFEST = PackManifest(
    pack_id="pydantic",
    display_name="Pydantic 模型与配置校验",
    description="Pydantic BaseModel 契约兼容性、响应模型敏感字段暴露、校验器/Field 约束弱化与 BaseSettings 安全默认值规则。",
    always_on=False,
    requires=(),
    pypi_packages=("pydantic", "pydantic-settings"),
    import_markers=("pydantic", "pydantic_settings"),
    bindings=(
        RuntimeRuleBinding(
            rule_id="api.pydantic_required_field_added",
            suggested_action="为新增请求模型字段提供向后兼容默认值或 default_factory，并在确需必填时同步通知调用方与 API 文档。",
        ),
        RuntimeRuleBinding(
            rule_id="api.pydantic_field_removed_or_type_changed",
            suggested_action="复核该 BaseModel 是否作为外部请求/响应契约使用，确认删除字段或变更类型是否需要兼容过渡期。",
        ),
        RuntimeRuleBinding(
            rule_id="auth.pydantic_sensitive_field_exposed",
            suggested_action="从响应模型中移除密码/密钥/Token 等敏感字段，或显式配置 Field(exclude=True) 防止序列化泄露。",
        ),
        RuntimeRuleBinding(
            rule_id="api.pydantic_validator_removed_or_weakened",
            suggested_action="复核被移除的 validator 或放宽的 Field 边界约束是否有下游替代校验，防止非法/超长输入穿透业务层。",
        ),
        RuntimeRuleBinding(
            rule_id="config.pydantic_settings_weakened",
            suggested_action="确保 BaseSettings 生产默认值为安全收紧态（关闭 debug、开启 cookie_secure、禁止硬编码默认密钥或通配跨域），仅在本地环境变量中覆盖开发配置。",
        ),
    ),
    collectors=(PackCollectorSpec(name="pydantic", collector=_collect_pydantic_pack),),
    gatekeeper_hooks=(),
)
