"use client";

import { useMemo, useState } from "react";
import { ChevronDown, ChevronRight, Search, X } from "lucide-react";
import { DOMAIN_LABELS, DOMAIN_ORDER, packDisplayName } from "@/lib/formatters";
import type { AuditConfig, PackSummary, RuleCatalogItem } from "@/types/audit";
import { DomainIcon, GatekeeperPill, PackPill } from "@/components/shared/Badges";

type Props = {
  catalog: RuleCatalogItem[];
  packMap?: Map<string, PackSummary>;
  skippedPacks?: string[];
  excludedByStackCount?: number;
  config: AuditConfig;
  onToggleRule: (ruleId: string) => void;
  onUpdateWeight: (ruleId: string, weight: number) => void;
};

export function RuleWeightsMatrix({
  catalog,
  packMap,
  skippedPacks = [],
  excludedByStackCount = 0,
  config,
  onToggleRule,
  onUpdateWeight,
}: Props) {
  const [query, setQuery] = useState("");
  const [expandedDomains, setExpandedDomains] = useState<Record<string, boolean>>({});

  const normalizedQuery = query.trim().toLowerCase();

  const rulesByDomain = useMemo(() => {
    return DOMAIN_ORDER.map((domain) => {
      const domainItems = catalog.filter((r) => r.domain === domain);
      const visibleItems = normalizedQuery
        ? domainItems.filter((r) =>
            `${r.name} ${r.rule_id} ${r.pack}`.toLowerCase().includes(normalizedQuery),
          )
        : domainItems;
      return {
        domain,
        label: DOMAIN_LABELS[domain],
        totalCount: domainItems.length,
        enabledCount: domainItems.filter((r) => config.enabled_rules.includes(r.rule_id)).length,
        items: visibleItems,
      };
    }).filter((g) => g.items.length > 0);
  }, [catalog, config.enabled_rules, normalizedQuery]);

  const isDomainOpen = (domain: string): boolean => {
    if (normalizedQuery) return true;
    return Boolean(expandedDomains[domain]);
  };

  const toggleDomain = (domain: string) => {
    setExpandedDomains((prev) => ({ ...prev, [domain]: !prev[domain] }));
  };

  const expandAll = () => {
    const next: Record<string, boolean> = {};
    for (const d of DOMAIN_ORDER) next[d] = true;
    setExpandedDomains(next);
  };

  const collapseAll = () => {
    setExpandedDomains({});
  };

  return (
    <section className="space-y-3">
      {/* Compact Search + Expand/Collapse Toolbar */}
      <div className="flex flex-wrap items-center justify-between gap-2 rounded-lg border border-[#d0d7de] bg-white px-3 py-2">
        <label className="flex min-w-[200px] flex-1 items-center gap-2 rounded-md border border-[#d0d7de] bg-[#f6f8fa] px-2.5 py-1 text-xs focus-within:border-[#0969da] focus-within:bg-white">
          <Search size={13} className="shrink-0 text-[#59636e]" />
          <input
            value={query}
            onChange={(e) => setQuery(e.target.value)}
            placeholder="搜索规则名称、ID 或规则包以调整开关与权重…"
            className="min-w-0 flex-1 bg-transparent text-xs text-[#1f2328] outline-none"
          />
          {query && (
            <button
              type="button"
              onClick={() => setQuery("")}
              className="text-[#59636e] hover:text-[#1f2328]"
              aria-label="清空搜索"
            >
              <X size={12} />
            </button>
          )}
        </label>
        <div className="flex items-center gap-1.5 text-xs">
          <button type="button" onClick={expandAll} className="primer-btn px-2 py-1 text-xs">
            全部展开
          </button>
          <button type="button" onClick={collapseAll} className="primer-btn px-2 py-1 text-xs">
            全部折叠
          </button>
        </div>
      </div>

      {rulesByDomain.map((group) => {
        const open = isDomainOpen(group.domain);
        return (
          <div
            key={group.domain}
            className="overflow-hidden rounded-lg border border-[#d0d7de] bg-white"
          >
            <button
              type="button"
              onClick={() => toggleDomain(group.domain)}
              aria-expanded={open}
              className="flex w-full items-center justify-between bg-[#f6f8fa] px-4 py-2.5 text-left text-xs font-semibold text-[#1f2328] transition hover:bg-[#eef2f6]"
            >
              <span className="flex items-center gap-2">
                {open ? (
                  <ChevronDown size={14} className="text-[#59636e]" />
                ) : (
                  <ChevronRight size={14} className="text-[#59636e]" />
                )}
                <span className="text-[#0969da]">
                  <DomainIcon domain={group.domain} size={14} />
                </span>
                <span>{group.label}</span>
              </span>
              <span className="flex items-center gap-2 text-[#59636e]">
                <span className="font-mono">
                  {group.enabledCount} / {group.totalCount} 启用
                </span>
                <span className="font-medium text-[#0969da]">{open ? "收起" : "展开"}</span>
              </span>
            </button>

            {open && (
              <div className="divide-y divide-[#d8dee4] border-t border-[#d0d7de]">
                {group.items.map((rule) => {
                  const enabled = config.enabled_rules.includes(rule.rule_id);
                  const weight = config.rule_weights[rule.rule_id] ?? rule.default_weight;
                  return (
                    <div
                      key={rule.rule_id}
                      className={`flex flex-wrap items-center justify-between gap-3 px-4 py-2.5 text-xs ${
                        enabled ? "bg-white" : "bg-[#f6f8fa]/60 opacity-75"
                      }`}
                    >
                      <label className="flex min-w-[220px] flex-1 cursor-pointer items-start gap-2.5 select-none">
                        <input
                          type="checkbox"
                          checked={enabled}
                          onChange={() => onToggleRule(rule.rule_id)}
                          className="mt-0.5 accent-[#0969da]"
                        />
                        <div>
                          <div className="flex flex-wrap items-center gap-1.5">
                            <strong className="font-semibold text-[#1f2328]">{rule.name}</strong>
                            {rule.pack && (
                              <PackPill
                                pack={rule.pack}
                                label={packDisplayName(rule.pack, packMap)}
                                alwaysOn={packMap?.get(rule.pack)?.always_on}
                                compact
                              />
                            )}
                            {rule.gatekeeper && <GatekeeperPill compact />}
                          </div>
                          <code className="font-mono text-[11px] text-[#59636e]">{rule.rule_id}</code>
                        </div>
                      </label>

                      <div className="flex items-center gap-2.5">
                        <input
                          type="range"
                          min={0}
                          max={5}
                          step={1}
                          value={weight}
                          disabled={!enabled}
                          onChange={(e) => onUpdateWeight(rule.rule_id, Number(e.target.value))}
                          className="w-24 accent-[#0969da]"
                        />
                        <output className="w-5 text-right font-mono text-xs font-semibold text-[#1f2328]">
                          {weight}
                        </output>
                      </div>
                    </div>
                  );
                })}
              </div>
            )}
          </div>
        );
      })}

      {rulesByDomain.length === 0 && (
        <div className="rounded-lg border border-[#d0d7de] bg-white p-6 text-center text-xs text-[#59636e]">
          没有匹配的规则，请清空搜索词后重试。
        </div>
      )}

      {excludedByStackCount > 0 && (
        <p className="rounded-md border border-dashed border-[#c5d0dc] bg-[#f6f8fa] px-3.5 py-2.5 text-xs text-[#59636e]">
          另有 <strong className="font-mono text-[#1f2328]">{excludedByStackCount}</strong> 条规则属于当前未激活的规则包
          {skippedPacks.length > 0 ? `（${skippedPacks.join("、")}）` : ""}，已按技术栈作用域自动隐藏。
        </p>
      )}
    </section>
  );
}
