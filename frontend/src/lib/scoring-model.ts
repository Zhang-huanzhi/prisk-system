import type {
  Evidence,
  PresetItem,
  Report,
  RuleCatalogItem,
  RuleThresholds,
  SampleDataset,
  Thresholds,
} from "@/types/audit";

export const SATURATION_ANCHOR = 12;
export const CURVE_MAX_WEIGHT = 48;
export const CURVE_REFERENCE_WEIGHTS = [0, 4, 8, 12, 15, 24, 36, 48] as const;

export type RiskLevel = "low" | "medium" | "high";
export type GatekeeperCase = "none" | "threshold_and_gatekeeper" | "lifted_by_gatekeeper";

export type CurvePoint = {
  weight: number;
  raw: number;
  score: number;
};

export type RuleScoreContribution = {
  ruleId: string;
  name: string;
  domain: string;
  severity: string;
  weight: number;
  findingCount: number;
  evidenceCount: number;
  fileCount: number;
  gatekeeperRule: boolean;
  gatekeeperTriggered: boolean;
  firstEvidence: Evidence | null;
};

export type ScoreBreakdown = {
  anchor: number;
  earnedPoints: number;
  maximumPoints: number;
  rawScore: number;
  score: number;
  thresholds: Thresholds;
  baseLevel: RiskLevel;
  finalLevel: RiskLevel;
  gatekeeperLift: boolean;
  gatekeeperCase: GatekeeperCase;
  gatekeeperRuleIds: string[];
  contributions: RuleScoreContribution[];
  totalFindings: number;
  totalEvidence: number;
  uniqueRuleCount: number;
  presetName: string;
  presetId: string;
  customized: boolean;
  unanalyzedCount: number;
  notFoundCount: number;
  disabledCount: number;
  activePackRuleCount: number;
  excludedByStackCount: number;
  outcomesRecorded: boolean;
};

export type PresetRuleDelta = {
  ruleId: string;
  name: string;
  domain: string;
  currentWeight: number | null;
  previewWeight: number | null;
  currentFindings: number;
  previewFindings: number;
  kind: "added" | "removed" | "weight_changed" | "unchanged";
};

export type RuleThresholdDiff = {
  ruleId: string;
  param: string;
  currentValue: number | null;
  previewValue: number | null;
};

export type PresetComparisonDiff = {
  currentScore: number;
  previewScore: number;
  scoreDelta: number;
  currentEarned: number;
  previewEarned: number;
  earnedDelta: number;
  currentLevel: RiskLevel;
  previewLevel: RiskLevel;
  currentGatekeeperLift: boolean;
  previewGatekeeperLift: boolean;
  currentThresholds: Thresholds;
  previewThresholds: Thresholds;
  currentEnabledCount: number;
  previewEnabledCount: number;
  ruleDeltas: PresetRuleDelta[];
  thresholdDiffs: RuleThresholdDiff[];
};

export type SandboxSelection = {
  ruleId: string;
  occurrences: number;
};

function normalizeLevel(value: string | undefined): RiskLevel {
  if (value === "high") return "high";
  if (value === "medium") return "medium";
  return "low";
}

function domainOf(ruleId: string): string {
  return ruleId.split(".", 1)[0] ?? "";
}

export function computeSaturationRaw(
  earnedPoints: number,
  anchor: number = SATURATION_ANCHOR,
): number {
  if (earnedPoints <= 0 || anchor <= 0) return 0;
  return 100 * (1 - Math.exp(-earnedPoints / anchor));
}

export function computeSaturationScore(
  earnedPoints: number,
  maximumPoints: number,
  anchor: number = SATURATION_ANCHOR,
): number {
  if (maximumPoints <= 0 || earnedPoints <= 0) return 0;
  return Math.min(100, Math.round(computeSaturationRaw(earnedPoints, anchor)));
}

export function classifyRiskLevel(
  score: number,
  thresholds: Thresholds,
  gatekeeperLift: boolean,
): {
  baseLevel: RiskLevel;
  finalLevel: RiskLevel;
  gatekeeperCase: GatekeeperCase;
} {
  const baseLevel: RiskLevel =
    score >= thresholds.high ? "high" : score >= thresholds.medium ? "medium" : "low";
  if (!gatekeeperLift) {
    return { baseLevel, finalLevel: baseLevel, gatekeeperCase: "none" };
  }
  return {
    baseLevel,
    finalLevel: "high",
    gatekeeperCase:
      score >= thresholds.high ? "threshold_and_gatekeeper" : "lifted_by_gatekeeper",
  };
}

export function buildCurvePoints(
  maxWeight: number = CURVE_MAX_WEIGHT,
  step: number = 1,
  anchor: number = SATURATION_ANCHOR,
): CurvePoint[] {
  const safeStep = step > 0 ? step : 1;
  const points: CurvePoint[] = [];
  for (let w = 0; w <= maxWeight; w += safeStep) {
    const raw = computeSaturationRaw(w, anchor);
    points.push({ weight: w, raw, score: Math.min(100, Math.round(raw)) });
  }
  if (points[points.length - 1]?.weight !== maxWeight) {
    const raw = computeSaturationRaw(maxWeight, anchor);
    points.push({ weight: maxWeight, raw, score: Math.min(100, Math.round(raw)) });
  }
  return points;
}

function resolveReportPath(report: Report, rawPath?: string | null): string {
  if (!rawPath) return "本次变更";
  const matched = (report.files ?? []).find(
    (file) => file.path === rawPath || file.new_path === rawPath || file.old_path === rawPath,
  );
  return matched?.path ?? rawPath;
}

export function buildReportBreakdown(
  report: Report,
  catalogMap?: Map<string, RuleCatalogItem>,
): ScoreBreakdown {
  const basis = report.score_basis;
  const anchor = basis.saturation_anchor ?? SATURATION_ANCHOR;
  const thresholds = basis.configuration.thresholds;
  const weights = basis.configuration.rule_weights ?? {};
  const gatekeeperIds = Array.from(
    new Set([
      ...(basis.gatekeeper_finding_rule_ids ?? []),
      ...(basis.gatekeeper_structural_rule_ids ?? []),
    ]),
  );
  const gatekeeperSet = new Set(gatekeeperIds);
  const gatekeeperLift = Boolean(basis.gatekeeper_lift);

  const findingStats = new Map<
    string,
    {
      findingCount: number;
      evidenceCount: number;
      files: Set<string>;
      severity: string;
      firstEvidence: Evidence | null;
    }
  >();

  let totalEvidence = 0;
  for (const finding of report.findings ?? []) {
    const ruleId = finding.rule_id;
    let stat = findingStats.get(ruleId);
    if (!stat) {
      stat = {
        findingCount: 0,
        evidenceCount: 0,
        files: new Set<string>(),
        severity: finding.severity,
        firstEvidence: null,
      };
      findingStats.set(ruleId, stat);
    }
    stat.findingCount += 1;
    for (const ev of finding.evidence ?? []) {
      const resolvedPath = resolveReportPath(report, ev.path);
      stat.evidenceCount += 1;
      totalEvidence += 1;
      stat.files.add(resolvedPath);
      const normalizedEv: Evidence = { ...ev, path: resolvedPath };
      const hasLine = Array.isArray(ev.lines) && typeof ev.lines[0] === "number";
      const currHasLine =
        stat.firstEvidence !== null &&
        Array.isArray(stat.firstEvidence.lines) &&
        typeof stat.firstEvidence.lines[0] === "number";
      if (!stat.firstEvidence || (hasLine && !currHasLine)) {
        stat.firstEvidence = normalizedEv;
      }
    }
  }

  const matchedRuleIds = Array.from(
    new Set([
      ...(basis.matched_rule_ids ?? []),
      ...findingStats.keys(),
    ]),
  );

  const contributions: RuleScoreContribution[] = matchedRuleIds
    .map((ruleId) => {
      const meta = catalogMap?.get(ruleId);
      const stat = findingStats.get(ruleId);
      return {
        ruleId,
        name: meta?.name ?? ruleId,
        domain: meta?.domain ?? domainOf(ruleId),
        severity: meta?.severity ?? stat?.severity ?? "Medium",
        weight: Number(weights[ruleId] ?? 0),
        findingCount: stat?.findingCount ?? 0,
        evidenceCount: stat?.evidenceCount ?? 0,
        fileCount: stat?.files.size ?? 0,
        gatekeeperRule: Boolean(meta?.gatekeeper || gatekeeperSet.has(ruleId)),
        gatekeeperTriggered: gatekeeperSet.has(ruleId),
        firstEvidence: stat?.firstEvidence ?? null,
      };
    })
    .sort(
      (a, b) =>
        Number(b.gatekeeperTriggered) - Number(a.gatekeeperTriggered) ||
        b.weight - a.weight ||
        b.findingCount - a.findingCount ||
        a.ruleId.localeCompare(b.ruleId),
    );

  const earnedPoints = basis.earned_points;
  const maximumPoints = basis.maximum_points;
  const rawScore = computeSaturationRaw(earnedPoints, anchor);
  const { baseLevel, gatekeeperCase } = classifyRiskLevel(report.score, thresholds, gatekeeperLift);
  const finalLevel = normalizeLevel(report.risk_level);

  const recorded =
    report.rule_outcome_availability === "recorded" && Array.isArray(report.rule_outcomes);
  const outcomes = recorded ? report.rule_outcomes ?? [] : [];
  const totalCatalog = catalogMap?.size ?? basis.configuration.enabled_rules.length;
  const snap = report.config_snapshot;
  const pr = report.summary?.pack_resolution;
  const excludedByStackCount =
    typeof pr?.excluded_by_stack_count === "number"
      ? pr.excluded_by_stack_count
      : typeof snap?.excluded_by_stack_count === "number"
        ? snap.excluded_by_stack_count
        : (pr?.excluded_by_stack?.length ?? snap?.excluded_by_stack?.length ?? 0);
  const activePackRuleCount =
    typeof snap?.active_pack_rule_count === "number"
      ? Math.max(snap.active_pack_rule_count, outcomes.length)
      : excludedByStackCount > 0
        ? Math.max(outcomes.length, totalCatalog - excludedByStackCount)
        : Math.max(totalCatalog, outcomes.length);
  const disabledCount = recorded
    ? typeof snap?.disabled_rule_count === "number"
      ? snap.disabled_rule_count
      : Math.max(0, activePackRuleCount - outcomes.length)
    : 0;

  return {
    anchor,
    earnedPoints,
    maximumPoints,
    rawScore,
    score: report.score,
    thresholds,
    baseLevel,
    finalLevel,
    gatekeeperLift,
    gatekeeperCase,
    gatekeeperRuleIds: gatekeeperIds,
    contributions,
    totalFindings: (report.findings ?? []).length,
    totalEvidence,
    uniqueRuleCount: contributions.length,
    presetName: snap?.preset_name ?? basis.configuration.preset ?? "当前配置",
    presetId: snap?.preset ?? basis.configuration.preset ?? "balanced",
    customized: Boolean(snap?.customized),
    unanalyzedCount: outcomes.filter((item) => item.state === "Unanalyzed").length,
    notFoundCount: outcomes.filter((item) => item.state === "NotFound").length,
    disabledCount,
    activePackRuleCount,
    excludedByStackCount,
    outcomesRecorded: recorded,
  };
}

export function buildSandboxBreakdown(params: {
  preset: PresetItem;
  selections: SandboxSelection[];
  catalogMap?: Map<string, RuleCatalogItem>;
  anchor?: number;
}): ScoreBreakdown {
  const { preset, selections, catalogMap, anchor = SATURATION_ANCHOR } = params;
  const enabledSet = new Set(preset.enabled_rules);
  const weights = preset.rule_weights ?? {};

  const deduped = new Map<string, number>();
  for (const item of selections) {
    if (!enabledSet.has(item.ruleId)) continue;
    const count = Math.max(1, Math.floor(item.occurrences || 1));
    deduped.set(item.ruleId, (deduped.get(item.ruleId) ?? 0) + count);
  }

  let maximumPoints = 0;
  for (const ruleId of enabledSet) {
    maximumPoints += Number(weights[ruleId] ?? 0);
  }

  const contributions: RuleScoreContribution[] = Array.from(deduped.entries())
    .map(([ruleId, count]) => {
      const meta = catalogMap?.get(ruleId);
      const isGatekeeper = Boolean(meta?.gatekeeper);
      return {
        ruleId,
        name: meta?.name ?? ruleId,
        domain: meta?.domain ?? domainOf(ruleId),
        severity: meta?.severity ?? "Medium",
        weight: Number(weights[ruleId] ?? 0),
        findingCount: count,
        evidenceCount: count,
        fileCount: Math.min(count, 3),
        gatekeeperRule: isGatekeeper,
        gatekeeperTriggered: isGatekeeper,
        firstEvidence: null,
      };
    })
    .sort(
      (a, b) =>
        Number(b.gatekeeperTriggered) - Number(a.gatekeeperTriggered) ||
        b.weight - a.weight ||
        b.findingCount - a.findingCount ||
        a.ruleId.localeCompare(b.ruleId),
    );

  const earnedPoints = contributions.reduce((sum, item) => sum + item.weight, 0);
  const rawScore = computeSaturationRaw(earnedPoints, anchor);
  const score = computeSaturationScore(earnedPoints, maximumPoints, anchor);
  const gatekeeperRuleIds = contributions
    .filter((item) => item.gatekeeperTriggered)
    .map((item) => item.ruleId);
  const gatekeeperLift = gatekeeperRuleIds.length > 0;
  const { baseLevel, finalLevel, gatekeeperCase } = classifyRiskLevel(
    score,
    preset.thresholds,
    gatekeeperLift,
  );
  const totalFindings = contributions.reduce((sum, item) => sum + item.findingCount, 0);

  return {
    anchor,
    earnedPoints,
    maximumPoints,
    rawScore,
    score,
    thresholds: preset.thresholds,
    baseLevel,
    finalLevel,
    gatekeeperLift,
    gatekeeperCase,
    gatekeeperRuleIds,
    contributions,
    totalFindings,
    totalEvidence: totalFindings,
    uniqueRuleCount: contributions.length,
    presetName: preset.name,
    presetId: preset.preset,
    customized: false,
    unanalyzedCount: 0,
    notFoundCount: Math.max(0, enabledSet.size - contributions.length),
    disabledCount: Math.max(0, (catalogMap?.size ?? enabledSet.size) - enabledSet.size),
    activePackRuleCount: catalogMap?.size ?? enabledSet.size,
    excludedByStackCount: 0,
    outcomesRecorded: true,
  };
}

function readRuleThresholdParams(
  thresholds?: RuleThresholds,
): Array<{ ruleId: string; param: string; value: number }> {
  if (!thresholds) return [];
  const entries: Array<{ ruleId: string; param: string; value: number }> = [];
  const depth = thresholds["code.deep_control_flow"]?.max_depth;
  if (typeof depth === "number") {
    entries.push({ ruleId: "code.deep_control_flow", param: "max_depth", value: depth });
  }
  const secretLen = thresholds["code.hardcoded_secret"]?.min_length;
  if (typeof secretLen === "number") {
    entries.push({ ruleId: "code.hardcoded_secret", param: "min_length", value: secretLen });
  }
  return entries;
}

export function diffScoringReports(
  currentReport: Report,
  previewReport: Report,
  catalogMap?: Map<string, RuleCatalogItem>,
): PresetComparisonDiff {
  const curr = buildReportBreakdown(currentReport, catalogMap);
  const prev = buildReportBreakdown(previewReport, catalogMap);

  const currMap = new Map(curr.contributions.map((item) => [item.ruleId, item]));
  const prevMap = new Map(prev.contributions.map((item) => [item.ruleId, item]));
  const allIds = Array.from(new Set([...currMap.keys(), ...prevMap.keys()]));

  const rankKind: Record<PresetRuleDelta["kind"], number> = {
    added: 0,
    removed: 1,
    weight_changed: 2,
    unchanged: 3,
  };

  const ruleDeltas: PresetRuleDelta[] = allIds
    .map((ruleId) => {
      const c = currMap.get(ruleId);
      const p = prevMap.get(ruleId);
      const meta = catalogMap?.get(ruleId);
      const kind: PresetRuleDelta["kind"] = !c
        ? "added"
        : !p
          ? "removed"
          : c.weight !== p.weight
            ? "weight_changed"
            : "unchanged";
      return {
        ruleId,
        name: meta?.name ?? c?.name ?? p?.name ?? ruleId,
        domain: meta?.domain ?? c?.domain ?? p?.domain ?? domainOf(ruleId),
        currentWeight: c ? c.weight : null,
        previewWeight: p ? p.weight : null,
        currentFindings: c?.findingCount ?? 0,
        previewFindings: p?.findingCount ?? 0,
        kind,
      };
    })
    .sort(
      (a, b) =>
        rankKind[a.kind] - rankKind[b.kind] ||
        Math.max(b.previewWeight ?? 0, b.currentWeight ?? 0) -
          Math.max(a.previewWeight ?? 0, a.currentWeight ?? 0) ||
        a.ruleId.localeCompare(b.ruleId),
    );

  const currParams = new Map(
    readRuleThresholdParams(currentReport.score_basis.configuration.rule_thresholds).map((item) => [
      `${item.ruleId}:${item.param}`,
      item,
    ]),
  );
  const prevParams = new Map(
    readRuleThresholdParams(previewReport.score_basis.configuration.rule_thresholds).map((item) => [
      `${item.ruleId}:${item.param}`,
      item,
    ]),
  );
  const paramKeys = Array.from(new Set([...currParams.keys(), ...prevParams.keys()])).sort();
  const thresholdDiffs: RuleThresholdDiff[] = [];
  for (const key of paramKeys) {
    const c = currParams.get(key);
    const p = prevParams.get(key);
    const currentValue = c?.value ?? null;
    const previewValue = p?.value ?? null;
    if (currentValue !== previewValue) {
      thresholdDiffs.push({
        ruleId: c?.ruleId ?? p!.ruleId,
        param: c?.param ?? p!.param,
        currentValue,
        previewValue,
      });
    }
  }

  return {
    currentScore: curr.score,
    previewScore: prev.score,
    scoreDelta: prev.score - curr.score,
    currentEarned: curr.earnedPoints,
    previewEarned: prev.earnedPoints,
    earnedDelta: prev.earnedPoints - curr.earnedPoints,
    currentLevel: curr.finalLevel,
    previewLevel: prev.finalLevel,
    currentGatekeeperLift: curr.gatekeeperLift,
    previewGatekeeperLift: prev.gatekeeperLift,
    currentThresholds: curr.thresholds,
    previewThresholds: prev.thresholds,
    currentEnabledCount: currentReport.score_basis.configuration.enabled_rules.length,
    previewEnabledCount: previewReport.score_basis.configuration.enabled_rules.length,
    ruleDeltas,
    thresholdDiffs,
  };
}

export function pickGatekeeperShowcasePrs(
  dataset: SampleDataset | null,
  highThreshold: number = 65,
): {
  thresholdAndGatekeeperPr: number | null;
  liftedByGatekeeperPr: number | null;
} {
  if (!dataset?.prs?.length) {
    return { thresholdAndGatekeeperPr: null, liftedByGatekeeperPr: null };
  }
  const okPrs = dataset.prs.filter((item) => item.status === "ok");
  const okIds = new Set(okPrs.map((item) => item.pr_number));
  const okGatekeeper = okPrs.filter((item) => item.gatekeeper_lift);
  const above = okGatekeeper.filter((item) => item.score >= highThreshold);
  const below = okGatekeeper.filter((item) => item.score < highThreshold);

  const thresholdAndGatekeeperPr =
    above.find((item) => item.pr_number === 4188)?.pr_number ??
    above[0]?.pr_number ??
    (okIds.has(4188) ? 4188 : null);

  const liftedByGatekeeperPr =
    below.find((item) => item.pr_number === 2890)?.pr_number ??
    below.find((item) => item.pr_number === 22692)?.pr_number ??
    [...below].sort((a, b) => a.score - b.score || a.pr_number - b.pr_number)[0]?.pr_number ??
    (okIds.has(2890) ? 2890 : okIds.has(22692) ? 22692 : null);

  return { thresholdAndGatekeeperPr, liftedByGatekeeperPr };
}
