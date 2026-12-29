export type EvaluationSourceTag =
  | "golden"
  | "drf_240"
  | "fastapi_240"
  | "mealie_blind"
  | "history_probe"
  | "dogfooding";

export type ScoreSummary = {
  zero_rate: number;
  mean: number;
  p50: number;
  p75?: number;
  p90: number;
  p95?: number;
  max: number;
  skewness?: number;
  low: number;
  medium: number;
  high: number;
  med_high_count: number;
  med_high_rate: number;
  targeted_vs_random_lift?: number | null;
  two_proportion_z_p?: number | null;
  mann_whitney_p?: number | null;
  gatekeeper_triggered?: number;
  gatekeeper_net_lift?: number;
};

export type UnanalyzedSummary = {
  total: number;
  context_not_established: number;
  context_not_established_rate: number;
  missing_framework_context: number;
  path_classification_unavailable: number;
  unsupported_structure_details: number;
  static_boundary_total: number;
  static_boundary_rate: number;
};

export type FrameworkResolutionMetrics = {
  total_classes: number;
  resolved_in_repo: number;
  native_direct: number;
  non_framework: number;
  unlisted: number;
  auto_resolved_share_of_custom: number;
};

export type RepoBreakdownRow = {
  repo: string;
  role: "convergence" | "heldout_blind" | "drf_baseline";
  total_prs: number;
  random_prs: number;
  targeted_prs: number;
  manifest_files: string[];
  mean: number;
  p50: number;
  p90: number;
  max: number;
  random_med_high_rate: number;
  targeted_med_high_rate: number;
  lift: number | null;
  gatekeeper_triggered: number;
  gatekeeper_net_lift: number;
};

export type GatekeeperDetailRow = {
  repo: string;
  pr_number: number;
  track: string;
  score: number;
  level_without_gk: string;
  level_with_gk: string;
  net_lift: boolean;
  rule_ids: string[];
};

export type PresetSummaryRow = {
  preset: string;
  enabled_rule_count: number;
  thresholds: { medium: number; high: number };
  low: number;
  medium: number;
  high: number;
  med_high_rate: number;
  mean: number;
  p90: number;
  max: number;
  gatekeeper_applied: number;
};

export type PresetPairwiseRow = {
  left: string;
  right: string;
  level_diff_prs: number;
  level_diff_rate: number;
  score_diff_prs: number;
  score_diff_rate: number;
  mean_abs_delta: number;
  max_abs_delta: number;
};

export type GeneralLayerComparisonRow = {
  rule_id: string;
  pack: string;
  fastapi_hit_prs: number;
  fastapi_hit_rate: number;
  fastapi_findings: number;
  drf_hit_prs: number;
  drf_hit_rate: number;
  drf_findings: number;
};

export type ConvergenceStageRow = {
  stage_id: string;
  label: string;
  scope: string;
  total_prs: number;
  total_findings: number;
  missing_framework_context: number;
  static_boundary_rate: number;
  note: string;
};

export type HistoryProbeSample = {
  repo: string;
  commit_sha: string;
  label: string;
  subject: string;
  url: string;
};

export type RuleEmpiricalRow = {
  rule_id: string;
  name: string;
  pack: string;
  domain: string;
  quality_attr: string;
  breaking_impact: string;
  severity: string;
  gatekeeper: boolean;
  lifecycle: string;
  is_v22_new: boolean;
  golden_cases: {
    total: number;
    positive: number;
    negative: number;
    boundary: number;
  };
  drf_240: {
    active_prs: number;
    hit_prs: number;
    findings: number;
    hit_rate: number;
  } | null;
  fastapi_240: {
    active_prs: number;
    hit_prs: number;
    findings: number;
    hit_rate: number;
    by_repo_hit_prs: Record<string, number>;
  } | null;
  mealie_blind_120: {
    hit_prs: number;
    findings: number;
  } | null;
  history_probe: {
    tp_commits: number;
    repos: string[];
    sample_refs: string[];
    samples?: HistoryProbeSample[];
  } | null;
  validation_sources: EvaluationSourceTag[];
};

export type DogfoodingIsolatedSummary = {
  physically_isolated: true;
  repo: string;
  manifest_path: string;
  commits_analyzed: number;
  zero_config_matched: number;
  django_drf_leaks: number;
  conservation_passed: boolean;
  missing_framework_context: number;
  cache_tier1_hits: number;
  cache_tier1_total: number;
  unsupported_deps: string[];
  patterns_verified: {
    sync_routes: number;
    async_routes: number;
    generic_response_models: number;
    alembic_revisions: number;
    pydantic_models: number;
    sqlalchemy_models: number;
  };
  highlights: {
    commit: string;
    title: string;
    scores: string;
    takeaway: string;
  }[];
  known_boundaries: string[];
};

export type EvaluationSummary = {
  schema_version: "prisk.eval.frontend-summary.v1";
  generated_from: string[];
  core_engine_diff_lines: number;
  golden_benchmark: {
    rules_covered: number;
    total_cases: number;
    passed_cases: number;
    pass_rate: number;
    by_family: Record<string, { rules: number; cases: number }>;
    by_pack: Record<string, { rules: number; cases: number }>;
  };
  drf_baseline: {
    repos: string[];
    total_prs: number;
    random_prs: number;
    targeted_prs: number;
    active_rule_count: number;
    triggered_rule_count: number;
    score_summary: ScoreSummary;
    framework_resolution: FrameworkResolutionMetrics;
    unanalyzed: UnanalyzedSummary;
  };
  fastapi_heldout_blind: {
    repo: string;
    total_prs: number;
    random_prs: number;
    targeted_prs: number;
    zero_config_matched: number;
    django_drf_leaks: number;
    four_layer_conservation_passed: boolean;
    total_findings: number;
    triggered_active_rules: number;
    v22_new_triggered: number;
    score_summary: ScoreSummary;
    framework_resolution: FrameworkResolutionMetrics;
    unanalyzed: UnanalyzedSummary;
  };
  fastapi_3repo_final: {
    repos: RepoBreakdownRow[];
    total_prs: number;
    random_prs: number;
    targeted_prs: number;
    active_rule_count: number;
    triggered_active_rules: number;
    v22_new_rule_count: number;
    v22_new_triggered_in_240: number;
    v22_new_validated_count: number;
    zero_misactivation_passed: boolean;
    four_layer_conservation_passed: boolean;
    total_findings: number;
    score_summary: ScoreSummary;
    gatekeeper_details: GatekeeperDetailRow[];
    preset_distinction: {
      presets: PresetSummaryRow[];
      pairwise: PresetPairwiseRow[];
    };
    framework_resolution: FrameworkResolutionMetrics;
    unanalyzed: UnanalyzedSummary;
    general_layer_comparison: GeneralLayerComparisonRow[];
  };
  convergence: {
    stages: ConvergenceStageRow[];
    total_universal_fixes: number;
    highlights: string[];
  };
  dogfooding_isolated: DogfoodingIsolatedSummary;
  per_rule: RuleEmpiricalRow[];
};

export type RuleMatrixFilters = {
  query: string;
  pack: string;
  lifecycle: string;
  evidence: "" | "real_hit" | "blind_hit" | "probe_only" | "golden_only";
  scope?: "" | "general_stack" | "drf_stack" | "fastapi_stack" | "v22_new";
};

const GENERAL_STACK_PACKS = new Set(["python", "workflow"]);
const DRF_STACK_PACKS = new Set(["django", "drf"]);
const FASTAPI_STACK_PACKS = new Set(["fastapi", "pydantic", "sqlalchemy", "alembic"]);

export const EMPTY_MATRIX_FILTERS: RuleMatrixFilters = {
  query: "",
  pack: "",
  lifecycle: "",
  evidence: "",
  scope: "",
};

export function hasRealWorldHit(row: RuleEmpiricalRow): boolean {
  return (
    (row.drf_240?.hit_prs ?? 0) > 0 ||
    (row.fastapi_240?.hit_prs ?? 0) > 0 ||
    (row.mealie_blind_120?.hit_prs ?? 0) > 0 ||
    (row.history_probe?.tp_commits ?? 0) > 0
  );
}

export function filterRuleEmpiricalRows(
  rows: RuleEmpiricalRow[],
  filters: RuleMatrixFilters,
): RuleEmpiricalRow[] {
  const q = filters.query.trim().toLowerCase();
  return rows.filter((row) => {
    if (filters.scope === "general_stack" && !GENERAL_STACK_PACKS.has(row.pack)) return false;
    if (filters.scope === "drf_stack" && !DRF_STACK_PACKS.has(row.pack)) return false;
    if (
      (filters.scope === "fastapi_stack" || filters.scope === "v22_new") &&
      !FASTAPI_STACK_PACKS.has(row.pack)
    ) {
      return false;
    }
    if (filters.pack && row.pack !== filters.pack) return false;
    if (filters.lifecycle && row.lifecycle !== filters.lifecycle) return false;
    if (filters.evidence === "real_hit" && !hasRealWorldHit(row)) return false;
    if (filters.evidence === "blind_hit" && (row.mealie_blind_120?.hit_prs ?? 0) === 0) return false;
    if (
      filters.evidence === "probe_only" &&
      ((row.history_probe?.tp_commits ?? 0) === 0 ||
        (row.drf_240?.hit_prs ?? 0) > 0 ||
        (row.fastapi_240?.hit_prs ?? 0) > 0)
    ) {
      return false;
    }
    if (filters.evidence === "golden_only" && hasRealWorldHit(row)) return false;
    if (q) {
      const haystack = `${row.rule_id} ${row.name} ${row.pack} ${row.domain} ${row.quality_attr}`.toLowerCase();
      if (!haystack.includes(q)) return false;
    }
    return true;
  });
}

export function findRuleEmpiricalRow(
  summary: EvaluationSummary,
  ruleId: string,
): RuleEmpiricalRow | undefined {
  return summary.per_rule.find((item) => item.rule_id === ruleId);
}

export function formatPct(rate: number, digits = 1): string {
  return `${(rate * 100).toFixed(digits)}%`;
}
