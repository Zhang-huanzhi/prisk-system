"""Pydantic v2 request, response, and unified error schemas for the Prisk /api/v1 layer."""

from __future__ import annotations

from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator


# ---------------------------------------------------------------------------
# Unified Error Schemas
# ---------------------------------------------------------------------------


class ApiErrorDetail(BaseModel):
    """Granular validation or diagnostic detail entry attached to an API error."""

    model_config = ConfigDict(extra="allow")

    loc: str | None = Field(default=None, description="出错字段路径，例如 body.path")
    message: str = Field(..., description="面向开发者的错误详情")
    type: str | None = Field(default=None, description="机器可读的校验错误类型")


class ApiErrorBody(BaseModel):
    """Canonical structured error body returned by all /api/v1 error responses."""

    code: str = Field(..., description="稳定机器可读错误码，例如 validation_error / ref_not_found")
    message: str = Field(..., description="面向调用方的中文或诊断错误说明")
    status: int = Field(..., ge=400, le=599, description="对应的 HTTP 状态码")
    details: list[ApiErrorDetail] = Field(default_factory=list, description="可选结构化错误明细列表")


class ErrorResponse(BaseModel):
    """Top-level unified error envelope."""

    error: ApiErrorBody


# ---------------------------------------------------------------------------
# Request Schemas
# ---------------------------------------------------------------------------


class ThresholdsModel(BaseModel):
    """Review priority score thresholds separating low / medium / high levels."""

    medium: int = Field(..., ge=0, le=99, description="建议复核（medium）起始分值，需小于 high")
    high: int = Field(..., ge=1, le=100, description="优先复核（high）起始分值，需大于 medium")

    @model_validator(mode="after")
    def validate_order(self) -> ThresholdsModel:
        if self.medium >= self.high:
            raise ValueError("风险阈值需满足 0 ≤ medium < high ≤ 100")
        return self


class AuditConfigRequest(BaseModel):
    """Runtime audit configuration override payload."""

    model_config = ConfigDict(extra="ignore")

    preset: str | None = Field(default=None, description="预设名称：balanced / security_focus / release_migration / daily_review")
    packs: list[str] | None = Field(default=None, description="显式激活的规则包 ID 列表（L1 优先级最高，仍合并 always_on 与 requires 闭包）")
    enabled_rules: list[str] | None = Field(default=None, description="启用的规则 ID 列表")
    enable_rules: list[str] | None = Field(default=None, description="增量启用的规则 ID 列表（L4；若不在 active_packs 内则返回 HTTP 400）")
    disable_rules: list[str] | None = Field(default=None, description="增量禁用的规则 ID 列表（L4）")
    rule_weights: dict[str, int] | None = Field(default=None, description="规则权重覆盖（每条规则 0..5）")
    thresholds: ThresholdsModel | None = Field(default=None, description="复核优先级分段阈值覆盖")
    rule_thresholds: dict[str, dict[str, Any]] | None = Field(default=None, description="规则内部参数阈值覆盖")

    @field_validator("rule_weights")
    @classmethod
    def validate_rule_weights(cls, value: dict[str, int] | None) -> dict[str, int] | None:
        if value is None:
            return None
        for rule_id, weight in value.items():
            if isinstance(weight, bool) or not 0 <= weight <= 5:
                raise ValueError(f"规则权重必须是 0 到 5 的整数: {rule_id}={weight}")
        return value

    def to_domain_dict(self) -> dict[str, Any]:
        return self.model_dump(exclude_none=True)


class ProjectLoadRequest(BaseModel):
    """Register and inspect a local Git working tree root."""

    path: str = Field(..., min_length=1, description="本地 Git 仓库工作树根目录绝对路径")


class BranchAnalysisRequest(BaseModel):
    """Execute a read-only three-dot diff analysis between two committed Git refs."""

    project_id: str = Field(..., min_length=1, description="通过 /api/v1/projects/load 获得的本地项目 ID")
    base_ref: str = Field(..., min_length=1, description="基准分支名、Tag 或提交 SHA")
    head_ref: str = Field(..., min_length=1, description="目标分支名、Tag 或提交 SHA")
    config: AuditConfigRequest | None = Field(default=None, description="可选运行时配置覆盖")
    refresh: bool = Field(default=False, description="是否绕过快照缓存强制执行 Tier 0 全量分析")


class SampleAnalyzeRequest(BaseModel):
    """Re-evaluate a curated offline sample PR under an optional runtime configuration."""

    config: AuditConfigRequest | None = Field(default=None, description="可选运行时配置覆盖")


class ReportExportRequest(BaseModel):
    """Render an audit report into Markdown or JSON with a sealed config snapshot."""

    format: Literal["md", "json"] = Field(default="md", description="导出格式：md 或 json")
    report: dict[str, Any] = Field(..., description="分析端点返回的分支或样本审计报告对象")


# ---------------------------------------------------------------------------
# Response Schemas — System, Config, and Rule Catalog
# ---------------------------------------------------------------------------


class HealthResponse(BaseModel):
    status: Literal["ok"] = "ok"
    version: str = Field(..., description="Prisk 后端版本号")
    api_version: Literal["v1"] = Field(default="v1", description="当前 REST API 版本号")
    samples_loaded: int = Field(..., ge=0, description="当前已加载的冻结体验样本 PR 数量")


class CacheStatsModel(BaseModel):
    size: int = Field(..., ge=0)
    max_size: int = Field(..., ge=0)
    capacity: int = Field(..., ge=0)
    hits: int = Field(..., ge=0)
    misses: int = Field(..., ge=0)
    hit_ratio: float = Field(..., ge=0.0, le=1.0)
    tier1_reruns: int = Field(..., ge=0)
    tier2_rescores: int = Field(..., ge=0)


class CacheStatsResponse(BaseModel):
    status: Literal["ok"] = "ok"
    cache: CacheStatsModel


class DeepControlFlowThresholdModel(BaseModel):
    """Internal parameter threshold for ``code.deep_control_flow``."""

    model_config = ConfigDict(extra="allow")

    max_depth: int = Field(default=4, description="深层控制流触发的最大嵌套深度阈值")


class HardcodedSecretThresholdModel(BaseModel):
    """Internal parameter threshold for ``code.hardcoded_secret``."""

    model_config = ConfigDict(extra="allow")

    min_length: int = Field(default=8, description="硬编码凭据触发的最小字面量长度阈值")


class RuleThresholdsModel(BaseModel):
    """Typed map of tunable internal rule parameters (extensible via extra keys)."""

    model_config = ConfigDict(extra="allow", populate_by_name=True)

    deep_control_flow: DeepControlFlowThresholdModel | None = Field(
        default=None,
        alias="code.deep_control_flow",
        serialization_alias="code.deep_control_flow",
    )
    hardcoded_secret: HardcodedSecretThresholdModel | None = Field(
        default=None,
        alias="code.hardcoded_secret",
        serialization_alias="code.hardcoded_secret",
    )


class AuditConfigModel(BaseModel):
    """Normalized runtime audit configuration snapshot embedded in score basis."""

    model_config = ConfigDict(extra="allow")

    preset: str | None = None
    active_packs: list[str] = Field(default_factory=list)
    enabled_rules: list[str]
    rule_weights: dict[str, int]
    thresholds: ThresholdsModel
    rule_thresholds: RuleThresholdsModel = Field(default_factory=RuleThresholdsModel)


class PresetItemModel(BaseModel):
    preset: str
    name: str
    description: str
    enabled_rule_count: int
    enabled_rules: list[str]
    rule_weights: dict[str, int]
    thresholds: ThresholdsModel
    rule_thresholds: RuleThresholdsModel = Field(default_factory=RuleThresholdsModel)


class PresetsResponse(BaseModel):
    status: Literal["ok"] = "ok"
    default_preset: str
    presets: list[PresetItemModel]


class RuleParamModel(BaseModel):
    model_config = ConfigDict(extra="allow")

    name: str
    label: str | None = None
    default: int | float | str | None = None
    min: int | float | None = None
    max: int | float | None = None


class RuleTriggerFeatureModel(BaseModel):
    """Structured closed-set detection feature defined on a rule card."""

    name: str
    source: str
    value_type: str
    operator: str
    threshold: Any = None
    required: bool = True


class RuleRationaleModel(BaseModel):
    """Problem background, engineering rationale, and value of a rule."""

    observed_problem: str = ""
    why_worth_detecting: str = ""
    expected_consequence: str = ""
    coverage_gap: str = ""
    value: str = ""


class RuleDefinitionModel(BaseModel):
    """Complete detection definition and evidence contract of a rule."""

    target: str = ""
    trigger: str = ""
    trigger_features: list[RuleTriggerFeatureModel] = Field(default_factory=list)
    non_trigger: str = ""
    inputs: list[str] = Field(default_factory=list)
    finding: str = ""
    evidence_location: list[str] = Field(default_factory=list)
    context_slice: str = ""
    impact_type: str = ""


class RuleBasisModel(BaseModel):
    """Authoritative documentation, security standards, and literature basis."""

    kind: str = ""
    references: list[str] = Field(default_factory=list)


class RuleLimitationsDetailModel(BaseModel):
    """Categorized analysis boundaries and manual-review guidance."""

    false_positive: str = ""
    false_negative: str = ""
    dynamic_language: str = ""
    does_not_decide: str = ""
    manual_review: str = ""


class RuleValidationObligationModel(BaseModel):
    """Empirical and benchmark validation provenance for a rule."""

    level: str = "implementation_only"
    method: str = ""
    dataset: str = ""
    oracle: str = ""
    metrics: list[str] = Field(default_factory=list)
    acceptance_criteria: str = ""
    unresolved_questions: list[str] = Field(default_factory=list)


class RulePresetStatusModel(BaseModel):
    """Enablement and default weight of a rule inside a named scenario preset."""

    enabled: bool
    weight: int = Field(..., ge=0, le=5)


class PackSummaryModel(BaseModel):
    """Summary metadata for one registered Rule Pack manifest."""

    pack_id: str = Field(..., description="规则包唯一标识符")
    display_name: str = Field(..., description="规则包中文展示名称")
    description: str = Field(default="", description="规则包职责与覆盖范围简介")
    always_on: bool = Field(default=False, description="是否为始终激活的通用基础规则包")
    requires: list[str] = Field(default_factory=list, description="前置依赖规则包 ID 列表")
    pypi_packages: list[str] = Field(default_factory=list, description="零配置探测匹配的 PyPI 发行包名列表")
    rule_count: int = Field(..., ge=0, description="该规则包包含的活跃规则数量")
    gatekeeper_count: int = Field(default=0, ge=0, description="该规则包包含的 Gatekeeper 规则数量")


class RuleCatalogItemModel(BaseModel):
    model_config = ConfigDict(extra="allow")

    rule_id: str
    name: str
    version: str = "v1"
    owner: str = "Prisk-System"
    domain: str
    domain_label: str
    rule_family: str = ""
    quality_attr: str = Field(..., description="横切质量属性（security / compatibility / reliability / maintainability / process）")
    breaking_impact: str = Field(..., description="破坏性影响标签（none / contract_change / breaking）")
    language: str = Field(default="python", description="目标编程语言标识")
    pack: str = Field(..., description="规则唯一物理归属规则包 ID")
    requires: list[str] = Field(default_factory=list, description="所属规则包声明的前置依赖包列表")
    lifecycle: str
    severity: str
    evidence_type: str
    evidence_types: list[str] = Field(default_factory=list)
    risk_nature: str | None = None
    dependency_level: str | None = None
    applicability: list[str] = Field(default_factory=list)
    target_layer: list[str] = Field(default_factory=list)
    gatekeeper: bool
    gatekeeper_condition: str | None = None
    trigger: str
    applicable_scope: str
    suggested_action: str
    limitations: str
    references: list[str] = Field(default_factory=list)
    rationale: RuleRationaleModel = Field(default_factory=RuleRationaleModel)
    definition: RuleDefinitionModel = Field(default_factory=RuleDefinitionModel)
    basis: RuleBasisModel = Field(default_factory=RuleBasisModel)
    limitations_detail: RuleLimitationsDetailModel = Field(default_factory=RuleLimitationsDetailModel)
    validation_obligation: RuleValidationObligationModel = Field(
        default_factory=RuleValidationObligationModel
    )
    default_weight: int
    enabled_by_default: bool
    preset_membership: dict[str, RulePresetStatusModel] = Field(default_factory=dict)
    params: list[RuleParamModel] = Field(default_factory=list)


class RuleCatalogResponse(BaseModel):
    status: Literal["ok"] = "ok"
    count: int
    domains: dict[str, str]
    packs: list[PackSummaryModel] = Field(default_factory=list)
    quality_attrs: dict[str, str] = Field(default_factory=dict)
    breaking_impacts: dict[str, str] = Field(default_factory=dict)
    rules: list[RuleCatalogItemModel]


class RuleDetailResponse(BaseModel):
    status: Literal["ok"] = "ok"
    rule: RuleCatalogItemModel


# ---------------------------------------------------------------------------
# Response Schemas — Local Projects
# ---------------------------------------------------------------------------


class BranchModel(BaseModel):
    ref: str
    kind: Literal["local", "remote"] | str
    sha: str
    short_sha: str
    subject: str
    committed_at: str


class ProjectModel(BaseModel):
    model_config = ConfigDict(extra="allow")

    project_id: str
    name: str
    path: str
    default_branch: str
    current_head: str
    current_branch: str
    branches: list[BranchModel]


class ProjectSummaryModel(BaseModel):
    """Project metadata embedded in branch audit reports (supports both registered and ad-hoc repos)."""

    model_config = ConfigDict(extra="allow")

    project_id: str | None = None
    name: str
    path: str
    default_branch: str | None = None
    current_head: str | None = None
    current_branch: str | None = None
    branches: list[BranchModel] = Field(default_factory=list)


class ProjectLoadResponse(BaseModel):
    status: Literal["ok"] = "ok"
    project: ProjectModel
    errors: list[dict[str, Any]] = Field(default_factory=list)


class ProjectBranchesResponse(BaseModel):
    status: Literal["ok"] = "ok"
    project: ProjectModel


# ---------------------------------------------------------------------------
# Response Schemas — Audit Reports & Frozen Samples
# ---------------------------------------------------------------------------


class SnapshotMetaModel(BaseModel):
    cache_hit: bool
    rerun_tier: Literal["full_run", "rules_rerun", "rescore_only"] | str
    diff_reused: bool
    ast_reused: bool
    rules_reused: bool
    cache_key: str | None = None


class ConfigSnapshotModel(BaseModel):
    schema_version: str
    preset: str
    preset_name: str
    customized: bool
    config_digest: str
    legacy_v2_digest: str | None = None
    active_packs: list[str] = Field(default_factory=list)
    active_pack_rule_count: int | None = None
    enabled_rule_count: int
    disabled_rule_count: int
    enabled_rules: list[str]
    disabled_rules: list[str]
    excluded_by_preset: list[str] = Field(default_factory=list)
    disabled_by_user: list[str] = Field(default_factory=list)
    rule_weights: dict[str, int]
    thresholds: ThresholdsModel
    rule_thresholds: RuleThresholdsModel = Field(default_factory=RuleThresholdsModel)
    pack_resolution_source: str | None = None
    skipped_packs: list[str] = Field(default_factory=list)
    excluded_by_stack: list[str] = Field(default_factory=list)
    excluded_by_stack_count: int = 0
    detected_unsupported_deps: list[str] = Field(default_factory=list)


class PackResolutionModel(BaseModel):
    model_config = ConfigDict(extra="allow")

    active_packs: list[str] = Field(default_factory=list)
    skipped_packs: list[str] = Field(default_factory=list)
    excluded_by_stack: list[str] = Field(default_factory=list)
    excluded_by_stack_count: int = 0
    source: str = "always_on_only"
    manifest_files: list[str] = Field(default_factory=list)
    detected_packages: list[str] = Field(default_factory=list)
    detected_unsupported_deps: list[str] = Field(default_factory=list)


class GatekeeperHitModel(BaseModel):
    model_config = ConfigDict(extra="allow")

    rule_id: str
    path: str | None = None
    node_id: str | None = None
    operation: str | None = None


class ScoreBasisModel(BaseModel):
    model_config = ConfigDict(extra="allow")

    scoring_model: str = Field(default="exp_saturation_v1", description="评分标尺模型标识")
    saturation_anchor: int = Field(default=12, ge=1, description="指数饱和评分锚点 k")
    earned_points: int
    maximum_points: int
    matched_rule_ids: list[str]
    test_collaboration: bool
    configuration: AuditConfigModel
    gatekeeper_lift: bool = False
    gatekeeper_finding_rule_ids: list[str] = Field(default_factory=list)
    gatekeeper_structural_rule_ids: list[str] = Field(default_factory=list)
    gatekeeper_structural_hits: list[GatekeeperHitModel] = Field(default_factory=list)
    registry_gatekeeper_rule_ids: list[str] = Field(default_factory=list)


class EvidenceModel(BaseModel):
    model_config = ConfigDict(extra="allow")

    path: str | None = None
    node_id: str | None = None
    node_kind: str | None = None
    structural_change_type: str | None = None
    lines: list[int] = Field(default_factory=list)
    qualified_name: str | None = None
    source_segment: str | None = None


class FindingModel(BaseModel):
    model_config = ConfigDict(extra="allow")

    rule_id: str
    severity: str
    message: str
    suggested_action: str
    evidence: list[EvidenceModel] = Field(default_factory=list)


class OutcomeObjectModel(BaseModel):
    model_config = ConfigDict(extra="allow")

    path: str | None = None
    node_id: str | None = None


class RuleOutcomeReasonModel(BaseModel):
    model_config = ConfigDict(extra="allow")

    reason: str
    objects: list[OutcomeObjectModel] = Field(default_factory=list)


class RuleOutcomeModel(BaseModel):
    model_config = ConfigDict(extra="allow")

    rule_id: str
    state: Literal["Hit", "NotFound", "Unanalyzed"]
    reasons: list[RuleOutcomeReasonModel] = Field(default_factory=list)


class DiffLineModel(BaseModel):
    kind: Literal["context", "add", "delete"] | str
    old_line: int | None = None
    new_line: int | None = None
    text: str


class HunkModel(BaseModel):
    model_config = ConfigDict(extra="allow")

    old_start: int
    old_count: int
    new_start: int
    new_count: int
    lines: list[DiffLineModel] = Field(default_factory=list)


class ParseErrorModel(BaseModel):
    model_config = ConfigDict(extra="allow")

    side: str | None = None
    message: str | None = None
    line: int | None = None
    column: int | None = None


class DiffFileModel(BaseModel):
    model_config = ConfigDict(extra="allow")

    path: str | None = None
    old_path: str | None = None
    new_path: str | None = None
    role: str | None = None
    status: str | None = None
    is_python: bool = False
    binary: bool = False
    additions: int = 0
    deletions: int = 0
    hunks: list[HunkModel] = Field(default_factory=list)
    parse_status: dict[str, str] = Field(default_factory=dict)
    parse_errors: list[ParseErrorModel] = Field(default_factory=list)


class UnanalyzedItemModel(BaseModel):
    model_config = ConfigDict(extra="allow")

    path: str = ""
    reason: str
    node_ids: list[str] = Field(default_factory=list)


class FrameworkResolutionExampleModel(BaseModel):
    model_config = ConfigDict(extra="allow")

    class_name: str
    base: str
    native_base: str
    source: Literal["auto_resolved", "project_configured"] | str
    chain: list[str] = Field(default_factory=list)


class FrameworkResolutionSummaryModel(BaseModel):
    model_config = ConfigDict(extra="allow")

    config_source: str = "none"
    configured_mapping_count: int = 0
    total_classes: int = 0
    native_resolved: int = 0
    auto_resolved: int = 0
    project_configured: int = 0
    non_framework: int = 0
    unresolved: int = 0
    auto_resolved_examples: list[FrameworkResolutionExampleModel] = Field(default_factory=list)
    unresolved_bases: list[str] = Field(default_factory=list)


class ReportSummaryModel(BaseModel):
    model_config = ConfigDict(extra="allow")

    finding_count: int
    domains: list[str] = Field(default_factory=list)
    files_changed: int = 0
    business_files: int = 0
    test_files: int = 0
    additions: int = 0
    deletions: int = 0
    business_changed: bool = False
    test_changed: bool = False
    test_cochanged: bool = False
    test_collaboration_gap: bool = False
    parse_degraded: bool = False
    unanalyzed: list[UnanalyzedItemModel] = Field(default_factory=list)
    framework_resolution: FrameworkResolutionSummaryModel | None = None
    pack_resolution: PackResolutionModel | None = None


class BranchReportResponse(BaseModel):
    model_config = ConfigDict(extra="allow")

    schema_version: str
    status: str
    snapshot_meta: SnapshotMetaModel
    config_snapshot: ConfigSnapshotModel
    project: ProjectSummaryModel
    repo: str
    title: str
    author: str
    base_ref: str
    head_ref: str
    base_sha: str
    head_sha: str
    merge_base_sha: str | None = None
    diff_mode: str = "three_dot"
    score: int = Field(..., ge=0, le=100)
    risk_level: Literal["low", "medium", "high"] | str
    score_basis: ScoreBasisModel
    summary: ReportSummaryModel
    files: list[DiffFileModel]
    findings: list[FindingModel]
    rule_outcomes: list[RuleOutcomeModel]
    rule_outcome_availability: Literal["recorded", "unavailable"] | str
    limitations: list[str]
    errors: list[dict[str, Any]] = Field(default_factory=list)


class SampleReportResponse(BaseModel):
    model_config = ConfigDict(extra="allow")

    schema_version: str
    snapshot_meta: SnapshotMetaModel
    config_snapshot: ConfigSnapshotModel
    status: str
    repo: str
    pr_number: int
    track: str | None = None
    cohort: str | None = None
    title: str
    author: str | None = None
    url: str | None = None
    merged_at: str | None = None
    base_sha: str | None = None
    head_sha: str | None = None
    score: int = Field(..., ge=0, le=100)
    risk_level: Literal["low", "medium", "high"] | str
    score_label: str | None = None
    score_basis: ScoreBasisModel
    summary: ReportSummaryModel
    files: list[DiffFileModel]
    findings: list[FindingModel]
    rule_outcomes: list[RuleOutcomeModel]
    rule_outcome_availability: Literal["recorded", "unavailable"] | str
    limitations: list[str]


class SamplePRItemModel(BaseModel):
    pr_number: int
    repo: str | None = None
    cohort: str | None = None
    title: str
    author: str | None = None
    url: str | None = None
    status: str
    score: int = Field(..., ge=0, le=100)
    risk_level: Literal["low", "medium", "high"] | str
    gatekeeper_lift: bool = False
    finding_count: int
    domains: list[str]
    active_packs: list[str] = Field(default_factory=list)
    additions: int
    deletions: int


class SampleCountsModel(BaseModel):
    records: int
    analyzable: int
    excluded: int
    with_findings: int
    without_findings: int
    levels: dict[str, int]
    gatekeeper_lift_prs: int = 0
    cohorts: dict[str, int] = Field(default_factory=dict)
    repos: dict[str, int] = Field(default_factory=dict)


class SampleDatasetResponse(BaseModel):
    schema_version: str
    sample_source: str
    default_preset: str
    default_pr_number: int | None = None
    config_snapshot: ConfigSnapshotModel
    counts: SampleCountsModel
    rules: list[RuleCatalogItemModel]
    prs: list[SamplePRItemModel]
