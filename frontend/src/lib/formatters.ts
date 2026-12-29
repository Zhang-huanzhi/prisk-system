import type {
  AuditConfig,
  Evidence,
  EvidenceJumpItem,
  PackSummary,
  PresetItem,
  Report,
  RuleCatalogItem,
  RuleOutcome,
  SnapshotMeta,
} from "@/types/audit";

export const DOMAIN_LABELS: Record<string, string> = {
  api: "接口行为",
  auth: "认证与权限",
  data: "数据与持久化",
  config: "应用配置",
  code: "代码结构",
  workflow: "过程协同",
};

export const DOMAIN_ORDER = ["api", "auth", "data", "config", "code", "workflow"] as const;

export const QUALITY_ATTR_LABELS: Record<string, string> = {
  security: "安全性",
  compatibility: "兼容性",
  reliability: "可靠性",
  maintainability: "可维护性",
  process: "过程协同",
};

export const QUALITY_ATTR_ORDER = [
  "security",
  "compatibility",
  "reliability",
  "maintainability",
  "process",
] as const;

export const BREAKING_IMPACT_LABELS: Record<string, string> = {
  breaking: "破坏性变更",
  contract_change: "契约变化",
  none: "无破坏影响",
};

export const BREAKING_IMPACT_ORDER = ["breaking", "contract_change", "none"] as const;

export const PACK_SOURCE_LABELS: Record<string, string> = {
  cli_or_api: "手动指定",
  project_config: "项目配置指定",
  manifest: "依赖清单自动探测",
  import_fallback: "导入语句兜底探测",
  always_on_only: "仅通用基础包",
  explicit: "内置基线规则包",
  default_all: "全量规则包",
};

export function qualityAttrLabel(value?: string | null): string {
  if (!value) return "—";
  return QUALITY_ATTR_LABELS[value] ?? value;
}

export function breakingImpactLabel(value?: string | null): string {
  if (!value) return "无破坏影响";
  return BREAKING_IMPACT_LABELS[value] ?? value;
}

export function packSourceLabel(source?: string | null): string {
  if (!source) return "自动探测";
  return PACK_SOURCE_LABELS[source] ?? source;
}

export function packDisplayName(
  packId: string,
  packMap?: Map<string, PackSummary>,
): string {
  return packMap?.get(packId)?.display_name ?? packId;
}

export type ReportPackInfo = {
  activePacks: string[];
  skippedPacks: string[];
  excludedByStack: string[];
  excludedByStackCount: number;
  source: string;
  manifestFiles: string[];
  detectedPackages: string[];
  detectedUnsupportedDeps: string[];
  activePackRuleCount: number | null;
};

export function resolveReportPackInfo(report: Report | null | undefined): ReportPackInfo {
  const pr = report?.summary?.pack_resolution;
  const snap = report?.config_snapshot;
  const activePacks = [
    ...(pr?.active_packs?.length
      ? pr.active_packs
      : snap?.active_packs?.length
        ? snap.active_packs
        : report?.score_basis?.configuration?.active_packs ?? []),
  ];
  const skippedPacks = [
    ...(pr?.skipped_packs?.length ? pr.skipped_packs : snap?.skipped_packs ?? []),
  ];
  const excludedByStack = [
    ...(pr?.excluded_by_stack?.length ? pr.excluded_by_stack : snap?.excluded_by_stack ?? []),
  ];
  const excludedByStackCount =
    typeof pr?.excluded_by_stack_count === "number"
      ? pr.excluded_by_stack_count
      : typeof snap?.excluded_by_stack_count === "number"
        ? snap.excluded_by_stack_count
        : excludedByStack.length;
  const source = pr?.source ?? snap?.pack_resolution_source ?? "";
  const manifestFiles = [...(pr?.manifest_files ?? [])];
  const detectedPackages = [...(pr?.detected_packages ?? [])];
  const detectedUnsupportedDeps = [
    ...(pr?.detected_unsupported_deps?.length
      ? pr.detected_unsupported_deps
      : snap?.detected_unsupported_deps ?? []),
  ];
  const activePackRuleCount =
    typeof snap?.active_pack_rule_count === "number"
      ? snap.active_pack_rule_count
      : typeof snap?.enabled_rule_count === "number" && typeof snap?.disabled_rule_count === "number"
        ? snap.enabled_rule_count + snap.disabled_rule_count
        : null;

  return {
    activePacks,
    skippedPacks,
    excludedByStack,
    excludedByStackCount,
    source,
    manifestFiles,
    detectedPackages,
    detectedUnsupportedDeps,
    activePackRuleCount,
  };
}

export function expandPackClosure(
  packIds: Iterable<string>,
  packs: PackSummary[],
): string[] {
  const byId = new Map(packs.map((pack) => [pack.pack_id, pack]));
  const selected = new Set<string>();
  const queue = [
    ...packs.filter((p) => p.always_on).map((p) => p.pack_id),
    ...packIds,
  ];
  while (queue.length > 0) {
    const pid = queue.pop()!;
    if (selected.has(pid)) continue;
    const manifest = byId.get(pid);
    if (!manifest) continue;
    selected.add(pid);
    for (const req of manifest.requires ?? []) {
      if (!selected.has(req)) queue.push(req);
    }
  }
  return packs.map((p) => p.pack_id).filter((pid) => selected.has(pid));
}

export function togglePackWithDependencies(
  currentActivePacks: string[],
  targetPackId: string,
  packs: PackSummary[],
): string[] {
  const byId = new Map(packs.map((pack) => [pack.pack_id, pack]));
  const target = byId.get(targetPackId);
  const normalized = expandPackClosure(currentActivePacks, packs);
  if (!target || target.always_on) return normalized;

  const activeSet = new Set(normalized);
  if (!activeSet.has(targetPackId)) {
    activeSet.add(targetPackId);
    return expandPackClosure(activeSet, packs);
  }

  // Disabling a pack also disables any packs that transitively require it.
  const removed = new Set<string>([targetPackId]);
  let changed = true;
  while (changed) {
    changed = false;
    for (const pack of packs) {
      if (pack.always_on || removed.has(pack.pack_id)) continue;
      if ((pack.requires ?? []).some((req) => removed.has(req))) {
        removed.add(pack.pack_id);
        changed = true;
      }
    }
  }
  const remaining = normalized.filter((pid) => !removed.has(pid));
  return expandPackClosure(remaining, packs);
}

export type ScopedPresetSummary = {
  enabledRules: string[];
  ruleWeights: Record<string, number>;
  activePackRuleCount: number;
  gatekeeperCount: number;
  totalGatekeepersInPool: number;
};

export function scopePresetToPacks(
  preset: PresetItem,
  activePacks: Iterable<string>,
  catalogMap: Map<string, RuleCatalogItem>,
): ScopedPresetSummary {
  const activeSet = new Set(activePacks);
  if (activeSet.size === 0 || catalogMap.size === 0) {
    const allRules = Array.from(catalogMap.values());
    return {
      enabledRules: [...preset.enabled_rules],
      ruleWeights: { ...preset.rule_weights },
      activePackRuleCount: allRules.length || preset.enabled_rules.length,
      gatekeeperCount: preset.enabled_rules.filter((id) => catalogMap.get(id)?.gatekeeper).length,
      totalGatekeepersInPool: allRules.filter((r) => r.gatekeeper).length,
    };
  }
  const poolRules = Array.from(catalogMap.values()).filter((rule) => activeSet.has(rule.pack));
  const poolIds = new Set(poolRules.map((rule) => rule.rule_id));
  const enabledRules = preset.enabled_rules.filter((id) => poolIds.has(id));
  const ruleWeights: Record<string, number> = {};
  for (const rule of poolRules) {
    ruleWeights[rule.rule_id] = preset.rule_weights[rule.rule_id] ?? 0;
  }
  const gatekeeperCount = enabledRules.filter((id) => catalogMap.get(id)?.gatekeeper).length;
  const totalGatekeepersInPool = poolRules.filter((rule) => rule.gatekeeper).length;
  return {
    enabledRules,
    ruleWeights,
    activePackRuleCount: poolRules.length,
    gatekeeperCount,
    totalGatekeepersInPool,
  };
}

export const OUTCOME_LABELS: Record<RuleOutcome["state"], string> = {
  Hit: "命中",
  NotFound: "未发现",
  Unanalyzed: "无法分析",
};

export const REASON_LABELS: Record<string, string> = {
  path_classification_unavailable: "非标准路径无法归类",
  diff_stats_unavailable: "差异统计不完整",
  unsupported_structure_details: "动态或复杂语法结构边界",
  syntax_error: "Python 语法解析降级",
  head_parse_failed: "目标版本解析降级",
  git_show_error: "快照源码读取受限",
  missing_framework_context: "静态框架上下文边界",
  context_not_established: "本次变更未涉及检查对象",
  missing_file_change_channel: "缺少文件变更通道",
  prior_stage_unavailable: "前置阶段不可用",
};

export type UnanalyzedKind = "not_applicable" | "boundary";

export function classifyUnanalyzedOutcome(outcome: RuleOutcome): UnanalyzedKind {
  const reasons = outcome.reasons ?? [];
  if (reasons.length === 0) return "not_applicable";
  const allNotApplicable = reasons.every(
    (item) => (item.reason || "context_not_established") === "context_not_established",
  );
  return allNotApplicable ? "not_applicable" : "boundary";
}

export function ruleDomain(ruleId: string): string {
  return ruleId.split(".", 1)[0];
}

export function ruleLabel(ruleId: string, catalogMap?: Map<string, RuleCatalogItem>): string {
  return catalogMap?.get(ruleId)?.name ?? ruleId;
}

export function reasonText(reason: string): string {
  return REASON_LABELS[reason] ?? reason;
}

export function riskLabel(level: string): string {
  if (level === "high") return "优先复核";
  if (level === "medium") return "建议复核";
  return "常规";
}

export function severityLabel(value: string): string {
  const norm = value.toLowerCase();
  if (norm === "critical") return "严重";
  if (norm === "high") return "高";
  if (norm === "medium") return "中";
  return "低";
}

export function cohortLabel(cohort?: string | null): string {
  if (!cohort) return "";
  if (cohort.endsWith("_targeted")) return "定向抽样";
  if (cohort.endsWith("_random")) return "随机抽样";
  if (cohort === "defectdojo_drf") return "DefectDojo DRF";
  if (cohort === "inventree_drf") return "InvenTree DRF";
  return cohort;
}

export function shortRepoName(repo?: string | null): string {
  if (!repo) return "";
  const seg = repo.split("/").pop() ?? repo;
  const lower = seg.toLowerCase();
  if (lower === "django-defectdojo") return "DefectDojo";
  if (lower === "netbox") return "NetBox";
  if (lower === "inventree") return "InvenTree";
  if (lower === "dispatch") return "Dispatch";
  if (lower === "polar") return "Polar";
  return seg;
}

export type SampleStackKind = "drf" | "fastapi";

const FASTAPI_PACK_SET = new Set(["fastapi", "pydantic", "sqlalchemy", "alembic"]);
const DRF_PACK_SET = new Set(["django", "drf"]);

export function samplePrStack(item: {
  active_packs?: string[] | null;
  repo?: string | null;
}): SampleStackKind {
  const packs = item.active_packs ?? [];
  if (packs.some((pack) => FASTAPI_PACK_SET.has(pack))) return "fastapi";
  if (packs.some((pack) => DRF_PACK_SET.has(pack))) return "drf";
  const repoLower = (item.repo ?? "").toLowerCase();
  if (repoLower.includes("dispatch") || repoLower.includes("polar")) return "fastapi";
  return "drf";
}

export function sampleStackLabel(stack: SampleStackKind): string {
  return stack === "fastapi" ? "FastAPI" : "Django / DRF";
}

export function roleLabel(role?: string | null): string {
  if (role === "business") return "业务";
  if (role === "test") return "测试";
  return "其他";
}

export function fileStatusLabel(status?: string | null): string {
  if (status === "added") return "新增";
  if (status === "deleted") return "删除";
  if (status === "renamed") return "重命名";
  if (status === "copied") return "复制";
  return "修改";
}

export function shortSha(value?: string | null): string {
  return value ? value.slice(0, 7) : "—";
}

export function rerunTierLabel(meta?: SnapshotMeta): string {
  if (!meta) return "Tier 0 · 全量分析";
  if (meta.rerun_tier === "rescore_only") return "Tier 2 · 仅重算评分";
  if (meta.rerun_tier === "rules_rerun") return "Tier 1 · 复用 AST 重算规则";
  return "Tier 0 · 全量分析";
}

export function outcomesRecorded(report: Report): boolean {
  return report.rule_outcome_availability === "recorded" && Array.isArray(report.rule_outcomes);
}

export function outcomeFor(report: Report, ruleId: string): RuleOutcome | undefined {
  return report.rule_outcomes?.find((item) => item.rule_id === ruleId);
}

export function outcomeNote(outcome: RuleOutcome): string {
  if (outcome.state !== "Unanalyzed") return "";
  const reasons = outcome.reasons ?? [];
  if (reasons.length === 0) return REASON_LABELS.context_not_established;
  return reasons
    .map((item) => {
      const rawObjects = item.objects ?? [];
      const distinctPaths = Array.from(
        new Set(rawObjects.map((obj) => obj.path || "本次变更").filter(Boolean)),
      );
      if (distinctPaths.length === 0) return reasonText(item.reason);
      const shown = distinctPaths.slice(0, 2).join("、");
      const extraFiles = distinctPaths.length > 2 ? ` 等 ${distinctPaths.length} 个文件` : "";
      return `${reasonText(item.reason)}（${shown}${extraFiles}）`;
    })
    .join("；");
}

export function catalogState(report: Report, ruleId: string, rulePack?: string) {
  if (!outcomesRecorded(report)) {
    return {
      stateKey: "unavailable" as const,
      label: "终态未记录",
      note: "无规则终态记录。",
      unanalyzedKind: undefined as UnanalyzedKind | undefined,
    };
  }
  const outcome = outcomeFor(report, ruleId);
  if (!outcome) {
    const packInfo = resolveReportPackInfo(report);
    const excludedSet = new Set(packInfo.excludedByStack);
    const activePackSet = new Set(packInfo.activePacks);
    const isStackExcluded =
      excludedSet.has(ruleId) ||
      (Boolean(rulePack) && activePackSet.size > 0 && !activePackSet.has(rulePack!));
    if (isStackExcluded) {
      return {
        stateKey: "excluded_by_stack" as const,
        label: "未适用技术栈",
        note: rulePack
          ? `规则包 ${rulePack} 未在本次分析激活（不计入 Unanalyzed）`
          : "所属规则包未在本次分析激活（不计入 Unanalyzed）",
        unanalyzedKind: undefined as UnanalyzedKind | undefined,
      };
    }
    const disabledByUser = report.config_snapshot?.disabled_by_user ?? [];
    const excludedByPreset = report.config_snapshot?.excluded_by_preset ?? [];
    const note = disabledByUser.includes(ruleId)
      ? "已在当前审查策略中手动禁用"
      : excludedByPreset.includes(ruleId)
        ? "当前场景预设未启用该规则"
        : "";
    return {
      stateKey: "disabled" as const,
      label: "未启用",
      note,
      unanalyzedKind: undefined as UnanalyzedKind | undefined,
    };
  }
  const unanalyzedKind =
    outcome.state === "Unanalyzed" ? classifyUnanalyzedOutcome(outcome) : undefined;
  const label =
    outcome.state === "Unanalyzed"
      ? unanalyzedKind === "not_applicable"
        ? "无法分析 · 未涉及"
        : "无法分析 · 静态边界"
      : OUTCOME_LABELS[outcome.state];
  return {
    stateKey: outcome.state,
    label,
    note: outcomeNote(outcome),
    unanalyzedKind,
  };
}

export function findingAbsenceCopy(report: Report): string {
  if (!outcomesRecorded(report)) {
    return "本次结果没有规则终态记录。无命中不能解释为未发现或代码安全。";
  }
  const outcomes = report.rule_outcomes ?? [];
  const unanalyzedOutcomes = outcomes.filter((item) => item.state === "Unanalyzed");
  const notFound = outcomes.filter((item) => item.state === "NotFound").length;
  const boundaryCount = unanalyzedOutcomes.filter(
    (item) => classifyUnanalyzedOutcome(item) === "boundary",
  ).length;
  const notApplicableCount = unanalyzedOutcomes.length - boundaryCount;
  if (boundaryCount > 0) {
    return `本次未命中风险规则：${notFound} 条适用规则未发现特征（NotFound），${notApplicableCount} 条未涉及对应改动对象，${boundaryCount} 条触及静态分析边界（均按三态原则记为 Unanalyzed，不构成安全证明）。`;
  }
  if (notApplicableCount > 0) {
    return `本次未命中风险规则：${notFound} 条适用规则未发现特征（NotFound），其余 ${notApplicableCount} 条因本次变更未涉及对应模块或语法而记为 Unanalyzed（不构成安全证明）。`;
  }
  return "已启用且上下文适用的规则均未发现风险特征（不构成安全证明）。";
}

export function collaborationCopy(report: Report) {
  const outcome = outcomeFor(report, "workflow.test_collaboration_gap");
  if (!outcomesRecorded(report) || !outcome) {
    return { tone: "neutral" as const, text: "未记录测试协同规则终态，文件计数不能代表已有测试覆盖。" };
  }
  if (outcome.state === "Hit") {
    return { tone: "attention" as const, text: "生产代码变更未伴随测试路径变更。请结合业务背景确认测试计划。" };
  }
  if (outcome.state === "NotFound") {
    return { tone: "ok" as const, text: "测试协同规则已在完整文件变更通道上执行，未发现生产代码缺测试协同特征。" };
  }
  return { tone: "attention" as const, text: "测试协同规则无法分析，不能作为测试充分结论。" };
}

export function gatekeeperSummary(report: Report, catalogMap?: Map<string, RuleCatalogItem>) {
  const basis = report.score_basis;
  if (!basis.gatekeeper_lift) return null;
  const rules = Array.from(
    new Set([
      ...(basis.gatekeeper_finding_rule_ids ?? []),
      ...(basis.gatekeeper_structural_rule_ids ?? []),
    ]),
  );
  const hits = basis.gatekeeper_structural_hits ?? [];
  return {
    rules,
    hits,
    text: `命中红线（Gatekeeper）「${rules.map((id) => ruleLabel(id, catalogMap)).join("、") || "高危规则"}」。${report.score >= basis.configuration.thresholds.high
      ? "本次评分已达到优先复核阈值。"
      : "本次评分未达阈值，红线规则将等级提升至优先复核。"}`,
  };
}

export function evidenceDetail(item: Evidence): string {
  if (item.capture_form) return `捕获形式 ${item.capture_form}`;
  if (typeof item.nesting_depth === "number") {
    const thresholdText =
      typeof item.depth_threshold === "number" ? `（阈值 ${item.depth_threshold}）` : "";
    const countText =
      typeof item.over_depth_node_count === "number" && item.over_depth_node_count > 1
        ? ` · 同作用域 ${item.over_depth_node_count} 处超限`
        : "";
    return `${countText ? "最高嵌套深度" : "嵌套深度"} ${item.nesting_depth}${thresholdText}${countText}`;
  }
  if (item.binding_name) return `绑定 ${item.binding_name}，长度 ${item.value_length}`;
  if (item.mutable_state_form === "global_statement") return `global ${(item.binding_targets || []).join("、")}`;
  if (item.mutable_state_form === "mutable_binding") return `可变绑定 ${(item.binding_targets || []).join("、")}`;
  if (item.path_class === "production" && typeof item.additions === "number" && typeof item.deletions === "number") {
    return `生产代码 +${item.additions} / -${item.deletions}`;
  }
  if (item.used_as_with_context === false) return "open 未作为 with 上下文";
  if (item.operation) return `操作 ${item.operation}`;
  if (item.setting_name) return `设置 ${item.setting_name}${item.direction ? ` (${item.direction})` : ""}`;
  if (item.permission_policy) return `权限策略 ${item.permission_policy}`;
  if (item.decorator) return `装饰器 ${item.decorator}`;
  if (item.signal) return `信号 ${item.signal}`;
  if (item.old_field && item.new_field) return `字段 ${item.old_field} → ${item.new_field}`;
  if (item.parameter_name) return `参数/字段 ${item.parameter_name}`;
  if (item.route) return `路由 ${item.route}`;
  if (item.action_name) return `动作 ${item.action_name}`;
  if (item.container_kind) return `默认容器 ${item.container_kind}`;
  if (item.callee_name) return `直接调用 ${item.callee_name}`;
  if (item.handler_body_is_single_pass) return "处理体只有 pass";
  return "";
}

export function configFromPreset(preset: PresetItem): AuditConfig {
  return {
    preset: preset.preset,
    enabled_rules: [...preset.enabled_rules],
    rule_weights: { ...preset.rule_weights },
    thresholds: { ...preset.thresholds },
    rule_thresholds: {
      "code.deep_control_flow": {
        max_depth: preset.rule_thresholds?.["code.deep_control_flow"]?.max_depth ?? 4,
      },
      "code.hardcoded_secret": {
        min_length: preset.rule_thresholds?.["code.hardcoded_secret"]?.min_length ?? 8,
      },
    },
  };
}

export function configFromReport(report: Report): AuditConfig {
  const snap = report.config_snapshot;
  const base = report.score_basis.configuration;
  const packInfo = resolveReportPackInfo(report);
  const activePacks = packInfo.activePacks;
  return {
    preset: snap?.preset ?? base.preset ?? "balanced",
    active_packs: activePacks,
    packsOverride: packInfo.source === "cli_or_api" ? [...activePacks] : null,
    enabled_rules: [...(snap?.enabled_rules ?? base.enabled_rules)],
    rule_weights: { ...(snap?.rule_weights ?? base.rule_weights) },
    thresholds: { ...(snap?.thresholds ?? base.thresholds) },
    rule_thresholds: {
      "code.deep_control_flow": {
        max_depth:
          snap?.rule_thresholds?.["code.deep_control_flow"]?.max_depth ??
          base.rule_thresholds?.["code.deep_control_flow"]?.max_depth ??
          4,
      },
      "code.hardcoded_secret": {
        min_length:
          snap?.rule_thresholds?.["code.hardcoded_secret"]?.min_length ??
          base.rule_thresholds?.["code.hardcoded_secret"]?.min_length ??
          8,
      },
    },
  };
}

export function configsEqual(a: AuditConfig | null, b: AuditConfig | null): boolean {
  if (!a || !b) return false;
  return JSON.stringify({
    preset: a.preset,
    active_packs: [...(a.active_packs ?? [])].sort(),
    packsOverride: a.packsOverride == null ? null : [...a.packsOverride].sort(),
    enabled_rules: [...a.enabled_rules].sort(),
    rule_weights: a.rule_weights,
    thresholds: a.thresholds,
    rule_thresholds: a.rule_thresholds,
  }) === JSON.stringify({
    preset: b.preset,
    active_packs: [...(b.active_packs ?? [])].sort(),
    packsOverride: b.packsOverride == null ? null : [...b.packsOverride].sort(),
    enabled_rules: [...b.enabled_rules].sort(),
    rule_weights: b.rule_weights,
    thresholds: b.thresholds,
    rule_thresholds: b.rule_thresholds,
  });
}

export function predictRerunTier(
  draft: AuditConfig,
  applied: AuditConfig | null,
): "tier1" | "tier2" {
  if (!applied) return "tier2";
  const draftPacks = [...(draft.active_packs ?? [])].sort();
  const appliedPacks = [...(applied.active_packs ?? [])].sort();
  const samePacks =
    draftPacks.length === appliedPacks.length &&
    draftPacks.every((p, idx) => p === appliedPacks[idx]) &&
    JSON.stringify(draft.packsOverride == null ? null : [...draft.packsOverride].sort()) ===
      JSON.stringify(applied.packsOverride == null ? null : [...applied.packsOverride].sort());
  const sameRules =
    draft.enabled_rules.length === applied.enabled_rules.length &&
    draft.enabled_rules.every((r) => applied.enabled_rules.includes(r));
  const sameRuleThresholds =
    JSON.stringify(draft.rule_thresholds) === JSON.stringify(applied.rule_thresholds);
  return samePacks && sameRules && sameRuleThresholds ? "tier2" : "tier1";
}

function jumpSeverityRank(severity?: string | null): number {
  const norm = (severity ?? "").toLowerCase();
  if (norm === "critical") return 4;
  if (norm === "high") return 3;
  if (norm === "medium") return 2;
  if (norm === "low") return 1;
  return 0;
}

export function flattenJumpableEvidence(
  report: Report,
  catalogMap?: Map<string, RuleCatalogItem>,
): EvidenceJumpItem[] {
  const gatekeeperIds = new Set(report.score_basis?.gatekeeper_finding_rule_ids ?? []);
  type RankedEntry = {
    item: EvidenceJumpItem;
    gatekeeper: boolean;
    sevRank: number;
    path: string;
    firstLine: number;
    seq: number;
  };
  const ranked: RankedEntry[] = [];
  let seq = 0;
  report.findings.forEach((finding, findingIndex) => {
    const isGatekeeper =
      Boolean(catalogMap?.get(finding.rule_id)?.gatekeeper) || gatekeeperIds.has(finding.rule_id);
    const sevRank = jumpSeverityRank(finding.severity);
    (finding.evidence ?? []).forEach((ev, evIndex) => {
      const matchedFile = report.files.find(
        (f) => f.path === ev.path || f.new_path === ev.path || f.old_path === ev.path,
      );
      if (!matchedFile || !matchedFile.path) return;
      const lines = ev.lines ?? [];
      const firstLine = typeof lines[0] === "number" ? lines[0] : Number.MAX_SAFE_INTEGER;
      ranked.push({
        item: {
          id: `${finding.rule_id}-${findingIndex}-${evIndex}`,
          findingIndex,
          ruleId: finding.rule_id,
          severity: finding.severity,
          message: finding.message,
          suggestedAction: finding.suggested_action,
          evidence: { ...ev, path: matchedFile.path },
        },
        gatekeeper: isGatekeeper,
        sevRank,
        path: matchedFile.path,
        firstLine,
        seq: seq++,
      });
    });
  });

  ranked.sort((a, b) => {
    if (a.gatekeeper !== b.gatekeeper) return a.gatekeeper ? -1 : 1;
    if (a.sevRank !== b.sevRank) return b.sevRank - a.sevRank;
    const pathCmp = a.path.localeCompare(b.path);
    if (pathCmp !== 0) return pathCmp;
    if (a.firstLine !== b.firstLine) return a.firstLine - b.firstLine;
    return a.seq - b.seq;
  });

  return ranked.map((entry) => entry.item);
}
