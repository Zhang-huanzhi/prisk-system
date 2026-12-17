"use client";

import { useState } from "react";
import { ChevronDown, ChevronRight, Info } from "lucide-react";
import type { InlineRuleGroup } from "@/lib/evidence-groups";
import { evidenceDetail, ruleDomain, ruleLabel } from "@/lib/formatters";
import type { Evidence, RuleCatalogItem } from "@/types/audit";
import { DomainIcon, GatekeeperPill, SeverityPill } from "@/components/shared/Badges";

type Props = {
  group: InlineRuleGroup;
  catalogMap: Map<string, RuleCatalogItem>;
  focused?: boolean;
  onOpenRuleCard: (ruleId: string, evidence?: Evidence) => void;
};

/**
 * GitHub PR Review Comment style inline finding annotation embedded directly
 * under the matched diff line (or file top). Collapses repeated hits of the
 * same rule on the same anchor into a single expandable card.
 */
export function InlineFindingCard({
  group,
  catalogMap,
  focused = false,
  onOpenRuleCard,
}: Props) {
  const [expanded, setExpanded] = useState(false);
  const { finding, items } = group;
  const primary = items[0];
  const meta = catalogMap.get(finding.rule_id);
  const primaryDetail = primary ? evidenceDetail(primary.evidence) : "";
  const extraCount = items.length - 1;

  return (
    <div
      className={`mx-3 my-2 rounded-md border bg-white text-[13px] shadow-xs ${
        focused ? "border-[#d4a72c] ring-2 ring-[#d4a72c]/35" : "border-[#ff8182]"
      }`}
    >
      <div className="flex flex-wrap items-center justify-between gap-2 border-b border-[#ffd8d8] bg-[#ffebe9]/60 px-3 py-1.5">
        <div className="flex flex-wrap items-center gap-2">
          <span className="text-[#cf222e]">
            <DomainIcon domain={ruleDomain(finding.rule_id)} size={14} />
          </span>
          <strong className="font-semibold text-[#1f2328]">
            {ruleLabel(finding.rule_id, catalogMap)}
          </strong>
          <code className="font-mono text-[11px] text-[#59636e]">{finding.rule_id}</code>
          <SeverityPill severity={finding.severity} />
          {meta?.gatekeeper && <GatekeeperPill compact />}
          {extraCount > 0 && (
            <span className="rounded-full bg-white px-2 py-0.5 font-mono text-[10px] font-semibold text-[#cf222e]">
              共 {items.length} 处同类命中
            </span>
          )}
        </div>

        <button
          type="button"
          onClick={() => onOpenRuleCard(finding.rule_id, primary?.evidence)}
          className="inline-flex items-center gap-1 rounded border border-[#d0d7de] bg-white px-2 py-0.5 text-[11px] font-medium text-[#1f2328] hover:border-[#0969da] hover:text-[#0969da]"
        >
          <Info size={12} /> 规则卡片
        </button>
      </div>

      <div className="space-y-1.5 px-3 py-2 text-xs text-[#1f2328]">
        <p className="m-0 leading-relaxed">{finding.message}</p>
        {primary && primaryDetail && (
          <div className="inline-flex flex-wrap items-center gap-1.5 rounded bg-[#f6f8fa] px-2 py-0.5 font-mono text-[11px] text-[#59636e]">
            <span>特征：{primaryDetail}</span>
            {primary.evidence.qualified_name && <span>· {primary.evidence.qualified_name}</span>}
          </div>
        )}

        {extraCount > 0 && (
          <div className="pt-1">
            <button
              type="button"
              onClick={() => setExpanded((v) => !v)}
              className="inline-flex items-center gap-1 text-[11px] font-medium text-[#0969da] hover:underline"
            >
              {expanded ? <ChevronDown size={13} /> : <ChevronRight size={13} />}
              {expanded ? "收起同类证据明细" : `展开其余 ${extraCount} 处同类证据`}
            </button>
            {expanded && (
              <ul className="mt-1.5 space-y-1 rounded border border-[#d8dee4] bg-[#f6f8fa] p-2 font-mono text-[11px] text-[#59636e]">
                {items.slice(1).map((pair, idx) => {
                  const lines = pair.evidence.lines ?? [];
                  const detail = evidenceDetail(pair.evidence);
                  return (
                    <li key={`${pair.evidence.node_id ?? idx}-${idx}`} className="flex flex-wrap items-center gap-1.5">
                      <span className="text-[#0969da]">
                        {lines.length ? lines.map((l) => `L${l}`).join(", ") : "文件级"}
                      </span>
                      {pair.evidence.qualified_name && (
                        <span className="text-[#1f2328]">{pair.evidence.qualified_name}</span>
                      )}
                      {detail && <span>· {detail}</span>}
                    </li>
                  );
                })}
              </ul>
            )}
          </div>
        )}

        <p className="m-0 text-[#59636e]">
          <strong className="font-medium text-[#1f2328]">复核建议：</strong>
          {finding.suggested_action}
        </p>
      </div>
    </div>
  );
}
