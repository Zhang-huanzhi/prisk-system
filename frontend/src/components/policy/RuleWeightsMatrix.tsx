"use client";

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
  const rulesByDomain = DOMAIN_ORDER.map((domain) => ({
    domain,
    label: DOMAIN_LABELS[domain],
    items: catalog.filter((r) => r.domain === domain),
  })).filter((g) => g.items.length > 0);

  return (
    <section className="space-y-3">
      {rulesByDomain.map((group) => (
        <div key={group.domain} className="overflow-hidden rounded-lg border border-[#d0d7de] bg-white">
          <div className="flex items-center justify-between border-b border-[#d0d7de] bg-[#f6f8fa] px-4 py-2 text-xs font-semibold text-[#1f2328]">
            <span className="flex items-center gap-1.5">
              <span className="text-[#0969da]">
                <DomainIcon domain={group.domain} size={14} />
              </span>
              {group.label}
            </span>
            <span className="text-[#59636e]">
              {group.items.filter((r) => config.enabled_rules.includes(r.rule_id)).length} / {group.items.length} 启用
            </span>
          </div>

          <div className="divide-y divide-[#d8dee4]">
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
        </div>
      ))}

      {excludedByStackCount > 0 && (
        <p className="rounded-md border border-dashed border-[#c5d0dc] bg-[#f6f8fa] px-3.5 py-2.5 text-xs text-[#59636e]">
          另有 <strong className="font-mono text-[#1f2328]">{excludedByStackCount}</strong> 条规则属于当前未激活的规则包
          {skippedPacks.length > 0 ? `（${skippedPacks.join("、")}）` : ""}，已按技术栈作用域自动隐藏。
        </p>
      )}
    </section>
  );
}
