"use client";

import { useState } from "react";
import {
  AlertCircle,
  ArrowUpRight,
  ChevronDown,
  ChevronRight,
  CircleHelp,
  ShieldAlert,
} from "lucide-react";
import {
  catalogState,
  DOMAIN_LABELS,
  evidenceDetail,
  findingAbsenceCopy,
  outcomesRecorded,
  reasonText,
  ruleDomain,
  ruleLabel,
} from "@/lib/formatters";
import type { Evidence, Report, RuleCatalogItem } from "@/types/audit";
import { DomainIcon, GatekeeperPill, OutcomePill, SeverityPill } from "@/components/shared/Badges";

type Props = {
  report: Report;
  catalog: RuleCatalogItem[];
  catalogMap: Map<string, RuleCatalogItem>;
  onLocate: (evidence: Evidence) => void;
  onOpenRuleCard: (ruleId: string) => void;
};

export function RulesTab({
  report,
  catalog,
  catalogMap,
  onLocate,
  onOpenRuleCard,
}: Props) {
  const [expandedKey, setExpandedKey] = useState<string | null>(null);
  const [stateFilter, setStateFilter] = useState("all");
  const [domainFilter, setDomainFilter] = useState("all");
  const [gatekeeperOnly, setGatekeeperOnly] = useState(false);

  const recorded = outcomesRecorded(report);
  const outcomes = recorded && report.rule_outcomes ? report.rule_outcomes : [];
  const outcomeSummary = recorded
    ? `命中 ${outcomes.filter((o) => o.state === "Hit").length} · 未发现 ${outcomes.filter((o) => o.state === "NotFound").length} · 无法分析 ${outcomes.filter((o) => o.state === "Unanalyzed").length}`
    : "终态未记录";

  const filteredCatalog = catalog.filter((rule) => {
    if (domainFilter !== "all" && rule.domain !== domainFilter) return false;
    if (gatekeeperOnly && !rule.gatekeeper) return false;
    if (stateFilter === "all") return true;
    return catalogState(report, rule.rule_id).stateKey === stateFilter;
  });

  return (
    <div className="space-y-4">
      {/* Matched Findings Accordion */}
      <section className="overflow-hidden rounded-lg border border-[#d0d7de] bg-white">
        <div className="flex items-center justify-between border-b border-[#d0d7de] bg-[#f6f8fa] px-4 py-3">
          <div>
            <h2 className="text-sm font-semibold text-[#1f2328]">本次命中线索 (Findings)</h2>
            <p className="text-xs text-[#59636e]">
              {report.findings.length} 条命中 · {outcomeSummary} · 点击展开证据节点或直达代码行内批注
            </p>
          </div>
          <span className="rounded-full bg-[#eaeef2] px-2.5 py-0.5 text-xs font-semibold text-[#1f2328]">
            {report.findings.length}
          </span>
        </div>

        {report.summary.unanalyzed && report.summary.unanalyzed.length > 0 && (
          <div className="flex items-start gap-2 border-b border-[#d4a72c] bg-[#fff8c5] px-4 py-2.5 text-xs text-[#6a4c00]">
            <AlertCircle size={15} className="mt-0.5 shrink-0" />
            <span>
              {report.summary.unanalyzed.length} 项变更存在分析缺口（不视作代码安全通过）：
              {report.summary.unanalyzed
                .map((item) => `${item.path || "本次变更"} (${reasonText(item.reason)})`)
                .join("；")}
            </span>
          </div>
        )}

        {report.findings.length > 0 ? (
          <div className="divide-y divide-[#d8dee4]">
            {report.findings.map((finding, idx) => {
              const key = `${finding.rule_id}-${idx}`;
              const isOpen = expandedKey === key;
              const meta = catalogMap.get(finding.rule_id);
              return (
                <article key={key}>
                  <button
                    type="button"
                    onClick={() => setExpandedKey(isOpen ? null : key)}
                    aria-expanded={isOpen}
                    className="flex w-full items-center gap-3 px-4 py-3 text-left transition hover:bg-[#f6f8fa]"
                  >
                    <span className="shrink-0 text-[#cf222e]">
                      <DomainIcon domain={ruleDomain(finding.rule_id)} size={16} />
                    </span>
                    <div className="min-w-0 flex-1">
                      <div className="flex flex-wrap items-center gap-2">
                        <strong className="text-[13px] font-semibold text-[#1f2328]">
                          {ruleLabel(finding.rule_id, catalogMap)}
                        </strong>
                        <code className="font-mono text-[11px] text-[#59636e]">{finding.rule_id}</code>
                        {meta?.gatekeeper && <GatekeeperPill compact />}
                      </div>
                      <p className="mt-0.5 truncate text-xs text-[#59636e]">{finding.message}</p>
                    </div>
                    <SeverityPill severity={finding.severity} />
                    <span className="shrink-0 text-xs text-[#59636e]">{finding.evidence.length} 证据</span>
                    {isOpen ? <ChevronDown size={15} /> : <ChevronRight size={15} />}
                  </button>

                  {isOpen && (
                    <div className="space-y-2.5 border-t border-[#d8dee4] bg-[#f6f8fa] px-4 py-3 text-xs">
                      <p className="m-0 text-[#1f2328]">
                        <strong>复核建议：</strong>
                        {finding.suggested_action}
                      </p>
                      <div className="space-y-2">
                        {finding.evidence.map((ev, eIdx) => (
                          <div
                            key={`${ev.node_id ?? eIdx}-${eIdx}`}
                            className="flex flex-wrap items-center justify-between gap-2 rounded-md border border-[#d0d7de] bg-white px-3 py-2"
                          >
                            <div className="min-w-0 flex-1">
                              <strong className="block truncate font-mono text-xs text-[#1f2328]">{ev.path}</strong>
                              <div className="mt-0.5 flex flex-wrap items-center gap-2 text-[11px] text-[#59636e]">
                                <code className="rounded bg-[#f6f8fa] px-1.5 py-0.5 font-mono text-[#0969da]">
                                  {ev.lines.length ? ev.lines.map((l) => `L${l}`).join(", ") : "文件级证据"}
                                </code>
                                {ev.node_kind && <span>{ev.node_kind}</span>}
                                {ev.qualified_name && <span className="font-mono">{ev.qualified_name}</span>}
                                {evidenceDetail(ev) && <span>· {evidenceDetail(ev)}</span>}
                              </div>
                            </div>
                            <button
                              type="button"
                              onClick={() => onLocate(ev)}
                              className="primer-btn text-xs"
                            >
                              定位代码 <ArrowUpRight size={13} />
                            </button>
                          </div>
                        ))}
                      </div>
                    </div>
                  )}
                </article>
              );
            })}
          </div>
        ) : (
          <div className="flex flex-col items-center gap-2 p-8 text-center text-xs text-[#59636e]">
            <CircleHelp size={20} />
            <p>{findingAbsenceCopy(report)}</p>
          </div>
        )}
      </section>

      {/* Complete 24-Rule Three-State Catalog Table */}
      <section className="overflow-hidden rounded-lg border border-[#d0d7de] bg-white">
        <div className="flex flex-wrap items-center justify-between gap-2 border-b border-[#d0d7de] bg-[#f6f8fa] px-4 py-3">
          <div>
            <h2 className="text-sm font-semibold text-[#1f2328]">24 条研究规则三态矩阵</h2>
            <p className="text-xs text-[#59636e]">
              每条已启用规则均记录显式终态（Hit / NotFound / Unanalyzed）；未发现不是代码安全结论
            </p>
          </div>

          <div className="flex flex-wrap items-center gap-2">
            <label className="inline-flex cursor-pointer items-center gap-1.5 rounded-md border border-[#d0d7de] bg-white px-2.5 py-1 text-xs text-[#1f2328] select-none">
              <input
                type="checkbox"
                checked={gatekeeperOnly}
                onChange={(e) => setGatekeeperOnly(e.target.checked)}
                className="accent-[#cf222e]"
              />
              <ShieldAlert size={12} className="text-[#cf222e]" />
              仅看 Gatekeeper
            </label>
            <select
              value={stateFilter}
              onChange={(e) => setStateFilter(e.target.value)}
              className="rounded-md border border-[#d0d7de] bg-white px-2.5 py-1 text-xs text-[#1f2328]"
            >
              <option value="all">全部终态</option>
              <option value="Hit">命中 (Hit)</option>
              <option value="NotFound">未发现 (NotFound)</option>
              <option value="Unanalyzed">无法分析 (Unanalyzed)</option>
              <option value="disabled">未启用</option>
            </select>
            <select
              value={domainFilter}
              onChange={(e) => setDomainFilter(e.target.value)}
              className="rounded-md border border-[#d0d7de] bg-white px-2.5 py-1 text-xs text-[#1f2328]"
            >
              <option value="all">全部关注域</option>
              {Object.entries(DOMAIN_LABELS).map(([k, v]) => (
                <option key={k} value={k}>
                  {v}
                </option>
              ))}
            </select>
          </div>
        </div>

        <div className="overflow-x-auto">
          <table className="w-full border-collapse text-left text-[13px]">
            <thead>
              <tr className="border-b border-[#d0d7de] bg-[#f6f8fa] text-xs font-semibold text-[#59636e]">
                <th className="w-10 px-3 py-2.5" />
                <th className="px-3 py-2.5">规则名称 / ID</th>
                <th className="px-3 py-2.5">关注域</th>
                <th className="px-3 py-2.5">严重度</th>
                <th className="px-3 py-2.5">本次终态</th>
                <th className="px-3 py-2.5 text-right">操作</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-[#d8dee4]">
              {filteredCatalog.map((rule) => {
                const st = catalogState(report, rule.rule_id);
                return (
                  <tr key={rule.rule_id} className="hover:bg-[#f6f8fa]/70">
                    <td className="px-3 py-2.5 text-[#0969da]">
                      <DomainIcon domain={rule.domain} size={15} />
                    </td>
                    <td className="px-3 py-2.5">
                      <div className="flex flex-wrap items-center gap-1.5">
                        <strong className="font-semibold text-[#1f2328]">{rule.name}</strong>
                        {rule.gatekeeper && <GatekeeperPill compact />}
                      </div>
                      <code className="block font-mono text-[11px] text-[#59636e]">{rule.rule_id}</code>
                      {st.note && <small className="mt-0.5 block text-[11px] text-[#9a6700]">{st.note}</small>}
                    </td>
                    <td className="px-3 py-2.5 text-xs text-[#59636e] whitespace-nowrap">{rule.domain_label}</td>
                    <td className="px-3 py-2.5">
                      <SeverityPill severity={rule.severity} />
                    </td>
                    <td className="px-3 py-2.5">
                      <OutcomePill stateKey={st.stateKey} label={st.label} />
                    </td>
                    <td className="px-3 py-2.5 text-right">
                      <button
                        type="button"
                        onClick={() => onOpenRuleCard(rule.rule_id)}
                        className="primer-btn px-2 py-1 text-xs"
                      >
                        规则卡片
                      </button>
                    </td>
                  </tr>
                );
              })}
              {filteredCatalog.length === 0 && (
                <tr>
                  <td colSpan={6} className="p-8 text-center text-xs text-[#59636e]">
                    没有符合当前筛选条件的规则。
                  </td>
                </tr>
              )}
            </tbody>
          </table>
        </div>
      </section>
    </div>
  );
}
