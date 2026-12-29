import type {
  Evidence,
  Report,
  RuleCatalogItem,
  RuleOutcome,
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

export type CoverageReasonCategory = "parse" | "framework" | "structure" | "path";

const REASON_META: Record<string, { category: CoverageReasonCategory; description: string }> = {
  syntax_error: {
    category: "parse",
    description: "目标文件存在 Python 语法解析降级，未生成完整 AST 节点，需人工审阅源码。",
  },
  head_parse_failed: {
    category: "parse",
    description: "目标版本 AST 解析降级，相关规则已保守跳过。",
  },
  git_show_error: {
    category: "parse",
    description: "无法从提交快照读取该文件源码，相关规则已保守跳过。",
  },
  missing_framework_context: {
    category: "framework",
    description: "涉及第三方基类、旧式路由或静态不可达的跨文件上下文，引擎不靠命名猜测并保守跳过。",
  },
  unsupported_structure_details: {
    category: "structure",
    description: "存在动态解包、运行时表达式或截断代码段等静态无法确定语义的结构，引擎保守跳过。",
  },
  path_classification_unavailable: {
    category: "path",
    description: "路径不属于内置生产/测试/非生产资源后缀列表，测试协同规则无法归类。",
  },
  diff_stats_unavailable: {
    category: "path",
    description: "缺少文件行数或变更通道统计（如二进制文件），过程规则保守跳过。",
  },
  missing_file_change_channel: {
    category: "path",
    description: "报告缺少文件级变更通道元数据，无法判定生产与测试协同关系。",
  },
  context_not_established: {
    category: "framework",
    description: "本次变更未涉及该规则对应的模块、类或语法结构。",
  },
  prior_stage_unavailable: {
    category: "parse",
    description: "前置结构提取阶段不可用，规则评估未执行。",
  },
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
  category: CoverageReasonCategory;
  description: string;
  itemCount: number;
  paths: string[];
  samplePaths: string[];
};

export type CoverageSummary = {
  totalRules: number;
  activePackRuleCount: number;
  excludedByStackCount: number;
  activePacks: string[];
  skippedPacks: string[];
  packSource: string;
  manifestFiles: string[];
  detectedUnsupportedDeps: string[];
  recorded: boolean;
  hitCount: number;
  notFoundCount: number;
  unanalyzedCount: number;
  unanalyzedNotApplicableCount: number;
  unanalyzedBoundaryCount: number;
  hasParseDegradation: boolean;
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

export type TypicalCaseStack = "drf" | "fastapi";

export type TypicalCaseGuide = {
  id: TypicalCaseId;
  badge: string;
  shortTitle: string;
  highlight: string;
  repoLabel: string;
  stack: TypicalCaseStack;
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
  if (!repo) return "Python";
  const seg = repo.split("/").pop() ?? repo;
  const lower = seg.toLowerCase();
  if (lower === "django-defectdojo") return "DefectDojo";
  if (lower === "inventree") return "InvenTree";
  if (lower === "netbox") return "NetBox";
  if (lower === "dispatch") return "Dispatch";
  if (lower === "polar") return "Polar";
  return seg;
}

const FASTAPI_PACK_IDS = new Set(["fastapi", "pydantic", "sqlalchemy", "alembic"]);
const DRF_PACK_IDS = new Set(["django", "drf"]);

function inferSampleStack(item: SamplePRItem): TypicalCaseStack {
  const packs = item.active_packs ?? [];
  if (packs.some((p) => FASTAPI_PACK_IDS.has(p))) return "fastapi";
  if (packs.some((p) => DRF_PACK_IDS.has(p))) return "drf";
  const repoLower = (item.repo ?? "").toLowerCase();
  if (repoLower.includes("dispatch") || repoLower.includes("polar")) return "fastapi";
  return "drf";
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
  const unanalyzedOutcomes = outcomes.filter((o) => o.state === "Unanalyzed");
  const unanalyzedRules = unanalyzedOutcomes.length;
  const unanalyzedBoundaryRules = unanalyzedOutcomes.filter(
    (o) => classifyUnanalyzedOutcome(o) === "boundary",
  ).length;
  const unanalyzedNotApplicableRules = unanalyzedRules - unanalyzedBoundaryRules;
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
      if (recorded && unanalyzedBoundaryRules > 0) {
        rationale = `已启用规则中 ${notFoundRules} 条未发现特征（NotFound）；${unanalyzedRules} 条记为无法分析（Unanalyzed），其中 ${unanalyzedNotApplicableRules} 条因本次变更未涉及对应对象，${unanalyzedBoundaryRules} 条触及静态分析边界（均不构成安全证明）。`;
      } else if (recorded && unanalyzedRules > 0) {
        rationale = `已启用规则中 ${notFoundRules} 条未发现特征（NotFound），其余 ${unanalyzedNotApplicableRules} 条因本次变更未涉及对应模块或语法而记为 Unanalyzed（不构成安全证明）。`;
      } else if (recorded) {
        rationale = `已启用规则中 ${notFoundRules} 条均在适用上下文中未发现风险特征（NotFound），但静态检查不构成安全证明。`;
      } else {
        rationale = "本次结果未记录完整规则评估终态，0 分不能解释为全部规则通过或代码安全。";
      }
      nextStepSummary =
        unanalyzedBoundaryRules > 0
          ? `建议结合业务背景审阅 ${report.summary.files_changed} 个变更文件，并按需确认 ${unanalyzedBoundaryRules} 条触及静态分析边界的规则范围。`
          : `建议按常规流程审阅 ${report.summary.files_changed} 个变更文件并确认测试覆盖。`;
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
  totalCatalogRules = 57,
): CoverageSummary {
  const recorded =
    report.rule_outcome_availability === "recorded" && Array.isArray(report.rule_outcomes);
  const outcomes = recorded && report.rule_outcomes ? report.rule_outcomes : [];
  const pr = report.summary?.pack_resolution;
  const snap = report.config_snapshot;
  const activePacks = [
    ...(pr?.active_packs?.length
      ? pr.active_packs
      : snap?.active_packs?.length
        ? snap.active_packs
        : report.score_basis?.configuration?.active_packs ?? []),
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
  const packSource = pr?.source ?? snap?.pack_resolution_source ?? "";
  const manifestFiles = [...(pr?.manifest_files ?? [])];
  const detectedUnsupportedDeps = [
    ...(pr?.detected_unsupported_deps?.length
      ? pr.detected_unsupported_deps
      : snap?.detected_unsupported_deps ?? []),
  ];

  const activePackRuleCount =
    typeof snap?.active_pack_rule_count === "number"
      ? Math.max(snap.active_pack_rule_count, outcomes.length)
      : excludedByStackCount > 0
        ? Math.max(outcomes.length, totalCatalogRules - excludedByStackCount)
        : Math.max(totalCatalogRules, outcomes.length);
  const totalRules = Math.max(totalCatalogRules, activePackRuleCount + excludedByStackCount);

  const hitCount = outcomes.filter((o) => o.state === "Hit").length;
  const notFoundCount = outcomes.filter((o) => o.state === "NotFound").length;
  const unanalyzedOutcomes = outcomes.filter((o) => o.state === "Unanalyzed");
  const unanalyzedCount = unanalyzedOutcomes.length;
  const unanalyzedBoundaryCount = unanalyzedOutcomes.filter(
    (o) => classifyUnanalyzedOutcome(o) === "boundary",
  ).length;
  const unanalyzedNotApplicableCount = unanalyzedCount - unanalyzedBoundaryCount;
  const disabledCount = recorded
    ? typeof snap?.disabled_rule_count === "number"
      ? snap.disabled_rule_count
      : Math.max(0, activePackRuleCount - outcomes.length)
    : 0;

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
      const meta = REASON_META[reason] ?? {
        category: "structure" as CoverageReasonCategory,
        description: "该对象超出当前静态规则支持范围，引擎按三态原则保守跳过。",
      };
      return {
        reason,
        label: REASON_LABELS[reason] ?? reason,
        category: meta.category,
        description: meta.description,
        itemCount: info.itemCount,
        paths,
        samplePaths: paths.slice(0, 3),
      };
    })
    .sort((a, b) => b.itemCount - a.itemCount || a.reason.localeCompare(b.reason));

  const hasParseDegradation =
    Boolean(report.summary.parse_degraded) ||
    reasonBuckets.some((bucket) => bucket.category === "parse");

  let boundaryNote = "";
  if (!recorded) {
    boundaryNote = "本次报告未记录规则评估终态，无法区分“未发现”与“无法分析”。";
  } else if (unanalyzedBoundaryCount > 0) {
    boundaryNote = `按三态原则，${unanalyzedCount} 条 Unanalyzed 规则分为两类：${unanalyzedNotApplicableCount} 条因本次变更未涉及对应模块或语法，${unanalyzedBoundaryCount} 条触及静态分析边界（不视作通过或代码安全）。`;
  } else if (unanalyzedNotApplicableCount > 0) {
    boundaryNote = `全部 ${unanalyzedNotApplicableCount} 条 Unanalyzed 规则均因本次变更未涉及对应模块或语法结构，未出现静态解析或框架边界缺口（静态检查仍不构成安全证明）。`;
  } else {
    boundaryNote = `全部 ${outcomes.length} 条已启用规则均在适用上下文内完成判定，静态分析结果仍需结合业务逻辑复核。`;
  }

  return {
    totalRules,
    activePackRuleCount,
    excludedByStackCount,
    activePacks,
    skippedPacks,
    packSource,
    manifestFiles,
    detectedUnsupportedDeps,
    recorded,
    hitCount,
    notFoundCount,
    unanalyzedCount,
    unanalyzedNotApplicableCount,
    unanalyzedBoundaryCount,
    hasParseDegradation,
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
  stackFilter: "all" | TypicalCaseStack = "all",
): TypicalCaseGuide[] {
  const allOk = (dataset?.prs ?? []).filter((item) => item.status === "ok");
  if (allOk.length === 0) return [];

  const drfPrs = allOk.filter((item) => inferSampleStack(item) === "drf");
  const fastapiPrs = allOk.filter((item) => inferSampleStack(item) === "fastapi");
  const hasBothStacks = drfPrs.length > 0 && fastapiPrs.length > 0;

  const makeClaim = (pool: SamplePRItem[]) => {
    const byNumber = new Map<number, SamplePRItem>(pool.map((item) => [item.pr_number, item]));
    const used = new Set<number>();
    return {
      used,
      claim: (
        preferredPr: number,
        fallback: () => SamplePRItem | undefined,
      ): SamplePRItem | null => {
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
      },
    };
  };

  if (stackFilter === "fastapi" || (stackFilter === "all" && drfPrs.length === 0)) {
    const { used, claim } = makeClaim(fastapiPrs);
    const guides: TypicalCaseGuide[] = [];

    const migrationLarge = claim(2800, () =>
      fastapiPrs.find((p) => p.gatekeeper_lift && p.domains.includes("data")) ??
      fastapiPrs.find((p) => p.risk_level === "high"),
    );
    if (migrationLarge) {
      guides.push({
        id: "migration_large",
        badge: "破坏性迁移 · 红线",
        shortTitle: "Alembic 迁移与 Pydantic 契约变更",
        highlight: "联动识别 Alembic 破坏性迁移红线、SQLAlchemy 级联删除与 Pydantic 字段契约变化",
        repoLabel: labelForRepo(migrationLarge.repo),
        stack: "fastapi",
        tone: "danger",
        item: migrationLarge,
      });
    }

    const gatekeeperLift = claim(2913, () =>
      fastapiPrs
        .filter((p) => !used.has(p.pr_number) && p.gatekeeper_lift && p.score < highThreshold)
        .sort((a, b) => a.score - b.score)[0] ??
      fastapiPrs.find((p) => !used.has(p.pr_number) && p.gatekeeper_lift),
    );
    if (gatekeeperLift) {
      guides.push({
        id: "gatekeeper_lift",
        badge: "红线一票抬升",
        shortTitle: "低分高危与 Alembic 红线抬升",
        highlight: `统计分未达 ${highThreshold} 分阈值，命中破坏性迁移红线后不改分数、直接抬升等级`,
        repoLabel: labelForRepo(gatekeeperLift.repo),
        stack: "fastapi",
        tone: "warning",
        item: gatekeeperLift,
      });
    }

    const apiContract = claim(1237, () =>
      fastapiPrs.find((p) => !used.has(p.pr_number) && p.domains.includes("api")) ??
      fastapiPrs.find((p) => !used.has(p.pr_number) && p.risk_level === "medium"),
    );
    if (apiContract) {
      guides.push({
        id: "auth_downgrade",
        badge: "数据与契约联动",
        shortTitle: "列重命名与 Schema 契约联动",
        highlight: "Monorepo 清单自动探测，紧凑定位数据库列变更、迁移红线与 Pydantic 字段契约",
        repoLabel: labelForRepo(apiContract.repo),
        stack: "fastapi",
        tone: "info",
        item: apiContract,
      });
    }

    const routineBaseline = claim(2989, () =>
      fastapiPrs.find((p) => !used.has(p.pr_number) && p.finding_count === 0 && p.risk_level === "low") ??
      fastapiPrs.find((p) => !used.has(p.pr_number) && p.risk_level === "low"),
    );
    if (routineBaseline) {
      guides.push({
        id: "routine_baseline",
        badge: "常规变更对照",
        shortTitle: "0 分对照与清单探测边界说明",
        highlight: "无命中常规 FastAPI PR，演示清单自动激活规则包后的 NotFound 与 Unanalyzed 边界",
        repoLabel: labelForRepo(routineBaseline.repo),
        stack: "fastapi",
        tone: "neutral",
        item: routineBaseline,
      });
    }

    return guides;
  }

  if (stackFilter === "all" && hasBothStacks) {
    const { used, claim } = makeClaim(allOk);
    const guides: TypicalCaseGuide[] = [];

    const drfMigration = claim(4188, () =>
      drfPrs.find((p) => p.gatekeeper_lift && p.domains.includes("data")) ??
      drfPrs.find((p) => p.risk_level === "high"),
    );
    if (drfMigration) {
      guides.push({
        id: "migration_large",
        badge: "高危迁移 · 大 PR",
        shortTitle: "大 PR 聚合与破坏性迁移定位",
        highlight: "多文件变更、同规则重复命中去重计分，首条直达 Django 破坏性迁移代码行",
        repoLabel: labelForRepo(drfMigration.repo),
        stack: "drf",
        tone: "danger",
        item: drfMigration,
      });
    }

    const fastapiMigration = claim(2800, () =>
      fastapiPrs.find((p) => p.gatekeeper_lift && p.domains.includes("data")) ??
      fastapiPrs.find((p) => p.risk_level === "high"),
    );
    if (fastapiMigration) {
      guides.push({
        id: "auth_downgrade",
        badge: "迁移与契约",
        shortTitle: "Alembic 迁移与 Pydantic 契约变更",
        highlight: "自动探测依赖清单激活 6 个规则包，联动定位破坏性迁移、级联删除与契约变更",
        repoLabel: labelForRepo(fastapiMigration.repo),
        stack: "fastapi",
        tone: "info",
        item: fastapiMigration,
      });
    }

    const gatekeeperLift = claim(2890, () =>
      allOk
        .filter((p) => !used.has(p.pr_number) && p.gatekeeper_lift && p.score < highThreshold)
        .sort((a, b) => a.score - b.score)[0] ??
      allOk.find((p) => !used.has(p.pr_number) && p.gatekeeper_lift),
    );
    if (gatekeeperLift) {
      guides.push({
        id: "gatekeeper_lift",
        badge: "红线一票抬升",
        shortTitle: "低分高危与红线抬升机制",
        highlight: `统计分未达 ${highThreshold} 分阈值，命中破坏性迁移红线后不改分数、直接抬升等级`,
        repoLabel: labelForRepo(gatekeeperLift.repo),
        stack: inferSampleStack(gatekeeperLift),
        tone: "warning",
        item: gatekeeperLift,
      });
    }

    const routineBaseline = claim(2989, () =>
      fastapiPrs.find((p) => !used.has(p.pr_number) && p.finding_count === 0 && p.risk_level === "low") ??
      allOk.find((p) => !used.has(p.pr_number) && p.finding_count === 0 && p.risk_level === "low") ??
      allOk.find((p) => !used.has(p.pr_number) && p.risk_level === "low"),
    );
    if (routineBaseline) {
      guides.push({
        id: "routine_baseline",
        badge: "常规变更对照",
        shortTitle: "0 分对照与覆盖边界说明",
        highlight: "无命中常规功能 PR，演示按技术栈隔离规则后的 NotFound 与 Unanalyzed 边界",
        repoLabel: labelForRepo(routineBaseline.repo),
        stack: inferSampleStack(routineBaseline),
        tone: "neutral",
        item: routineBaseline,
      });
    }

    return guides;
  }

  // DRF-only dataset or explicit stackFilter === "drf"
  const okPrs = stackFilter === "drf" ? drfPrs : allOk;
  const { used, claim } = makeClaim(okPrs);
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
      stack: "drf",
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
      stack: "drf",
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
      stack: "drf",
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
      stack: "drf",
      tone: "neutral",
      item: routineBaseline,
    });
  }

  return guides;
}
