import { guides } from "../src/lib/rule-guides.ts";
import examples from "../src/lib/rule-examples.json" with { type: "json" };
import test from "node:test";
import assert from "node:assert/strict";
import { emptyFilters, filterRules, selectRule, originFor } from "../src/lib/rule-browser.ts";
import {
  catalogState,
  evidenceDetail,
  expandPackClosure,
  flattenJumpableEvidence,
  scopePresetToPacks,
  togglePackWithDependencies,
} from "../src/lib/formatters.ts";
import {
  BASIS_KIND_META,
  basisKindMeta,
  dependencyLevelLabel,
  evidenceTypeLabels,
  parseRuleReference,
  riskNatureLabel,
  targetLayerLabels,
  validationLevelLabel,
} from "../src/lib/rule-basis.ts";
import registryJson from "../../backend/data/rules/rule-registry.json" with { type: "json" };

const migration = {
  name: "破坏性数据库迁移风险",
  rule_id: "data.django_destructive_migration",
  domain: "data",
  pack: "django",
  quality_attr: "reliability",
  breaking_impact: "breaking",
  severity: "Critical",
  lifecycle: "validated",
  gatekeeper: true,
  definition: { trigger: "新增 RemoveField" },
  rationale: { observed_problem: "移除列" },
};
const fastapiAuth = {
  name: "FastAPI 路由鉴权依赖移除",
  rule_id: "auth.fastapi_auth_dependency_removed",
  domain: "auth",
  pack: "fastapi",
  quality_attr: "security",
  breaking_impact: "breaking",
  severity: "Critical",
  lifecycle: "implemented",
  gatekeeper: true,
  definition: { trigger: "移除鉴权 Depends" },
  rationale: { observed_problem: "接口未鉴权暴露" },
};
const other = {
  ...migration,
  name: "其他",
  rule_id: "data.other",
  breaking_impact: "none",
  gatekeeper: false,
};
const rules = [other, migration, fastapiAuth];

test("search matches name, ID, trigger, background, pack, and taxonomy labels without case or outer whitespace", () => {
  for (const query of ["数据库", "  DATA.DJANGO ", "removefield", "移除列", "django", "可靠性", "破坏性变更"]) {
    assert.ok(filterRules(rules, { ...emptyFilters, query }).includes(migration), query);
  }
  assert.deepEqual(filterRules(rules, { ...emptyFilters, query: "fastapi" }), [fastapiAuth]);
  assert.deepEqual(filterRules(rules, { ...emptyFilters, query: "安全性" }), [fastapiAuth]);
  assert.deepEqual(filterRules(rules, { ...emptyFilters, query: "unknown" }), []);
});

test("combine all orthogonal constraints and reset in catalog order", () => {
  const filters = {
    query: "移除列",
    pack: "django",
    domain: "data",
    quality_attr: "reliability",
    breaking_impact: "breaking",
    severity: "Critical",
    lifecycle: "validated",
    gate: "yes",
  };
  assert.deepEqual(filterRules(rules, filters), [migration]);
  assert.deepEqual(
    filterRules(rules, { ...filters, breaking_impact: "none", gate: "no" }),
    [other],
  );
  for (const key of ["pack", "domain", "quality_attr", "breaking_impact", "severity", "lifecycle", "query"]) {
    assert.deepEqual(filterRules(rules, { ...filters, [key]: "missing" }), []);
  }
  assert.deepEqual(
    filterRules(rules, { ...emptyFilters, pack: "fastapi", quality_attr: "security", breaking_impact: "breaking" }),
    [fastapiAuth],
  );
  assert.deepEqual(filterRules(rules, emptyFilters), rules);
});

test("selection survives filtering until removed", () => {
  assert.equal(selectRule(rules, migration.rule_id), migration);
  assert.equal(selectRule([other], migration.rule_id), other);
  assert.equal(selectRule([], null), undefined);
});

test("same rule on another report cannot return to stale evidence", () => {
  const report = { pr_number: 4188 };
  const evidence = { lines: [56, 57] };
  const origin = { report, evidence, ruleId: migration.rule_id };
  assert.equal(originFor(report, migration.rule_id, origin), evidence);
  assert.equal(originFor({ ...report }, migration.rule_id, origin), undefined);
  assert.equal(originFor(report, other.rule_id, origin), undefined);
  assert.equal(originFor(null, migration.rule_id, origin), undefined);
});

test("four-layer states distinguish excluded_by_stack, disabled, and recorded terminal states", () => {
  const id = migration.rule_id;
  assert.equal(catalogState({}, id).stateKey, "unavailable");

  const report = {
    rule_outcome_availability: "recorded",
    rule_outcomes: [],
    config_snapshot: {
      active_packs: ["python", "workflow", "django", "drf"],
      excluded_by_stack: [fastapiAuth.rule_id],
      excluded_by_preset: [other.rule_id],
      disabled_by_user: [id],
    },
  };
  const userDisabled = catalogState(report, id, "django");
  assert.equal(userDisabled.stateKey, "disabled");
  assert.match(userDisabled.note, /手动禁用/);

  const presetDisabled = catalogState(report, other.rule_id, "django");
  assert.equal(presetDisabled.stateKey, "disabled");
  assert.match(presetDisabled.note, /预设未启用/);

  const stackExcluded = catalogState(report, fastapiAuth.rule_id, "fastapi");
  assert.equal(stackExcluded.stateKey, "excluded_by_stack");
  assert.equal(stackExcluded.label, "未适用技术栈");
  assert.match(stackExcluded.note, /fastapi/);

  for (const state of ["Hit", "NotFound", "Unanalyzed"]) {
    report.rule_outcomes = [{ rule_id: id, state }];
    assert.equal(catalogState(report, id, "django").stateKey, state);
  }
});

test("pack dependency closure enforces always_on, requires pull-in, and dependent cascade removal", () => {
  const packs = [
    { pack_id: "python", display_name: "Python", always_on: true, requires: [], rule_count: 12 },
    { pack_id: "workflow", display_name: "Workflow", always_on: true, requires: [], rule_count: 1 },
    { pack_id: "django", display_name: "Django", always_on: false, requires: [], rule_count: 12 },
    { pack_id: "drf", display_name: "DRF", always_on: false, requires: ["django"], rule_count: 11 },
    { pack_id: "fastapi", display_name: "FastAPI", always_on: false, requires: [], rule_count: 7 },
  ];
  assert.deepEqual(expandPackClosure(["drf"], packs), ["python", "workflow", "django", "drf"]);
  // Enabling drf automatically activates django
  assert.deepEqual(togglePackWithDependencies(["python", "workflow"], "drf", packs), [
    "python",
    "workflow",
    "django",
    "drf",
  ]);
  // Disabling django cascades to remove drf
  assert.deepEqual(
    togglePackWithDependencies(["python", "workflow", "django", "drf", "fastapi"], "django", packs),
    ["python", "workflow", "fastapi"],
  );
  // always_on packs cannot be toggled off
  assert.deepEqual(
    togglePackWithDependencies(["python", "workflow", "fastapi"], "python", packs),
    ["python", "workflow", "fastapi"],
  );
});

test("scopePresetToPacks projects preset rules and gatekeeper counts strictly inside active packs", () => {
  const catalogMap = new Map(rules.map((r) => [r.rule_id, r]));
  const preset = {
    preset: "balanced",
    name: "均衡全量基线",
    enabled_rules: [other.rule_id, migration.rule_id, fastapiAuth.rule_id],
    rule_weights: {
      [other.rule_id]: 2,
      [migration.rule_id]: 5,
      [fastapiAuth.rule_id]: 5,
    },
    thresholds: { medium: 30, high: 65 },
  };
  const djangoScope = scopePresetToPacks(preset, ["django"], catalogMap);
  assert.deepEqual(djangoScope.enabledRules, [other.rule_id, migration.rule_id]);
  assert.equal(djangoScope.activePackRuleCount, 2);
  assert.equal(djangoScope.gatekeeperCount, 1);
  assert.equal(djangoScope.totalGatekeepersInPool, 1);

  const fastapiScope = scopePresetToPacks(preset, ["fastapi"], catalogMap);
  assert.deepEqual(fastapiScope.enabledRules, [fastapiAuth.rule_id]);
  assert.equal(fastapiScope.activePackRuleCount, 1);
  assert.equal(fastapiScope.gatekeeperCount, 1);
});

test("every benchmark pair has a review guide and valid related rules", () => {
  assert.deepEqual(Object.keys(guides).sort(), Object.keys(examples).sort());
  for (const [id, guide] of Object.entries(guides)) {
    assert.ok(guide.summary && guide.hit.length && guide.miss.length && guide.limit, id);
    assert.equal(guide.review.length, 2, id);
    assert.equal(guide.captions.length, 2, id);
    for (const key of ["hit", "miss"]) {
      assert.ok(examples[id][key].every((file) => file.lines.some((line) => /^[+-]/.test(line))), id);
    }
    for (const related of guide.related ?? []) {
      assert.ok(related !== id && Object.hasOwn(guides, related), related);
    }
  }
});

test("reviewer wording and example captions are searchable", () => {
  for (const query of ["旧数据已经转移", "删除旧数据表"]) {
    assert.deepEqual(filterRules(rules, { ...emptyFilters, query }, guides), [migration]);
  }
});

test("rule-basis maps every basis.kind and reference in rule-registry.json cleanly", () => {
  for (const rule of registryJson.rules) {
    const kind = rule.basis?.kind;
    assert.ok(kind && Object.hasOwn(BASIS_KIND_META, kind), `Unmapped basis.kind: ${kind} (${rule.rule_id})`);
    const meta = basisKindMeta(kind);
    assert.ok(!meta.label.includes("_"), `Raw snake_case label for ${kind}`);
    for (const ref of rule.basis?.references ?? []) {
      assert.ok(!ref.includes("待补充"), `Placeholder reference left in ${rule.rule_id}`);
      const parsed = parseRuleReference(ref);
      assert.ok(parsed.zhSummary.length > 0, `Empty zhSummary for ${ref}`);
      assert.ok(parsed.categoryLabel.length > 0);
    }
  }

  const combined = parseRuleReference(
    "Bandit B113: request_without_timeout & MITRE CWE-400: Uncontrolled Resource Consumption",
  );
  assert.equal(combined.category, "security_standard");
  assert.ok(combined.links.some((l) => l.href === "https://cwe.mitre.org/data/definitions/400.html"));
  assert.ok(combined.links.some((l) => l.label === "Bandit B113"));
  assert.match(combined.zhSummary, /CWE-400/);

  const doiRef = parseRuleReference("Cabral and Marques, ECOOP 2007, DOI 10.1007/978-3-540-73589-2_8");
  assert.equal(doiRef.category, "literature");
  assert.ok(doiRef.links.some((l) => l.href === "https://doi.org/10.1007/978-3-540-73589-2_8"));

  assert.match(riskNatureLabel("pr_intrinsic"), /变更内生风险/);
  assert.match(dependencyLevelLabel("framework"), /框架级/);
  assert.equal(targetLayerLabels(["ast_syntax", "diff_delta"]), "AST 语法层、Diff 变更增量层");
  assert.equal(evidenceTypeLabels(["code_slice", "metric_value"]), "源码片段切片、度量指标值");
  assert.match(validationLevelLabel("literature_inherited"), /文献与规范继承/);
});

test("flattenJumpableEvidence prioritizes gatekeeper and higher severity findings first", () => {
  const catalogMap = new Map(rules.map((r) => [r.rule_id, r]));
  const report = {
    files: [
      { path: "dojo/endpoint/utils.py" },
      { path: "dojo/models.py" },
      { path: "dojo/db_migrations/0100.py" },
    ],
    score_basis: { gatekeeper_finding_rule_ids: [migration.rule_id] },
    findings: [
      {
        rule_id: "code.deep_control_flow",
        severity: "medium",
        message: "deep",
        suggested_action: "split",
        evidence: [
          {
            path: "dojo/endpoint/utils.py",
            lines: [136],
            nesting_depth: 7,
            depth_threshold: 4,
            over_depth_node_count: 19,
          },
        ],
      },
      {
        rule_id: "data.other",
        severity: "high",
        message: "high non-gk",
        suggested_action: "check",
        evidence: [{ path: "dojo/models.py", lines: [10] }],
      },
      {
        rule_id: migration.rule_id,
        severity: "critical",
        message: "destructive",
        suggested_action: "backup",
        evidence: [{ path: "dojo/db_migrations/0100.py", lines: [52] }],
      },
    ],
  };

  const ordered = flattenJumpableEvidence(report, catalogMap);
  assert.deepEqual(
    ordered.map((x) => x.ruleId),
    [migration.rule_id, "data.other", "code.deep_control_flow"],
  );
  assert.equal(
    evidenceDetail(ordered[2].evidence),
    "最高嵌套深度 7（阈值 4） · 同作用域 19 处超限",
  );
});
