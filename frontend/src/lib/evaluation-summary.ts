import rawSummary from "./evaluation-summary.json";
import {
  EMPTY_MATRIX_FILTERS,
  filterRuleEmpiricalRows,
  findRuleEmpiricalRow,
  formatPct,
  hasRealWorldHit,
  type EvaluationSummary,
  type RuleEmpiricalRow,
  type RuleMatrixFilters,
} from "./evaluation-types";

export const EVALUATION_SUMMARY = rawSummary as unknown as EvaluationSummary;

export function getRuleEmpiricalStats(ruleId: string): RuleEmpiricalRow | undefined {
  return findRuleEmpiricalRow(EVALUATION_SUMMARY, ruleId);
}

export {
  EMPTY_MATRIX_FILTERS,
  filterRuleEmpiricalRows,
  findRuleEmpiricalRow,
  formatPct,
  hasRealWorldHit,
  type EvaluationSummary,
  type RuleEmpiricalRow,
  type RuleMatrixFilters,
};
