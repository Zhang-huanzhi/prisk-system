import type {
  AuditConfig,
  Evidence,
  EvidenceJumpItem,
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
  if (cohort.endsWith("_targeted")) return "靶向高危";
  if (cohort.endsWith("_random")) return "随机抽样";
  if (cohort === "defectdojo_drf") return "DefectDojo DRF";
  if (cohort === "inventree_drf") return "InvenTree DRF";
  return cohort;
}

export function shortRepoName(repo?: string | null): string {
  if (!repo) return "";
  const seg = repo.split("/").pop() ?? repo;
  if (seg.toLowerCase() === "django-defectdojo") return "DefectDojo";
  if (seg.toLowerCase() === "netbox") return "NetBox";
  if (seg.toLowerCase() === "inventree") return "InvenTree";
  return seg;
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

export function catalogState(report: Report, ruleId: string) {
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
    return {
      stateKey: "disabled" as const,
      label: "未启用",
      note: "",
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
    return `嵌套深度 ${item.nesting_depth}${typeof item.depth_threshold === "number" ? `（阈值 ${item.depth_threshold}）` : ""}`;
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
  return {
    preset: snap?.preset ?? base.preset ?? "balanced",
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
    enabled_rules: [...a.enabled_rules].sort(),
    rule_weights: a.rule_weights,
    thresholds: a.thresholds,
    rule_thresholds: a.rule_thresholds,
  }) === JSON.stringify({
    preset: b.preset,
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
  const sameRules =
    draft.enabled_rules.length === applied.enabled_rules.length &&
    draft.enabled_rules.every((r) => applied.enabled_rules.includes(r));
  const sameRuleThresholds =
    JSON.stringify(draft.rule_thresholds) === JSON.stringify(applied.rule_thresholds);
  return sameRules && sameRuleThresholds ? "tier2" : "tier1";
}

export function flattenJumpableEvidence(report: Report): EvidenceJumpItem[] {
  const items: EvidenceJumpItem[] = [];
  report.findings.forEach((finding, findingIndex) => {
    (finding.evidence ?? []).forEach((ev, evIndex) => {
      const matchedFile = report.files.find(
        (f) => f.path === ev.path || f.new_path === ev.path || f.old_path === ev.path,
      );
      if (!matchedFile || !matchedFile.path) return;
      items.push({
        id: `${finding.rule_id}-${findingIndex}-${evIndex}`,
        findingIndex,
        ruleId: finding.rule_id,
        severity: finding.severity,
        message: finding.message,
        suggestedAction: finding.suggested_action,
        evidence: { ...ev, path: matchedFile.path },
      });
    });
  });
  return items;
}
