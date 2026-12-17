import type { Evidence, Report, RuleCatalogItem } from "@/types/audit";

export const emptyFilters = { query: "", domain: "", severity: "", lifecycle: "", gate: "" };
export type RuleFilters = typeof emptyFilters;
export type RuleOrigin = { report: Report; evidence: Evidence; ruleId: string };

export function originFor(report: Report | null, ruleId: string, origin?: RuleOrigin) {
  return report && origin?.report === report && origin.ruleId === ruleId ? origin.evidence : undefined;
}

export function filterRules(
  catalog: RuleCatalogItem[], filters: RuleFilters,
  descriptions: Record<string, { summary: string; captions: string[]; hit: string[] }> = {},
) {
  const query = filters.query.trim().toLowerCase();
  return catalog.filter(r => {
    if (filters.domain && r.domain !== filters.domain) return false;
    if (filters.severity && r.severity !== filters.severity) return false;
    if (filters.lifecycle && r.lifecycle !== filters.lifecycle) return false;
    if (filters.gate && r.gatekeeper !== (filters.gate === "yes")) return false;
    if (!query) return true;
    const guide = descriptions[r.rule_id];
    return [guide?.summary, ...(guide?.hit ?? []), ...(guide?.captions ?? []), r.name, r.rule_id, r.trigger, r.definition?.trigger, r.definition?.target,
      ...Object.values(r.rationale ?? {})].some(value => value?.toLowerCase().includes(query));
  });
}

export function selectRule(rules: RuleCatalogItem[], id: string | null) {
  return rules.find(rule => rule.rule_id === id) ?? rules[0];
}
