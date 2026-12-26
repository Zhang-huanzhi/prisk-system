import test from "node:test";
import assert from "node:assert/strict";
import {
  buildCurvePoints,
  buildReportBreakdown,
  buildSandboxBreakdown,
  classifyRiskLevel,
  computeSaturationScore,
  diffScoringReports,
  pickGatekeeperShowcasePrs,
} from "../src/lib/scoring-model.ts";

const catalogMap = new Map([
  [
    "data.django_destructive_migration",
    {
      rule_id: "data.django_destructive_migration",
      name: "破坏性数据库迁移风险",
      domain: "data",
      severity: "Critical",
      gatekeeper: true,
    },
  ],
  [
    "data.django_irreversible_migration",
    {
      rule_id: "data.django_irreversible_migration",
      name: "不可逆数据库迁移",
      domain: "data",
      severity: "High",
      gatekeeper: false,
    },
  ],
  [
    "code.deep_control_flow",
    {
      rule_id: "code.deep_control_flow",
      name: "深层嵌套控制流",
      domain: "code",
      severity: "Medium",
      gatekeeper: false,
    },
  ],
  [
    "code.swallowed_exception",
    {
      rule_id: "code.swallowed_exception",
      name: "异常被静默吞没",
      domain: "code",
      severity: "Medium",
      gatekeeper: false,
    },
  ],
]);

function makeReport({
  score,
  riskLevel,
  earned,
  maximum = 120,
  preset = "balanced",
  presetName = "均衡全量基线",
  thresholds = { medium: 30, high: 65 },
  enabledRules = Array.from(catalogMap.keys()),
  weights = {
    "data.django_destructive_migration": 5,
    "data.django_irreversible_migration": 3,
    "code.deep_control_flow": 2,
    "code.swallowed_exception": 2,
  },
  ruleThresholds = {
    "code.deep_control_flow": { max_depth: 4 },
    "code.hardcoded_secret": { min_length: 8 },
  },
  findings = [],
  matchedRuleIds = [],
  gatekeeperLift = false,
  gatekeeperFindingIds = [],
}) {
  return {
    score,
    risk_level: riskLevel,
    files: [{ path: "dojo/migrations/0001_remove.py" }, { path: "dojo/views.py" }],
    findings,
    rule_outcome_availability: "recorded",
    rule_outcomes: enabledRules.map((id) => ({
      rule_id: id,
      state: matchedRuleIds.includes(id) ? "Hit" : "NotFound",
    })),
    config_snapshot: {
      preset,
      preset_name: presetName,
      customized: false,
    },
    score_basis: {
      saturation_anchor: 12,
      earned_points: earned,
      maximum_points: maximum,
      matched_rule_ids: matchedRuleIds,
      gatekeeper_lift: gatekeeperLift,
      gatekeeper_finding_rule_ids: gatekeeperFindingIds,
      gatekeeper_structural_rule_ids: [],
      configuration: {
        preset,
        enabled_rules: enabledRules,
        rule_weights: weights,
        thresholds,
        rule_thresholds: ruleThresholds,
      },
    },
  };
}

test("saturation score matches backend reference anchors and handles zero bounds", () => {
  assert.equal(computeSaturationScore(0, 120), 0);
  assert.equal(computeSaturationScore(5, 0), 0);
  assert.equal(computeSaturationScore(5, 120), 34);
  assert.equal(computeSaturationScore(8, 120), 49);
  assert.equal(computeSaturationScore(12, 120), 63);
  assert.equal(computeSaturationScore(15, 120), 71);
  assert.equal(computeSaturationScore(24, 120), 86);

  const curve = buildCurvePoints(48, 2);
  assert.equal(curve[0].weight, 0);
  assert.equal(curve[0].score, 0);
  assert.equal(curve[curve.length - 1].weight, 48);
  assert.equal(curve[curve.length - 1].score, 98);
});

test("repeated findings of one rule count weight only once while preserving finding count", () => {
  const repeatedDeepFlow = Array.from({ length: 32 }, (_, idx) => ({
    rule_id: "code.deep_control_flow",
    severity: "Medium",
    evidence: [{ path: "dojo/views.py", lines: [idx + 10] }],
  }));
  const migrationHits = [
    {
      rule_id: "data.django_destructive_migration",
      severity: "Critical",
      evidence: [{ path: "dojo/migrations/0001_remove.py", lines: [56] }],
    },
    {
      rule_id: "data.django_destructive_migration",
      severity: "Critical",
      evidence: [{ path: "dojo/migrations/0001_remove.py", lines: [52] }],
    },
  ];

  const report = makeReport({
    score: 44,
    riskLevel: "high",
    earned: 7,
    findings: [...repeatedDeepFlow, ...migrationHits],
    matchedRuleIds: ["code.deep_control_flow", "data.django_destructive_migration"],
    gatekeeperLift: true,
    gatekeeperFindingIds: ["data.django_destructive_migration"],
  });

  const breakdown = buildReportBreakdown(report, catalogMap);
  assert.equal(breakdown.uniqueRuleCount, 2);
  assert.equal(breakdown.totalFindings, 34);
  assert.equal(breakdown.earnedPoints, 7);
  assert.equal(breakdown.contributions[0].ruleId, "data.django_destructive_migration");
  assert.equal(breakdown.contributions[0].weight, 5);
  assert.equal(breakdown.contributions[0].findingCount, 2);
  assert.equal(breakdown.contributions[1].ruleId, "code.deep_control_flow");
  assert.equal(breakdown.contributions[1].weight, 2);
  assert.equal(breakdown.contributions[1].findingCount, 32);
});

test("distinguishes threshold-met gatekeeper from score-below-threshold gatekeeper lift", () => {
  const both = classifyRiskLevel(71, { medium: 30, high: 65 }, true);
  assert.equal(both.baseLevel, "high");
  assert.equal(both.finalLevel, "high");
  assert.equal(both.gatekeeperCase, "threshold_and_gatekeeper");

  const lifted = classifyRiskLevel(34, { medium: 30, high: 65 }, true);
  assert.equal(lifted.baseLevel, "medium");
  assert.equal(lifted.finalLevel, "high");
  assert.equal(lifted.gatekeeperCase, "lifted_by_gatekeeper");

  const regular = classifyRiskLevel(49, { medium: 30, high: 65 }, false);
  assert.equal(regular.baseLevel, "medium");
  assert.equal(regular.finalLevel, "medium");
  assert.equal(regular.gatekeeperCase, "none");
});

test("sandbox deduplicates occurrences and lifts risk level without changing score", () => {
  const preset = {
    preset: "balanced",
    name: "均衡全量基线",
    enabled_rules: [
      "data.django_destructive_migration",
      "code.deep_control_flow",
    ],
    rule_weights: {
      "data.django_destructive_migration": 5,
      "code.deep_control_flow": 2,
    },
    thresholds: { medium: 30, high: 65 },
  };

  const single = buildSandboxBreakdown({
    preset,
    selections: [{ ruleId: "code.deep_control_flow", occurrences: 1 }],
    catalogMap,
  });
  const repeated = buildSandboxBreakdown({
    preset,
    selections: [{ ruleId: "code.deep_control_flow", occurrences: 32 }],
    catalogMap,
  });
  assert.equal(single.earnedPoints, 2);
  assert.equal(repeated.earnedPoints, 2);
  assert.equal(single.score, repeated.score);
  assert.equal(repeated.totalFindings, 32);

  const withGatekeeper = buildSandboxBreakdown({
    preset,
    selections: [
      { ruleId: "data.django_destructive_migration", occurrences: 1 },
      { ruleId: "code.swallowed_exception", occurrences: 4 }, // disabled in preset -> ignored
    ],
    catalogMap,
  });
  assert.equal(withGatekeeper.earnedPoints, 5);
  assert.equal(withGatekeeper.score, 34);
  assert.equal(withGatekeeper.baseLevel, "medium");
  assert.equal(withGatekeeper.finalLevel, "high");
  assert.equal(withGatekeeper.gatekeeperCase, "lifted_by_gatekeeper");
  assert.equal(withGatekeeper.uniqueRuleCount, 1);
});

test("diffScoringReports highlights score, rule membership, weight, gatekeeper, and param changes", () => {
  const balanced = makeReport({
    score: 71,
    riskLevel: "high",
    earned: 15,
    matchedRuleIds: [
      "data.django_destructive_migration",
      "code.deep_control_flow",
      "code.swallowed_exception",
    ],
    findings: [
      { rule_id: "data.django_destructive_migration", severity: "Critical", evidence: [] },
      { rule_id: "code.deep_control_flow", severity: "Medium", evidence: [] },
      { rule_id: "code.swallowed_exception", severity: "Medium", evidence: [] },
    ],
    gatekeeperLift: true,
    gatekeeperFindingIds: ["data.django_destructive_migration"],
  });

  const daily = makeReport({
    score: 49,
    riskLevel: "medium",
    earned: 8,
    preset: "daily_review",
    presetName: "日常研发与代码健康",
    thresholds: { medium: 35, high: 65 },
    enabledRules: ["code.deep_control_flow", "code.swallowed_exception"],
    weights: {
      "code.deep_control_flow": 4,
      "code.swallowed_exception": 4,
    },
    ruleThresholds: {
      "code.deep_control_flow": { max_depth: 3 },
      "code.hardcoded_secret": { min_length: 8 },
    },
    matchedRuleIds: ["code.deep_control_flow", "code.swallowed_exception"],
    findings: [
      { rule_id: "code.deep_control_flow", severity: "Medium", evidence: [] },
      { rule_id: "code.swallowed_exception", severity: "Medium", evidence: [] },
    ],
    gatekeeperLift: false,
  });

  const diff = diffScoringReports(balanced, daily, catalogMap);
  assert.equal(diff.scoreDelta, -22);
  assert.equal(diff.earnedDelta, -7);
  assert.equal(diff.currentGatekeeperLift, true);
  assert.equal(diff.previewGatekeeperLift, false);
  assert.equal(
    diff.ruleDeltas.find((item) => item.ruleId === "data.django_destructive_migration")?.kind,
    "removed",
  );
  assert.equal(
    diff.ruleDeltas.find((item) => item.ruleId === "code.deep_control_flow")?.kind,
    "weight_changed",
  );
  assert.deepEqual(diff.thresholdDiffs, [
    {
      ruleId: "code.deep_control_flow",
      param: "max_depth",
      currentValue: 4,
      previewValue: 3,
    },
  ]);
});

test("pickGatekeeperShowcasePrs picks both gatekeeper cases and survives non-balanced dataset refresh", () => {
  const dataset = {
    prs: [
      { pr_number: 4188, status: "ok", score: 71, gatekeeper_lift: true },
      { pr_number: 22692, status: "ok", score: 63, gatekeeper_lift: true },
      { pr_number: 2890, status: "ok", score: 34, gatekeeper_lift: true },
      { pr_number: 1001, status: "ok", score: 20, gatekeeper_lift: false },
    ],
  };
  assert.deepEqual(pickGatekeeperShowcasePrs(dataset, 65), {
    thresholdAndGatekeeperPr: 4188,
    liftedByGatekeeperPr: 2890,
  });

  // When workbench switches to daily_review/security_focus, migration gatekeeper is disabled in dataset
  // summary, yet showcase buttons preview under balanced preset so curated PRs remain selectable.
  const dailyDataset = {
    default_preset: "daily_review",
    prs: [
      { pr_number: 4188, status: "ok", score: 49, gatekeeper_lift: false },
      { pr_number: 2890, status: "ok", score: 0, gatekeeper_lift: false },
    ],
  };
  assert.deepEqual(pickGatekeeperShowcasePrs(dailyDataset, 65), {
    thresholdAndGatekeeperPr: 4188,
    liftedByGatekeeperPr: 2890,
  });

  assert.deepEqual(pickGatekeeperShowcasePrs(null, 65), {
    thresholdAndGatekeeperPr: null,
    liftedByGatekeeperPr: null,
  });
});

test("buildReportBreakdown separates excluded_by_stack from active-pack disabledCount", () => {
  const report = makeReport({
    score: 0,
    riskLevel: "low",
    earned: 0,
    enabledRules: ["code.deep_control_flow", "code.swallowed_exception"],
    findings: [],
    matchedRuleIds: [],
  });
  report.config_snapshot = {
    ...report.config_snapshot,
    active_packs: ["python", "workflow", "django", "drf"],
    active_pack_rule_count: 36,
    enabled_rule_count: 2,
    disabled_rule_count: 34,
    excluded_by_stack_count: 21,
  };
  const breakdown = buildReportBreakdown(report, catalogMap);
  assert.equal(breakdown.activePackRuleCount, 36);
  assert.equal(breakdown.excludedByStackCount, 21);
  assert.equal(breakdown.disabledCount, 34);
});
