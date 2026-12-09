export type RuleCatalogItem = {
  rule_id: string;
  name: string;
  domain: string;
  domain_label: string;
  rule_family: string;
  lifecycle: string;
  severity: string;
  risk_nature?: string | null;
  dependency_level?: string | null;
  gatekeeper: boolean;
  gatekeeper_condition?: string | null;
  trigger: string;
  evidence_type: string;
  applicable_scope: string;
  suggested_action: string;
  limitations: string;
  default_weight: number;
  enabled_by_default: boolean;
};

export type Evidence = {
  path: string;
  node_id?: string;
  node_kind?: string;
  structural_change_type?: string;
  lines: number[];
  qualified_name?: string;
  source_segment?: string;
  capture_form?: string;
  callee_name?: string;
  handler_body_is_single_pass?: boolean;
  used_as_with_context?: boolean;
  nesting_depth?: number;
  depth_threshold?: number;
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
};

export type Finding = {
  rule_id: string;
  severity: string;
  message: string;
  suggested_action: string;
  evidence: Evidence[];
};

export type OutcomeObject = { path: string; node_id?: string };

export type RuleOutcome = {
  rule_id: string;
  state: "Hit" | "NotFound" | "Unanalyzed";
  reasons?: { reason: string; objects: OutcomeObject[] }[];
};

export type DiffLine = {
  kind: "context" | "add" | "delete";
  old_line: number | null;
  new_line: number | null;
  text: string;
};

export type Hunk = {
  old_start: number;
  old_count: number;
  new_start: number;
  new_count: number;
  lines: DiffLine[];
};

export type DiffFile = {
  path: string;
  old_path?: string | null;
  new_path?: string | null;
  role: string;
  status: string;
  is_python: boolean;
  binary: boolean;
  additions: number;
  deletions: number;
  hunks: Hunk[];
  parse_status: Record<string, string>;
  parse_errors: { side?: string; message?: string; line?: number; column?: number }[];
};

export type RuleThresholds = {
  "code.deep_control_flow"?: { max_depth: number };
  "code.hardcoded_secret"?: { min_length: number };
};

export type AuditConfig = {
  preset?: string;
  enabled_rules: string[];
  rule_weights: Record<string, number>;
  thresholds: { medium: number; high: number };
  rule_thresholds: RuleThresholds;
};

export type PresetItem = {
  preset: string;
  name: string;
  description: string;
  enabled_rule_count: number;
  enabled_rules: string[];
  rule_weights: Record<string, number>;
  thresholds: { medium: number; high: number };
  rule_thresholds: RuleThresholds;
};

export type SnapshotMeta = {
  cache_hit: boolean;
  rerun_tier: "full_run" | "rules_rerun" | "rescore_only";
  diff_reused: boolean;
  ast_reused: boolean;
  rules_reused: boolean;
  cache_key?: string;
};

export type ConfigSnapshot = {
  schema_version: string;
  preset: string;
  preset_name: string;
  customized: boolean;
  config_digest: string;
  enabled_rule_count: number;
  disabled_rule_count: number;
  enabled_rules: string[];
  disabled_rules: string[];
  rule_weights: Record<string, number>;
  thresholds: { medium: number; high: number };
  rule_thresholds: RuleThresholds;
};

export type GatekeeperHit = {
  rule_id: string;
  path: string;
  node_id: string;
  operation: string;
};

export type ScoreBasis = {
  earned_points: number;
  maximum_points: number;
  matched_rule_ids: string[];
  test_collaboration: boolean;
  configuration: AuditConfig;
  gatekeeper_lift?: boolean;
  gatekeeper_finding_rule_ids?: string[];
  gatekeeper_structural_rule_ids?: string[];
  gatekeeper_structural_hits?: GatekeeperHit[];
  registry_gatekeeper_rule_ids?: string[];
};

export type Branch = {
  ref: string;
  kind: string;
  sha: string;
  short_sha: string;
  subject: string;
  committed_at: string;
};

export type Project = {
  project_id: string;
  name: string;
  path: string;
  default_branch: string;
  current_head: string;
  current_branch: string;
  branches: Branch[];
};

export type RecentProject = {
  project_id: string;
  name: string;
  path: string;
};

export type Report = {
  schema_version?: string;
  status: string;
  repo: string;
  pr_number?: number;
  cohort?: string;
  title: string;
  author?: string;
  url?: string;
  project?: Project;
  base_ref?: string;
  head_ref?: string;
  merge_base_sha?: string;
  diff_mode?: string;
  base_sha?: string;
  head_sha?: string;
  score: number;
  risk_level: string;
  snapshot_meta?: SnapshotMeta;
  config_snapshot?: ConfigSnapshot;
  score_basis: ScoreBasis;
  summary: {
    finding_count: number;
    domains?: string[];
    files_changed: number;
    business_files: number;
    test_files: number;
    additions: number;
    deletions: number;
    business_changed: boolean;
    test_changed: boolean;
    test_cochanged: boolean;
    test_collaboration_gap: boolean;
    parse_degraded: boolean;
    unanalyzed?: { path: string; reason: string; node_ids?: string[] }[];
  };
  files: DiffFile[];
  findings: Finding[];
  limitations: string[];
  rule_outcomes?: RuleOutcome[] | null;
  rule_outcome_availability?: "recorded" | "unavailable";
};

export type SamplePRItem = {
  pr_number: number;
  repo?: string;
  cohort?: string;
  title: string;
  author?: string;
  url?: string;
  status: string;
  score: number;
  risk_level: string;
  gatekeeper_lift?: boolean;
  finding_count: number;
  domains: string[];
  additions: number;
  deletions: number;
};

export type SampleDataset = {
  schema_version?: string;
  sample_source?: string;
  default_preset?: string;
  default_pr_number?: number | null;
  config_snapshot?: ConfigSnapshot;
  counts: {
    records: number;
    analyzable: number;
    excluded: number;
    with_findings: number;
    without_findings: number;
    levels: Record<string, number>;
    gatekeeper_lift_prs?: number;
    cohorts?: Record<string, number>;
  };
  rules: RuleCatalogItem[];
  prs: SamplePRItem[];
};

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
