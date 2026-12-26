import type { Evidence, PackSummary, Report, RuleCatalogItem } from "@/types/audit";

export const emptyFilters = {
  query: "",
  pack: "",
  domain: "",
  quality_attr: "",
  breaking_impact: "",
  severity: "",
  lifecycle: "",
  gate: "",
};
export type RuleFilters = typeof emptyFilters;
export type RuleOrigin = { report: Report; evidence: Evidence; ruleId: string };

const QUALITY_QUERY_LABELS: Record<string, string> = {
  security: "安全性",
  compatibility: "兼容性",
  reliability: "可靠性",
  maintainability: "可维护性",
  process: "过程协同",
};

const IMPACT_QUERY_LABELS: Record<string, string> = {
  breaking: "破坏性变更",
  contract_change: "契约变化",
  none: "无破坏影响",
};

export function originFor(report: Report | null, ruleId: string, origin?: RuleOrigin) {
  return report && origin?.report === report && origin.ruleId === ruleId ? origin.evidence : undefined;
}

export function filterRules(
  catalog: RuleCatalogItem[],
  filters: RuleFilters,
  descriptions: Record<string, { summary: string; captions: string[]; hit: string[] }> = {},
  packMap?: Map<string, PackSummary>,
) {
  const query = filters.query.trim().toLowerCase();
  return catalog.filter((r) => {
    if (filters.pack && r.pack !== filters.pack) return false;
    if (filters.domain && r.domain !== filters.domain) return false;
    if (filters.quality_attr && r.quality_attr !== filters.quality_attr) return false;
    if (filters.breaking_impact && r.breaking_impact !== filters.breaking_impact) return false;
    if (filters.severity && r.severity !== filters.severity) return false;
    if (filters.lifecycle && r.lifecycle !== filters.lifecycle) return false;
    if (filters.gate && r.gatekeeper !== (filters.gate === "yes")) return false;
    if (!query) return true;
    const guide = descriptions[r.rule_id];
    const packMeta = r.pack ? packMap?.get(r.pack) : undefined;
    return [
      guide?.summary,
      ...(guide?.hit ?? []),
      ...(guide?.captions ?? []),
      r.name,
      r.rule_id,
      r.pack,
      packMeta?.display_name,
      r.quality_attr,
      r.quality_attr ? QUALITY_QUERY_LABELS[r.quality_attr] : undefined,
      r.breaking_impact,
      r.breaking_impact ? IMPACT_QUERY_LABELS[r.breaking_impact] : undefined,
      r.trigger,
      r.definition?.trigger,
      r.definition?.target,
      ...Object.values(r.rationale ?? {}),
    ].some((value) => value?.toLowerCase().includes(query));
  });
}

export function selectRule(rules: RuleCatalogItem[], id: string | null) {
  return rules.find((rule) => rule.rule_id === id) ?? rules[0];
}
