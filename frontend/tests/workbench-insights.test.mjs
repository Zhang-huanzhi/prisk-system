import test from "node:test";
import assert from "node:assert/strict";
import {
  buildTypicalCaseGuides,
  buildWorkbenchVerdict,
  summarizeCoverageGaps,
} from "../src/lib/workbench-insights.ts";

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
    "auth.drf_permission_decorator_removed",
    {
      rule_id: "auth.drf_permission_decorator_removed",
      name: "移除权限控制装饰器",
      domain: "auth",
      severity: "High",
      gatekeeper: false,
    },
  ],
]);

function makeBaseReport(overrides = {}) {
  return {
    score: 71,
    risk_level: "high",
    files: [{ path: "dojo/db_migrations/0100_remove.py" }, { path: "dojo/views.py" }],
    findings: [
      {
        rule_id: "data.django_destructive_migration",
        severity: "Critical",
        message: "检测到字段删除迁移操作",
        suggested_action: "确认回滚方案与备份",
        evidence: [{ path: "dojo/db_migrations/0100_remove.py", lines: [14, 15] }],
      },
      {
        rule_id: "code.deep_control_flow",
        severity: "Medium",
        message: "嵌套过深",
        suggested_action: "拆分子函数",
        evidence: [{ path: "dojo/views.py", lines: [88] }],
      },
    ],
    rule_outcome_availability: "recorded",
    rule_outcomes: [
      { rule_id: "data.django_destructive_migration", state: "Hit" },
      { rule_id: "code.deep_control_flow", state: "Hit" },
      { rule_id: "auth.drf_permission_decorator_removed", state: "NotFound" },
      { rule_id: "api.drf_public_parameter_removed", state: "Unanalyzed" },
    ],
    summary: {
      files_changed: 70,
      business_files: 42,
      test_files: 12,
      additions: 1200,
      deletions: 400,
      domains: ["data", "code"],
      unanalyzed: [
        { path: "dojo/views.py", reason: "unsupported_structure_details" },
        { path: "dojo/serializers.py", reason: "missing_framework_context" },
        { path: "dojo/filters.py", reason: "missing_framework_context" },
      ],
    },
    score_basis: {
      earned_points: 15,
      maximum_points: 112,
      saturation_anchor: 12,
      matched_rule_ids: ["data.django_destructive_migration", "code.deep_control_flow"],
      gatekeeper_lift: true,
      gatekeeper_finding_rule_ids: ["data.django_destructive_migration"],
      gatekeeper_structural_rule_ids: [],
      gatekeeper_structural_hits: [
        { path: "dojo/db_migrations/0100_remove.py", operation: "RemoveField" },
      ],
      configuration: {
        preset: "balanced",
        enabled_rules: [
          "data.django_destructive_migration",
          "code.deep_control_flow",
          "auth.drf_permission_decorator_removed",
          "api.drf_public_parameter_removed",
        ],
        rule_weights: {},
        thresholds: { medium: 30, high: 65 },
        rule_thresholds: {},
      },
    },
    ...overrides,
  };
}

test("buildWorkbenchVerdict highlights high-risk gatekeeper PR and first line-level evidence", () => {
  const report = makeBaseReport();
  const grouped = [
    {
      ruleId: "data.django_destructive_migration",
      severity: "Critical",
      gatekeeper: true,
      message: "检测到字段删除迁移操作",
      suggestedAction: "确认回滚方案与备份",
      totalFindings: 1,
      totalEvidence: 1,
      fileCount: 1,
      firstEvidence: { path: "dojo/db_migrations/0100_remove.py", lines: [14, 15] },
      files: [
        {
          path: "dojo/db_migrations/0100_remove.py",
          firstLine: 14,
          lastLine: 15,
          entries: [
            {
              finding: report.findings[0],
              findingIndex: 0,
              evidence: { path: "dojo/db_migrations/0100_remove.py", lines: [14, 15] },
              evidenceIndex: 0,
              resolvedPath: "dojo/db_migrations/0100_remove.py",
              firstLine: 14,
            },
          ],
        },
      ],
    },
  ];

  const verdict = buildWorkbenchVerdict(report, grouped, catalogMap);
  assert.equal(verdict.gatekeeperCase, "threshold_and_gatekeeper");
  assert.equal(verdict.primaryCtaLabel, "定位首条高危证据");
  assert.equal(verdict.firstTarget?.path, "dojo/db_migrations/0100_remove.py");
  assert.equal(verdict.firstTarget?.line, 14);
  assert.match(verdict.rationale, /71/);
  assert.match(verdict.rationale, /破坏性数据库迁移风险/);
  assert.deepEqual(verdict.gatekeeperStructuralLines, [
    "dojo/db_migrations/0100_remove.py (RemoveField)",
  ]);
});

test("buildWorkbenchVerdict distinguishes low-score gatekeeper lift from threshold breach", () => {
  const report = makeBaseReport({
    score: 34,
    risk_level: "high",
  });
  const grouped = [
    {
      ruleId: "data.django_destructive_migration",
      severity: "Critical",
      gatekeeper: true,
      message: "破坏性迁移",
      suggestedAction: "确认迁移",
      totalFindings: 1,
      totalEvidence: 1,
      fileCount: 1,
      firstEvidence: { path: "InvenTree/stock/migrations/0088.py", lines: [13] },
      files: [
        {
          path: "InvenTree/stock/migrations/0088.py",
          firstLine: 13,
          lastLine: 13,
          entries: [
            {
              finding: report.findings[0],
              findingIndex: 0,
              evidence: { path: "InvenTree/stock/migrations/0088.py", lines: [13] },
              evidenceIndex: 0,
              resolvedPath: "InvenTree/stock/migrations/0088.py",
              firstLine: 13,
            },
          ],
        },
      ],
    },
  ];

  const verdict = buildWorkbenchVerdict(report, grouped, catalogMap);
  assert.equal(verdict.gatekeeperCase, "lifted_by_gatekeeper");
  assert.match(verdict.headline, /红线一票抬升/);
  assert.match(verdict.rationale, /未达 65 分/);
});

test("buildWorkbenchVerdict and summarizeCoverageGaps split Unanalyzed into not-applicable and static boundaries", () => {
  const report = makeBaseReport({
    score: 0,
    risk_level: "low",
    findings: [],
    rule_outcomes: [
      { rule_id: "r1", state: "NotFound" },
      { rule_id: "r2", state: "NotFound" },
      {
        rule_id: "r3",
        state: "Unanalyzed",
        reasons: [{ reason: "context_not_established", objects: [] }],
      },
      {
        rule_id: "r4",
        state: "Unanalyzed",
        reasons: [{ reason: "context_not_established", objects: [] }],
      },
      {
        rule_id: "r5",
        state: "Unanalyzed",
        reasons: [
          {
            reason: "missing_framework_context",
            objects: [{ path: "netbox/dcim/forms.py" }],
          },
        ],
      },
    ],
    summary: {
      files_changed: 32,
      business_files: 23,
      test_files: 8,
      additions: 220,
      deletions: 45,
      domains: [],
      unanalyzed: [
        { path: "netbox/dcim/forms.py", reason: "missing_framework_context" },
        { path: "netbox/ipam/forms.py", reason: "missing_framework_context" },
        { path: "netbox/dcim/views.py", reason: "unsupported_structure_details" },
      ],
    },
    score_basis: {
      earned_points: 0,
      maximum_points: 112,
      saturation_anchor: 12,
      matched_rule_ids: [],
      gatekeeper_lift: false,
      gatekeeper_finding_rule_ids: [],
      gatekeeper_structural_rule_ids: [],
      gatekeeper_structural_hits: [],
      configuration: {
        preset: "balanced",
        enabled_rules: ["r1", "r2", "r3", "r4", "r5"],
        rule_weights: {},
        thresholds: { medium: 30, high: 65 },
        rule_thresholds: {},
      },
    },
  });

  const verdict = buildWorkbenchVerdict(report, [], catalogMap);
  assert.equal(verdict.firstTarget, null);
  assert.equal(verdict.primaryCtaLabel, "查看变更代码");
  assert.match(verdict.rationale, /3 条记为无法分析/);
  assert.match(verdict.rationale, /2 条因本次变更未涉及/);
  assert.match(verdict.rationale, /1 条触及静态分析边界/);
  assert.match(verdict.nextStepSummary, /32 个变更文件/);

  const coverage = summarizeCoverageGaps(report, 36);
  assert.equal(coverage.hitCount, 0);
  assert.equal(coverage.notFoundCount, 2);
  assert.equal(coverage.unanalyzedCount, 3);
  assert.equal(coverage.unanalyzedNotApplicableCount, 2);
  assert.equal(coverage.unanalyzedBoundaryCount, 1);
  assert.equal(coverage.hasParseDegradation, false);
  assert.equal(coverage.disabledCount, 31);
  assert.equal(coverage.gapFileCount, 3);
  assert.equal(coverage.reasonBuckets[0].reason, "missing_framework_context");
  assert.equal(coverage.reasonBuckets[0].category, "framework");
  assert.ok(coverage.reasonBuckets[0].description.length > 0);
  assert.equal(coverage.reasonBuckets[0].itemCount, 2);
  assert.deepEqual(coverage.reasonBuckets[0].paths, [
    "netbox/dcim/forms.py",
    "netbox/ipam/forms.py",
  ]);
  assert.match(coverage.boundaryNote, /Unanalyzed/);
  assert.match(coverage.boundaryNote, /2 条因本次变更未涉及/);
  assert.match(coverage.boundaryNote, /1 条触及静态分析边界/);
});

test("buildTypicalCaseGuides resolves preferred 4 showcase PRs and supports fallback", () => {
  const dataset = {
    prs: [
      {
        pr_number: 4188,
        repo: "DefectDojo/django-DefectDojo",
        title: "Ports and userinfo",
        status: "ok",
        score: 71,
        risk_level: "high",
        gatekeeper_lift: true,
        finding_count: 38,
        domains: ["data", "code"],
        additions: 2247,
        deletions: 940,
      },
      {
        pr_number: 2890,
        repo: "inventree/InvenTree",
        title: "Consumable field",
        status: "ok",
        score: 34,
        risk_level: "high",
        gatekeeper_lift: true,
        finding_count: 1,
        domains: ["data"],
        additions: 120,
        deletions: 20,
      },
      {
        pr_number: 3757,
        repo: "DefectDojo/django-DefectDojo",
        title: "AuthZv2.0",
        status: "ok",
        score: 44,
        risk_level: "medium",
        gatekeeper_lift: false,
        finding_count: 4,
        domains: ["auth", "api"],
        additions: 510,
        deletions: 90,
      },
      {
        pr_number: 5992,
        repo: "netbox-community/netbox",
        title: "Add display field",
        status: "ok",
        score: 0,
        risk_level: "low",
        gatekeeper_lift: false,
        finding_count: 0,
        domains: [],
        additions: 180,
        deletions: 30,
      },
    ],
  };

  const guides = buildTypicalCaseGuides(dataset, 65);
  assert.deepEqual(
    guides.map((g) => [g.id, g.item.pr_number, g.repoLabel]),
    [
      ["migration_large", 4188, "DefectDojo"],
      ["gatekeeper_lift", 2890, "InvenTree"],
      ["auth_downgrade", 3757, "DefectDojo"],
      ["routine_baseline", 5992, "NetBox"],
    ],
  );

  // Fallback when preferred PR numbers are absent
  const fallbackGuides = buildTypicalCaseGuides(
    {
      prs: [
        { ...dataset.prs[0], pr_number: 9001 },
        { ...dataset.prs[1], pr_number: 9002 },
        { ...dataset.prs[2], pr_number: 9003 },
        { ...dataset.prs[3], pr_number: 9004 },
      ],
    },
    65,
  );
  assert.deepEqual(
    fallbackGuides.map((g) => g.item.pr_number),
    [9001, 9002, 9003, 9004],
  );
});

test("buildTypicalCaseGuides supports dual-stack mixed showcase and per-stack filters", () => {
  const dualDataset = {
    prs: [
      {
        pr_number: 4188,
        repo: "DefectDojo/django-DefectDojo",
        title: "Ports and userinfo",
        status: "ok",
        score: 71,
        risk_level: "high",
        gatekeeper_lift: true,
        finding_count: 12,
        domains: ["data", "code"],
        active_packs: ["python", "workflow", "django", "drf"],
        additions: 2247,
        deletions: 940,
      },
      {
        pr_number: 2890,
        repo: "inventree/InvenTree",
        title: "Consumable field",
        status: "ok",
        score: 34,
        risk_level: "high",
        gatekeeper_lift: true,
        finding_count: 1,
        domains: ["data"],
        active_packs: ["python", "workflow", "django", "drf"],
        additions: 120,
        deletions: 20,
      },
      {
        pr_number: 3757,
        repo: "DefectDojo/django-DefectDojo",
        title: "AuthZv2.0",
        status: "ok",
        score: 44,
        risk_level: "medium",
        gatekeeper_lift: false,
        finding_count: 4,
        domains: ["auth", "api"],
        active_packs: ["python", "workflow", "django", "drf"],
        additions: 510,
        deletions: 90,
      },
      {
        pr_number: 5992,
        repo: "netbox-community/netbox",
        title: "Add display field",
        status: "ok",
        score: 0,
        risk_level: "low",
        gatekeeper_lift: false,
        finding_count: 0,
        domains: [],
        active_packs: ["python", "workflow", "django", "drf"],
        additions: 180,
        deletions: 30,
      },
      {
        pr_number: 2800,
        repo: "Netflix/dispatch",
        title: "Add participants to the Case model",
        status: "ok",
        score: 76,
        risk_level: "high",
        gatekeeper_lift: true,
        finding_count: 7,
        domains: ["api", "data"],
        active_packs: ["python", "workflow", "fastapi", "pydantic", "sqlalchemy", "alembic"],
        additions: 600,
        deletions: 80,
      },
      {
        pr_number: 2913,
        repo: "Netflix/dispatch",
        title: "Enhancement/case search filters",
        status: "ok",
        score: 63,
        risk_level: "high",
        gatekeeper_lift: true,
        finding_count: 5,
        domains: ["code", "data", "workflow"],
        active_packs: ["python", "workflow", "fastapi", "pydantic", "sqlalchemy", "alembic"],
        additions: 300,
        deletions: 40,
      },
      {
        pr_number: 1237,
        repo: "polarsource/polar",
        title: "Rename default embed badge label",
        status: "ok",
        score: 66,
        risk_level: "high",
        gatekeeper_lift: true,
        finding_count: 3,
        domains: ["api", "data"],
        active_packs: ["python", "workflow", "fastapi", "pydantic", "sqlalchemy", "alembic"],
        additions: 40,
        deletions: 25,
      },
      {
        pr_number: 2989,
        repo: "polarsource/polar",
        title: "Scoped access tokens for Subscriptions",
        status: "ok",
        score: 0,
        risk_level: "low",
        gatekeeper_lift: false,
        finding_count: 0,
        domains: [],
        active_packs: ["python", "workflow", "fastapi", "pydantic", "sqlalchemy", "alembic"],
        additions: 90,
        deletions: 10,
      },
    ],
  };

  const mixed = buildTypicalCaseGuides(dualDataset, 65, "all");
  assert.deepEqual(
    mixed.map((g) => [g.stack, g.item.pr_number, g.repoLabel]),
    [
      ["drf", 4188, "DefectDojo"],
      ["fastapi", 2800, "Dispatch"],
      ["drf", 2890, "InvenTree"],
      ["fastapi", 2989, "Polar"],
    ],
  );

  const fastapiOnly = buildTypicalCaseGuides(dualDataset, 65, "fastapi");
  assert.deepEqual(
    fastapiOnly.map((g) => [g.stack, g.item.pr_number, g.repoLabel]),
    [
      ["fastapi", 2800, "Dispatch"],
      ["fastapi", 2913, "Dispatch"],
      ["fastapi", 1237, "Polar"],
      ["fastapi", 2989, "Polar"],
    ],
  );

  const drfOnly = buildTypicalCaseGuides(dualDataset, 65, "drf");
  assert.deepEqual(
    drfOnly.map((g) => [g.stack, g.item.pr_number, g.repoLabel]),
    [
      ["drf", 4188, "DefectDojo"],
      ["drf", 2890, "InvenTree"],
      ["drf", 3757, "DefectDojo"],
      ["drf", 5992, "NetBox"],
    ],
  );
});

test("summarizeCoverageGaps preserves four-layer conservation and exposes unsupported deps", () => {
  const outcomes = Array.from({ length: 18 }, (_, i) => ({
    rule_id: `r${i}`,
    state: i < 2 ? "Hit" : i < 12 ? "NotFound" : "Unanalyzed",
    reasons: i >= 12 ? [{ reason: "context_not_established", objects: [] }] : [],
  }));
  const report = makeBaseReport({
    rule_outcomes: outcomes,
    config_snapshot: {
      schema_version: "config.snapshot.v3",
      preset: "security_focus",
      preset_name: "安全与鉴权专项",
      customized: false,
      active_packs: ["python", "workflow", "fastapi", "pydantic", "sqlalchemy", "alembic"],
      active_pack_rule_count: 34,
      enabled_rule_count: 18,
      disabled_rule_count: 16,
      excluded_by_stack_count: 23,
      skipped_packs: ["django", "drf"],
      pack_resolution_source: "manifest",
      detected_unsupported_deps: ["celery", "redis", "uvicorn"],
    },
    summary: {
      files_changed: 5,
      business_files: 4,
      test_files: 1,
      additions: 80,
      deletions: 10,
      domains: ["auth"],
      unanalyzed: [],
      pack_resolution: {
        active_packs: ["python", "workflow", "fastapi", "pydantic", "sqlalchemy", "alembic"],
        skipped_packs: ["django", "drf"],
        excluded_by_stack: Array.from({ length: 23 }, (_, i) => `django.r${i}`),
        excluded_by_stack_count: 23,
        source: "manifest",
        manifest_files: ["backend/pyproject.toml"],
        detected_packages: ["fastapi", "pydantic", "sqlalchemy", "alembic", "celery", "redis", "uvicorn"],
        detected_unsupported_deps: ["celery", "redis", "uvicorn"],
      },
    },
  });

  const coverage = summarizeCoverageGaps(report, 57);
  assert.equal(coverage.totalRules, 57);
  assert.equal(coverage.activePackRuleCount, 34);
  assert.equal(coverage.excludedByStackCount, 23);
  assert.equal(coverage.disabledCount, 16);
  assert.equal(coverage.hitCount + coverage.notFoundCount + coverage.unanalyzedCount, 18);
  assert.equal(coverage.activePackRuleCount + coverage.excludedByStackCount, 57);
  assert.equal(coverage.packSource, "manifest");
  assert.deepEqual(coverage.manifestFiles, ["backend/pyproject.toml"]);
  assert.deepEqual(coverage.detectedUnsupportedDeps, ["celery", "redis", "uvicorn"]);
});
