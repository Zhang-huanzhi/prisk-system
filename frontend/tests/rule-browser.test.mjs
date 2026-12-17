import { guides } from "../src/lib/rule-guides.ts";
import examples from "../src/lib/rule-examples.json" with { type: "json" };
import test from "node:test";
import assert from "node:assert/strict";
import { emptyFilters, filterRules, selectRule, originFor } from "../src/lib/rule-browser.ts";
import { catalogState } from "../src/lib/formatters.ts";

const migration = {
  name: "破坏性数据库迁移风险", rule_id: "data.django_destructive_migration",
  domain: "data", severity: "Critical", lifecycle: "validated", gatekeeper: true,
  definition: { trigger: "新增 RemoveField" }, rationale: { observed_problem: "移除列" }
};
const other = { ...migration, name: "其他", rule_id: "data.other", gatekeeper: false };
const rules = [other, migration];

test("search matches name, ID, trigger and background without case or outer whitespace", () => {
  for (const query of ["数据库", "  DATA.DJANGO ", "removefield", "移除列"]) {
    assert.ok(filterRules(rules, { ...emptyFilters, query }).includes(migration));
  }
  assert.deepEqual(filterRules(rules, { ...emptyFilters, query: "unknown" }), []);
});

test("combine all five constraints and reset in catalog order", () => {
  const filters = { query: "移除列", domain: "data", severity: "Critical", lifecycle: "validated", gate: "yes" };
  assert.deepEqual(filterRules(rules, filters), [migration]);
  assert.deepEqual(filterRules(rules, { ...filters, gate: "no" }), [other]);
  for (const key of ["severity", "domain", "lifecycle", "query"]) {
    assert.deepEqual(filterRules(rules, { ...filters, [key]: "missing" }), []);
  }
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

test("historical and disabled rules are distinct from recorded terminal states", () => {
  const id = migration.rule_id;
  assert.equal(catalogState({}, id).stateKey, "unavailable");
  const report = { rule_outcome_availability: "recorded", rule_outcomes: [] };
  assert.equal(catalogState(report, id).stateKey, "disabled");
  for (const state of ["Hit", "NotFound", "Unanalyzed"]) {
    report.rule_outcomes = [{ rule_id: id, state }];
    assert.equal(catalogState(report, id).stateKey, state);
  }
});

test("every benchmark pair has a review guide and valid related rules", () => {
  assert.deepEqual(Object.keys(guides).sort(), Object.keys(examples).sort());
  for (const [id, guide] of Object.entries(guides)) {
    assert.ok(guide.summary && guide.hit.length && guide.miss.length && guide.limit, id);
    assert.equal(guide.review.length, 2, id);
    assert.equal(guide.captions.length, 2, id);
    for (const key of ["hit", "miss"]) {
      assert.ok(examples[id][key].every(file => file.lines.some(line => /^[+-]/.test(line))), id);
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
