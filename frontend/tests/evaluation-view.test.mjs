import test from "node:test";
import assert from "node:assert/strict";
import summary from "../src/lib/evaluation-summary.json" with { type: "json" };
import {
  EMPTY_MATRIX_FILTERS,
  filterRuleEmpiricalRows,
  findRuleEmpiricalRow,
  formatPct,
  hasRealWorldHit,
} from "../src/lib/evaluation-types.ts";

test("evaluation summary snapshot preserves core counts and isolation invariants", () => {
  assert.equal(summary.schema_version, "prisk.eval.frontend-summary.v1");
  assert.equal(summary.core_engine_diff_lines, 0);
  assert.equal(summary.golden_benchmark.rules_covered, 57);
  assert.equal(summary.golden_benchmark.total_cases, 183);
  assert.equal(summary.golden_benchmark.pass_rate, 1);

  assert.equal(summary.drf_baseline.total_prs, 240);
  assert.equal(summary.fastapi_heldout_blind.total_prs, 120);
  assert.equal(summary.fastapi_heldout_blind.django_drf_leaks, 0);
  assert.equal(summary.fastapi_heldout_blind.four_layer_conservation_passed, true);

  assert.equal(summary.fastapi_3repo_final.total_prs, 240);
  assert.equal(summary.fastapi_3repo_final.repos.length, 3);
  assert.equal(summary.fastapi_3repo_final.zero_misactivation_passed, true);
  assert.equal(summary.fastapi_3repo_final.four_layer_conservation_passed, true);

  assert.equal(summary.dogfooding_isolated.physically_isolated, true);
  assert.equal(summary.dogfooding_isolated.commits_analyzed, 30);
  assert.equal(summary.dogfooding_isolated.django_drf_leaks, 0);

  assert.equal(summary.per_rule.length, 57);
  const totalGolden = summary.per_rule.reduce((acc, row) => acc + row.golden_cases.total, 0);
  assert.equal(totalGolden, 183);

  const blindStage = summary.convergence.stages.find((s) => s.stage_id === "task064_mealie_blind");
  assert.ok(blindStage);
  assert.ok(blindStage.note.includes(String(summary.fastapi_heldout_blind.score_summary.mean)));

  const raw = JSON.stringify(summary);
  assert.doesNotMatch(raw, /([A-Za-z]:\\|\/Users\/|14805|Obsidian_Data|prisk-eval-v22)/i);
});

test("filterRuleEmpiricalRows filters accurately by pack, lifecycle, evidence, scope, and query", () => {
  const rows = summary.per_rule;

  const v22NewRows = filterRuleEmpiricalRows(rows, { ...EMPTY_MATRIX_FILTERS, scope: "v22_new" });
  assert.equal(v22NewRows.length, 21);
  assert.ok(v22NewRows.every((r) => r.is_v22_new));

  const generalStackRows = filterRuleEmpiricalRows(rows, { ...EMPTY_MATRIX_FILTERS, scope: "general_stack" });
  const drfStackRows = filterRuleEmpiricalRows(rows, { ...EMPTY_MATRIX_FILTERS, scope: "drf_stack" });
  const fastapiStackRows = filterRuleEmpiricalRows(rows, { ...EMPTY_MATRIX_FILTERS, scope: "fastapi_stack" });
  assert.equal(generalStackRows.length, 13);
  assert.equal(drfStackRows.length, 23);
  assert.equal(fastapiStackRows.length, 21);
  assert.equal(generalStackRows.length + drfStackRows.length + fastapiStackRows.length, 57);

  const fastapiRows = filterRuleEmpiricalRows(rows, { ...EMPTY_MATRIX_FILTERS, pack: "fastapi" });
  assert.equal(fastapiRows.length, 7);
  assert.ok(fastapiRows.every((r) => r.pack === "fastapi"));

  const blindHitRows = filterRuleEmpiricalRows(rows, { ...EMPTY_MATRIX_FILTERS, evidence: "blind_hit" });
  assert.ok(blindHitRows.length >= 10);
  assert.ok(blindHitRows.every((r) => (r.mealie_blind_120?.hit_prs ?? 0) > 0));

  const probeOnlyRows = filterRuleEmpiricalRows(rows, { ...EMPTY_MATRIX_FILTERS, evidence: "probe_only" });
  assert.ok(probeOnlyRows.some((r) => r.rule_id === "code.fastapi_blocking_call_in_async_route"));
  assert.ok(probeOnlyRows.every((r) => (r.history_probe?.tp_commits ?? 0) > 0));

  const goldenOnlyRows = filterRuleEmpiricalRows(rows, { ...EMPTY_MATRIX_FILTERS, evidence: "golden_only" });
  assert.ok(goldenOnlyRows.every((r) => !hasRealWorldHit(r)));

  const queryMatch = filterRuleEmpiricalRows(rows, { ...EMPTY_MATRIX_FILTERS, query: "alembic_destructive" });
  assert.equal(queryMatch.length, 1);
  assert.equal(queryMatch[0].rule_id, "data.alembic_destructive_migration");
});

test("findRuleEmpiricalRow and formatPct return accurate per-rule details", () => {
  const blocking = findRuleEmpiricalRow(summary, "code.fastapi_blocking_call_in_async_route");
  assert.ok(blocking);
  assert.equal(blocking.lifecycle, "validated");
  assert.equal(blocking.history_probe?.tp_commits, 2);
  assert.ok(blocking.history_probe?.samples?.length === 2);
  assert.match(blocking.history_probe.samples[0].url, /^https:\/\/github\.com\/mealie-recipes\/mealie\/commit\/[0-9a-f]{40}$/);
  assert.equal(formatPct(0.1417), "14.2%");
});
