import type { components } from "./generated/openapi";

export type ApiSchemas = components["schemas"];

/**
 * Strip catch-all `[key: string]: unknown` index signatures emitted for Pydantic
 * `ConfigDict(extra="allow")` models so `Omit`/`Pick` preserve strongly typed fields.
 */
type StripIndex<T> = {
  [K in keyof T as string extends K ? never : number extends K ? never : K]: T[K];
};

/**
 * Optional detector-specific metadata fields carried on EvidenceModel (extra="allow").
 * Base fields are inherited directly from OpenAPI EvidenceModel.
 */
export type EvidenceDetailFields = {
  capture_form?: string;
  callee_name?: string;
  handler_body_is_single_pass?: boolean;
  used_as_with_context?: boolean;
  nesting_depth?: number;
  depth_threshold?: number;
  over_depth_node_count?: number;
  over_depth_lines?: number[];
  control_kind?: string;
  binding_name?: string;
  binding_form?: string;
  value_length?: number;
  value_preview?: string;
  mutable_state_form?: string;
  binding_targets?: string[];
  path_class?: string;
  additions?: number;
  deletions?: number;
  content_change?: string;
  operation?: string;
  route?: string;
  action_name?: string;
  setting_name?: string;
  direction?: string;
  permission_policy?: string;
  decorator?: string;
  signal?: string;
  old_field?: string;
  new_field?: string;
  parameter_name?: string;
  container_kind?: string;
  mapped_framework_base?: string;
  node_start_line?: number | null;
  node_end_line?: number | null;
};

// ---------------------------------------------------------------------------
// API Contract Types (derived directly from FastAPI /api/v1 OpenAPI 3.1.0)
// ---------------------------------------------------------------------------

export type ApiErrorDetail = StripIndex<ApiSchemas["ApiErrorDetail"]>;
export type ApiErrorBody = ApiSchemas["ApiErrorBody"];
export type ApiErrorResponse = ApiSchemas["ErrorResponse"];

export type HealthResponse = ApiSchemas["HealthResponse"];
export type CacheStats = ApiSchemas["CacheStatsModel"];
export type CacheStatsResponse = ApiSchemas["CacheStatsResponse"];

export type PackSummary = ApiSchemas["PackSummaryModel"];
export type PackResolution = StripIndex<ApiSchemas["PackResolutionModel"]>;
export type RuleParam = StripIndex<ApiSchemas["RuleParamModel"]>;
export type RuleTriggerFeature = ApiSchemas["RuleTriggerFeatureModel"];
export type RuleRationale = ApiSchemas["RuleRationaleModel"];
export type RuleDefinition = ApiSchemas["RuleDefinitionModel"];
export type RuleBasis = ApiSchemas["RuleBasisModel"];
export type RuleLimitationsDetail = ApiSchemas["RuleLimitationsDetailModel"];
export type RuleValidationObligation = ApiSchemas["RuleValidationObligationModel"];
export type RulePresetStatus = ApiSchemas["RulePresetStatusModel"];
export type RuleCatalogItem = StripIndex<ApiSchemas["RuleCatalogItemModel"]>;
export type RuleCatalogResponse = ApiSchemas["RuleCatalogResponse"];
export type RuleDetailResponse = ApiSchemas["RuleDetailResponse"];

export type Evidence = StripIndex<ApiSchemas["EvidenceModel"]> & EvidenceDetailFields;
export type Finding = Omit<StripIndex<ApiSchemas["FindingModel"]>, "evidence"> & {
  evidence?: Evidence[];
};

export type OutcomeObject = StripIndex<ApiSchemas["OutcomeObjectModel"]>;
export type RuleOutcomeReason = StripIndex<ApiSchemas["RuleOutcomeReasonModel"]>;
export type RuleOutcome = StripIndex<ApiSchemas["RuleOutcomeModel"]>;

export type DiffLine = ApiSchemas["DiffLineModel"];
export type Hunk = StripIndex<ApiSchemas["HunkModel"]>;
export type ParseError = StripIndex<ApiSchemas["ParseErrorModel"]>;
export type DiffFile = StripIndex<ApiSchemas["DiffFileModel"]>;

export type Thresholds = ApiSchemas["ThresholdsModel"];
export type RuleThresholds = StripIndex<ApiSchemas["RuleThresholdsModel"]>;
export type AuditConfigRequest = ApiSchemas["AuditConfigRequest"];
export type AuditConfig = Omit<StripIndex<ApiSchemas["AuditConfigModel"]>, "rule_thresholds"> & {
  rule_thresholds: RuleThresholds;
  /** Frontend-only explicit L1 pack override (null/undefined = auto-detect from repo/project config) */
  packsOverride?: string[] | null;
};

export type PresetItem = ApiSchemas["PresetItemModel"];
export type PresetsResponse = ApiSchemas["PresetsResponse"];

export type SnapshotMeta = ApiSchemas["SnapshotMetaModel"];
export type ConfigSnapshot = ApiSchemas["ConfigSnapshotModel"];
export type GatekeeperHit = StripIndex<ApiSchemas["GatekeeperHitModel"]>;
export type ScoreBasis = StripIndex<ApiSchemas["ScoreBasisModel"]>;
export type UnanalyzedItem = StripIndex<ApiSchemas["UnanalyzedItemModel"]>;
export type FrameworkResolutionExample = StripIndex<ApiSchemas["FrameworkResolutionExampleModel"]>;
export type FrameworkResolutionSummary = Omit<
  StripIndex<ApiSchemas["FrameworkResolutionSummaryModel"]>,
  "auto_resolved_examples"
> & {
  auto_resolved_examples?: FrameworkResolutionExample[];
};
export type ReportSummary = Omit<
  StripIndex<ApiSchemas["ReportSummaryModel"]>,
  "framework_resolution" | "pack_resolution"
> & {
  framework_resolution?: FrameworkResolutionSummary | null;
  pack_resolution?: PackResolution | null;
};

export type Branch = ApiSchemas["BranchModel"];
export type Project = StripIndex<ApiSchemas["ProjectModel"]>;
export type ProjectSummary = StripIndex<ApiSchemas["ProjectSummaryModel"]>;
export type ProjectLoadRequest = ApiSchemas["ProjectLoadRequest"];
export type ProjectLoadResponse = ApiSchemas["ProjectLoadResponse"];
export type ProjectBranchesResponse = ApiSchemas["ProjectBranchesResponse"];
export type BranchAnalysisRequest = ApiSchemas["BranchAnalysisRequest"];
export type SampleAnalyzeRequest = ApiSchemas["SampleAnalyzeRequest"];
export type ReportExportRequest = ApiSchemas["ReportExportRequest"];

export type BranchReport = Omit<StripIndex<ApiSchemas["BranchReportResponse"]>, "findings"> & {
  findings: Finding[];
};
export type SampleReport = Omit<StripIndex<ApiSchemas["SampleReportResponse"]>, "findings"> & {
  findings: Finding[];
};

type CommonReportBase = Omit<
  BranchReport,
  | "author"
  | "base_ref"
  | "head_ref"
  | "base_sha"
  | "head_sha"
  | "merge_base_sha"
  | "diff_mode"
  | "project"
  | "errors"
>;

/**
 * Unified report view model assignable from both BranchReportResponse and SampleReportResponse.
 */
export type Report = CommonReportBase &
  Partial<
    Pick<
      BranchReport,
      "base_ref" | "head_ref" | "merge_base_sha" | "diff_mode" | "project" | "errors"
    >
  > &
  Partial<
    Pick<
      SampleReport,
      "pr_number" | "cohort" | "url" | "track" | "merged_at" | "score_label"
    >
  > & {
    author?: string | null;
    base_sha?: string | null;
    head_sha?: string | null;
  };

export type SamplePRItem = ApiSchemas["SamplePRItemModel"];
export type SampleCounts = ApiSchemas["SampleCountsModel"];
export type SampleDataset = ApiSchemas["SampleDatasetResponse"];

// ---------------------------------------------------------------------------
// Frontend-only UI State Types
// ---------------------------------------------------------------------------

export type RecentProject = {
  project_id: string;
  name: string;
  path: string;
};

export type TopView = "intro" | "kb" | "scoring" | "evaluation" | "workbench";
export type TabId = "overview" | "code" | "rules" | "policy";
export type AnalysisMode = "project" | "sample";

export type EvidenceJumpItem = {
  id: string;
  findingIndex: number;
  ruleId: string;
  severity: string;
  message: string;
  suggestedAction: string;
  evidence: Evidence;
};
