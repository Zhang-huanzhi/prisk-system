import type {
  Evidence,
  Report,
  RuleCatalogItem,
  SampleDataset,
  SamplePRItem,
} from "@/types/audit";
import type { RuleFindingGroup } from "./evidence-groups";
import type { GatekeeperCase } from "./scoring-model";

const DOMAIN_NAMES: Record<string, string> = {
  api: "接口行为",
  auth: "认证与权限",
  data: "数据与持久化",
  config: "应用配置",
  code: "代码结构",
  workflow: "过程协同",
};

const REASON_NAMES: Record<string, string> = {
  path_classification_unavailable: "路径无法分类",
  diff_stats_unavailable: "差异统计不完整",
  unsupported_structure_details: "结构细节不足",
  syntax_error: "语法解析失败",
  head_parse_failed: "头版本解析失败",
  git_show_error: "源码无法读取",
  missing_framework_context: "缺少框架或路径上下文",
  context_not_established: "没有可完成判断的对象",
  missing_file_change_channel: "没有文件变更通道",
  prior_stage_unavailable: "前置阶段不可用",
};

export type PriorityEvidenceTarget = {
  ruleId: string;
  ruleName: string;
  severity: string;
  gatekeeper: boolean;
  evidence: Evidence;
  path: string;
  line: number | null;
  fileCount: number;
  totalFindings: number;
};

export type WorkbenchVerdict = {
  gatekeeperCase: GatekeeperCase;
  gatekeeperRuleIds: string[];
  gatekeeperRuleNames: string[];
  gatekeeperStructuralLines: string[];
  headline: string;
  rationale: string;
  nextStepSummary: string;
  primaryCtaLabel: string;
  firstTarget: PriorityEvidenceTarget | null;
};

export type CoverageReasonBucket = {
  reason: string;
  label: string;
  itemCount: number;
  paths: string[];
  samplePaths: string[];
};

export type CoverageSummary = {
  totalRules: number;
  recorded: boolean;
  hitCount: number;
  notFoundCount: number;
  unanalyzedCount: number;
  disabledCount: number;
  gapItemCount: number;
  gapFileCount: number;
  reasonBuckets: CoverageReasonBucket[];
  boundaryNote: string;
};

export type TypicalCaseId =
  | "migration_large"
  | "gatekeeper_lift"
  | "auth_downgrade"
  | "routine_baseline";

export type TypicalCaseTone = "danger" | "warning" | "info" | "neutral";

export type TypicalCaseGuide = {
  id: TypicalCaseId;
  badge: string;
  shortTitle: string;
  highlight: string;
  repoLabel: string;
  tone: TypicalCaseTone;
  item: SamplePRItem;
};

function labelForRule(ruleId: string, catalogMap?: Map<string, RuleCatalogItem>): string {
  return catalogMap?.get(ruleId)?.name ?? ruleId;
}

function labelForRisk(level: string): string {
  if (level === "high") return "优先复核";
  if (level === "medium") return "建议复核";
  return "常规";
}

function labelForRepo(repo?: string | null): string {
  if (!repo) return "DRF";
  const seg = repo.split("/").pop() ?? repo;
  const lower = seg.toLowerCase();
  if (lower === "django-defectdojo") return "DefectDojo";
  if (lower === "inventree") return "InvenTree";
  if (lower === "netbox") return "NetBox";
  return seg;
}

function pickFirstEvidenceForGroup(group: RuleFindingGroup): {
  evidence: Evidence;
  path: string;
  line: number | null;
} | null {
  for (const fileGroup of group.files) {
    for (const entry of fileGroup.entries) {
      if (entry.firstLine != null) {
        return {
          evidence: entry.evidence,
          path: entry.resolvedPath,
          line: entry.firstLine,
        };
      }
    }
  }
  if (!group.firstEvidence) return null;
  const firstLine = group.firstEvidence.lines?.[0];
  return {
    evidence: group.firstEvidence,
    path: group.firstEvidence.path ?? group.files[0]?.path ?? "本次变更",
    line: typeof firstLine === "number" ? firstLine : null,
  };
}

export function buildWorkbenchVerdict(
  report: Report,
  groupedRules: RuleFindingGroup[],
  catalogMap?: Map<string, RuleCatalogItem>,
): WorkbenchVerdict {
  const basis = report.score_basis;
  const thresholds = basis.configuration.thresholds;
  const gatekeeperLift = Boolean(basis.gatekeeper_lift);
  const gatekeeperRuleIds = Array.from(
    new Set([
      ...(basis.gatekeeper_finding_rule_ids ?? []),
      ...(basis.gatekeeper_structural_rule_ids ?? []),
    ]),
  );
  const gatekeeperRuleNames = gatekeeperRuleIds.map((id) => labelForRule(id, catalogMap));
  const gatekeeperStructuralLines = (basis.gatekeeper_structural_hits ?? []).map(
    (hit) => `${hit.path ?? "未知文件"} (${hit.operation ?? "结构操作"})`,
  );

  const gatekeeperCase: GatekeeperCase = !gatekeeperLift
    ? "none"
    : report.score >= thresholds.high
      ? "threshold_and_gatekeeper"
      : "lifted_by_gatekeeper";

  let firstTarget: PriorityEvidenceTarget | null = null;
  for (const group of groupedRules) {
    const picked = pickFirstEvidenceForGroup(group);
    if (picked) {
      firstTarget = {
        ruleId: group.ruleId,
        ruleName: labelForRule(group.ruleId, catalogMap),
        severity: group.severity,
        gatekeeper: group.gatekeeper,
        evidence: picked.evidence,
        path: picked.path,
        line: picked.line,
        fileCount: group.fileCount,
        totalFindings: group.totalFindings,
      };
      break;
    }
  }

  const domainNames = (report.summary.domains ?? [])
    .map((d) => DOMAIN_NAMES[d] ?? d)
    .slice(0, 3);
  const domainText = domainNames.length > 0 ? domainNames.join("、") : "当前启用规则";

  const recorded =
    report.rule_outcome_availability === "recorded" && Array.isArray(report.rule_outcomes);
  const outcomes = recorded && report.rule_outcomes ? report.rule_outcomes : [];
  const unanalyzedRules = outcomes.filter((o) => o.state === "Unanalyzed").length;
  const notFoundRules = outcomes.filter((o) => o.state === "NotFound").length;

  let headline = "";
  let rationale = "";
  let nextStepSummary = "";
  let primaryCtaLabel = "查看变更代码";

  if (groupedRules.length > 0) {
    const isHighTarget =
      Boolean(firstTarget?.gatekeeper) ||
      ["critical", "high"].includes((firstTarget?.severity ?? "").toLowerCase());
    primaryCtaLabel = isHighTarget ? "定位首条高危证据" : "定位首条命中证据";

    if (gatekeeperCase === "threshold_and_gatekeeper") {
      headline = "建议优先人工复核（高分且命中红线）";
      rationale = `命中 ${groupedRules.length} 条规则（共 ${report.findings.length} 处线索，涉及${domainText}），统计分 ${report.score} 已达优先复核阈值（≥ ${thresholds.high}），且触发红线（Gatekeeper）「${gatekeeperRuleNames.join("、") || "高危规则"}」。`;
    } else if (gatekeeperCase === "lifted_by_gatekeeper") {
      headline = "红线一票抬升至优先复核（统计分保持不变）";
      rationale = `统计分 ${report.score} 未达 ${thresholds.high} 分优先阈值，但命中红线（Gatekeeper）「${gatekeeperRuleNames.join("、") || "高危规则"}」，复核等级直接抬升至「优先复核」。`;
    } else if (report.risk_level === "high") {
      headline = "建议优先人工复核（统计分达到高风险阈值）";
      rationale = `命中 ${groupedRules.length} 条规则（共 ${report.findings.length} 处线索，涉及${domainText}），统计分 ${report.score} 达到优先复核阈值（≥ ${thresholds.high}）。`;
    } else if (report.risk_level === "medium") {
      headline = "建议按顺序抽查命中改动";
      rationale = `命中 ${groupedRules.length} 条规则（共 ${report.findings.length} 处线索，涉及${domainText}），统计分 ${report.score} 处于建议复核区间（${thresholds.medium}–${Math.max(thresholds.medium, thresholds.high - 1)} 分）。`;
    } else {
      headline = "存在少量低频线索，常规审阅即可";
      rationale = `命中 ${groupedRules.length} 条规则（共 ${report.findings.length} 处线索，涉及${domainText}），统计分 ${report.score} 低于建议复核阈值（< ${thresholds.medium}）。`;
    }

    if (firstTarget) {
      const loc = firstTarget.line != null ? `${firstTarget.path} L${firstTarget.line}` : firstTarget.path;
      nextStepSummary = `先核查「${firstTarget.ruleName}」首条证据（${loc}），再按下方优先顺序逐文件确认。`;
    } else {
      nextStepSummary = "命中规则暂无精确代码行锚点，请在下方复核清单或「规则评估结果」中核对变更上下文。";
    }
  } else {
    primaryCtaLabel = "查看变更代码";
    if (gatekeeperCase === "lifted_by_gatekeeper") {
      headline = "结构性红线触发优先复核";
      rationale = `命中结构红线（Gatekeeper）「${gatekeeperRuleNames.join("、") || "高危规则"}」，统计分 ${report.score} 保持不变，复核等级抬升至「优先复核」。`;
      nextStepSummary = "先核查红线涉及的迁移或配置结构，再确认测试覆盖情况。";
    } else {
      headline = `当前策略未命中风险规则（${labelForRisk(report.risk_level)}）`;
      if (recorded && unanalyzedRules > 0) {
        rationale = `已启用规则中 ${notFoundRules} 条未发现特征（NotFound），但仍有 ${unanalyzedRules} 条无法分析（Unanalyzed），不代表代码安全通过。`;
      } else if (recorded) {
        rationale = `已启用规则中 ${notFoundRules} 条均在适用上下文中未发现风险特征（NotFound），但静态检查不构成安全证明。`;
      } else {
        rationale = "本次结果未记录完整规则评估终态，0 分不能解释为全部规则通过或代码安全。";
      }
      nextStepSummary =
        unanalyzedRules > 0
          ? `建议结合业务背景审阅 ${report.summary.files_changed} 个变更文件，并核对 ${unanalyzedRules} 条未覆盖规则的适用边界。`
          : `建议按常规流程抽查 ${report.summary.files_changed} 个变更文件并确认测试覆盖。`;
    }
  }

  return {
    gatekeeperCase,
    gatekeeperRuleIds,
    gatekeeperRuleNames,
    gatekeeperStructuralLines,
    headline,
    rationale,
    nextStepSummary,
    primaryCtaLabel,
    firstTarget,
  };
}

export function summarizeCoverageGaps(
  report: Report,
  totalCatalogRules = 36,
): CoverageSummary {
  const recorded =
    report.rule_outcome_availability === "recorded" && Array.isArray(report.rule_outcomes);
  const outcomes = recorded && report.rule_outcomes ? report.rule_outcomes : [];
  const totalRules = Math.max(totalCatalogRules, outcomes.length);
  const hitCount = outcomes.filter((o) => o.state === "Hit").length;
  const notFoundCount = outcomes.filter((o) => o.state === "NotFound").length;
  const unanalyzedCount = outcomes.filter((o) => o.state === "Unanalyzed").length;
  const disabledCount = recorded ? Math.max(0, totalRules - outcomes.length) : 0;

  const gaps = report.summary.unanalyzed ?? [];
  const distinctPaths = new Set<string>();
  const bucketMap = new Map<string, { itemCount: number; paths: Set<string> }>();

  for (const item of gaps) {
    const path = item.path || "本次变更";
    distinctPaths.add(path);
    const reason = item.reason || "context_not_established";
    const curr = bucketMap.get(reason) ?? { itemCount: 0, paths: new Set<string>() };
    curr.itemCount += 1;
    curr.paths.add(path);
    bucketMap.set(reason, curr);
  }

  const reasonBuckets: CoverageReasonBucket[] = Array.from(bucketMap.entries())
    .map(([reason, info]) => {
      const paths = Array.from(info.paths);
      return {
        reason,
        label: REASON_NAMES[reason] ?? reason,
        itemCount: info.itemCount,
        paths,
        samplePaths: paths.slice(0, 3),
      };
    })
    .sort((a, b) => b.itemCount - a.itemCount || a.reason.localeCompare(b.reason));

  let boundaryNote = "";
  if (!recorded) {
    boundaryNote = "本次报告未记录规则评估终态，无法区分“未发现”与“无法分析”。";
  } else if (hitCount === 0 && unanalyzedCount > 0) {
    boundaryNote = `0 命中仅说明 ${notFoundCount} 条适用规则未发现特征；另有 ${unanalyzedCount} 条规则因缺少对应文件类型、框架上下文或结构细节而记为无法分析（Unanalyzed），需人工确认未覆盖范围。`;
  } else if (unanalyzedCount > 0) {
    boundaryNote = `本次有 ${unanalyzedCount} 条规则处于无法分析（Unanalyzed）状态（通常因 PR 未涉及对应框架对象或存在静态解析边界），不视作已通过检查。`;
  } else {
    boundaryNote = `全部 ${outcomes.length} 条已启用规则均在适用上下文内完成判定，静态分析结果仍需结合业务逻辑复核。`;
  }

  return {
    totalRules,
    recorded,
    hitCount,
    notFoundCount,
    unanalyzedCount,
    disabledCount,
    gapItemCount: gaps.length,
    gapFileCount: distinctPaths.size,
    reasonBuckets,
    boundaryNote,
  };
}

export function buildTypicalCaseGuides(
  dataset: SampleDataset | null,
  highThreshold = 65,
): TypicalCaseGuide[] {
  const okPrs = (dataset?.prs ?? []).filter((item) => item.status === "ok");
  if (okPrs.length === 0) return [];

  const byNumber = new Map<number, SamplePRItem>(okPrs.map((item) => [item.pr_number, item]));
  const used = new Set<number>();

  const claim = (preferredPr: number, fallback: () => SamplePRItem | undefined): SamplePRItem | null => {
    const preferred = byNumber.get(preferredPr);
    if (preferred && !used.has(preferred.pr_number)) {
      used.add(preferred.pr_number);
      return preferred;
    }
    const found = fallback();
    if (found && !used.has(found.pr_number)) {
      used.add(found.pr_number);
      return found;
    }
    return null;
  };

  const guides: TypicalCaseGuide[] = [];

  const migrationLarge = claim(4188, () =>
    okPrs.find((p) => p.gatekeeper_lift && p.domains.includes("data") && p.finding_count >= 5) ??
    okPrs.find((p) => p.risk_level === "high"),
  );
  if (migrationLarge) {
    guides.push({
      id: "migration_large",
      badge: "高危迁移 · 大 PR",
      shortTitle: "大 PR 聚合与破坏性迁移定位",
      highlight: "多文件变更、同规则重复命中去重计分，首条直达破坏性迁移代码行",
      repoLabel: labelForRepo(migrationLarge.repo),
      tone: "danger",
      item: migrationLarge,
    });
  }

  const gatekeeperLift = claim(2890, () =>
    okPrs
      .filter((p) => !used.has(p.pr_number) && p.gatekeeper_lift && p.score < highThreshold)
      .sort((a, b) => a.score - b.score)[0] ??
    okPrs.find((p) => !used.has(p.pr_number) && p.gatekeeper_lift),
  );
  if (gatekeeperLift) {
    guides.push({
      id: "gatekeeper_lift",
      badge: "红线一票抬升",
      shortTitle: "低分高危与红线抬升机制",
      highlight: `统计分未达 ${highThreshold} 分阈值，命中破坏性迁移红线后不改分数、直接抬升等级`,
      repoLabel: labelForRepo(gatekeeperLift.repo),
      tone: "warning",
      item: gatekeeperLift,
    });
  }

  const authDowngrade = claim(3757, () =>
    okPrs.find((p) => !used.has(p.pr_number) && p.domains.includes("auth")),
  );
  if (authDowngrade) {
    guides.push({
      id: "auth_downgrade",
      badge: "鉴权与接口降级",
      shortTitle: "权限装饰器与公开参数变更",
      highlight: "跨认证与接口双维度识别权限装饰器移除与公开参数变更",
      repoLabel: labelForRepo(authDowngrade.repo),
      tone: "info",
      item: authDowngrade,
    });
  }

  const routineBaseline = claim(5992, () =>
    okPrs.find((p) => !used.has(p.pr_number) && p.finding_count === 0 && p.risk_level === "low") ??
    okPrs.find((p) => !used.has(p.pr_number) && p.risk_level === "low"),
  );
  if (routineBaseline) {
    guides.push({
      id: "routine_baseline",
      badge: "常规变更对照",
      shortTitle: "0 分对照与未覆盖边界说明",
      highlight: "无命中常规功能 PR，演示 NotFound 与 Unanalyzed 的覆盖边界",
      repoLabel: labelForRepo(routineBaseline.repo),
      tone: "neutral",
      item: routineBaseline,
    });
  }

  return guides;
}
