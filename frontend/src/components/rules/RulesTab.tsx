"use client";

import { useMemo, useState } from "react";
import {
  AlertCircle,
  ArrowUpRight,
  ChevronDown,
  ChevronRight,
  CircleHelp,
  FileCode2,
  ShieldAlert,
} from "lucide-react";
import { groupFindingsByRuleAndFile, type FileEvidenceGroup } from "@/lib/evidence-groups";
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

function lineRangeLabel(group: FileEvidenceGroup): string {
  if (group.firstLine === null) return "文件级证据";
  if (group.lastLine !== null && group.lastLine !== group.firstLine) {
    return `L${group.firstLine}..L${group.lastLine}`;
  }
  return `L${group.firstLine}`;
}

export function RulesTab({
  report,
  catalog,
  catalogMap,
  onLocate,
  onOpenRuleCard,
}: Props) {
  const [expandedRules, setExpandedRules] = useState<Record<string, boolean>>({});
  const [expandedFiles, setExpandedFiles] = useState<Record<string, boolean>>({});
  const [stateFilter, setStateFilter] = useState("all");
  const [domainFilter, setDomainFilter] = useState("all");
  const [gatekeeperOnly, setGatekeeperOnly] = useState(false);

  const groupedRules = useMemo(
    () => groupFindingsByRuleAndFile(report, catalogMap),
    [report, catalogMap],
  );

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

  const isFileExpanded = (ruleId: string, fileGroup: FileEvidenceGroup, fileCount: number): boolean => {
    const key = `${ruleId}::${fileGroup.path}`;
    if (key in expandedFiles) return expandedFiles[key];
    return fileCount <= 2 && fileGroup.entries.length <= 5;
  };

  const toggleRule = (ruleId: string) => {
    setExpandedRules((prev) => ({ ...prev, [ruleId]: !prev[ruleId] }));
  };

  const toggleFile = (ruleId: string, fileGroup: FileEvidenceGroup, fileCount: number) => {
    const key = `${ruleId}::${fileGroup.path}`;
    const current = isFileExpanded(ruleId, fileGroup, fileCount);
    setExpandedFiles((prev) => ({ ...prev, [key]: !current }));
  };

  const expandAll = () => {
    const nextRules: Record<string, boolean> = {};
    const nextFiles: Record<string, boolean> = {};
    for (const group of groupedRules) {
      nextRules[group.ruleId] = true;
      for (const file of group.files) {
        nextFiles[`${group.ruleId}::${file.path}`] = true;
      }
    }
    setExpandedRules(nextRules);
    setExpandedFiles(nextFiles);
  };

  const collapseAll = () => {
    const nextRules: Record<string, boolean> = {};
    const nextFiles: Record<string, boolean> = {};
    for (const group of groupedRules) {
      nextRules[group.ruleId] = false;
      for (const file of group.files) {
        nextFiles[`${group.ruleId}::${file.path}`] = false;
      }
    }
    setExpandedRules(nextRules);
    setExpandedFiles(nextFiles);
  };

  return (
    <div className="space-y-4">
      {/* Two-Level Rule -> File -> Evidence Accordion */}
      <section className="overflow-hidden rounded-lg border border-[#d0d7de] bg-white">
        <div className="flex flex-wrap items-center justify-between gap-2 border-b border-[#d0d7de] bg-[#f6f8fa] px-4 py-3">
          <div>
            <h2 className="text-sm font-semibold text-[#1f2328]">本次命中线索 (按规则与文件聚合)</h2>
            <p className="text-xs text-[#59636e]">
              {groupedRules.length} 条命中规则 · 共 {report.findings.length} 条线索 · {outcomeSummary}
            </p>
          </div>
          <div className="flex items-center gap-1.5">
            {groupedRules.length > 0 && (
              <>
                <button type="button" onClick={expandAll} className="primer-btn px-2 py-1 text-xs">
                  全部展开
                </button>
                <button type="button" onClick={collapseAll} className="primer-btn px-2 py-1 text-xs">
                  全部折叠
                </button>
              </>
            )}
            <span className="rounded-full bg-[#eaeef2] px-2.5 py-0.5 text-xs font-semibold text-[#1f2328]">
              {groupedRules.length} 规则 / {report.findings.length} 线索
            </span>
          </div>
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

        {groupedRules.length > 0 ? (
          <div className="divide-y divide-[#d8dee4]">
            {groupedRules.map((group) => {
              const isOpen = Boolean(expandedRules[group.ruleId]);
              return (
                <article key={group.ruleId}>
                  <button
                    type="button"
                    onClick={() => toggleRule(group.ruleId)}
                    aria-expanded={isOpen}
                    className="flex w-full items-center gap-3 px-4 py-3 text-left transition hover:bg-[#f6f8fa]"
                  >
                    <span className="shrink-0 text-[#cf222e]">
                      <DomainIcon domain={ruleDomain(group.ruleId)} size={16} />
                    </span>
                    <div className="min-w-0 flex-1">
                      <div className="flex flex-wrap items-center gap-2">
                        <strong className="text-[13px] font-semibold text-[#1f2328]">
                          {ruleLabel(group.ruleId, catalogMap)}
                        </strong>
                        <code className="font-mono text-[11px] text-[#59636e]">{group.ruleId}</code>
                        {group.gatekeeper && <GatekeeperPill compact />}
                        {group.totalFindings > 1 && (
                          <span className="rounded-full bg-[#ffebe9] px-1.5 py-0.5 font-mono text-[10px] font-semibold text-[#cf222e]">
                            ×{group.totalFindings} 命中
                          </span>
                        )}
                      </div>
                      <p className="mt-0.5 truncate text-xs text-[#59636e]">{group.message}</p>
                    </div>
                    <SeverityPill severity={group.severity} />
                    <span className="shrink-0 text-xs text-[#59636e]">
                      {group.fileCount} 文件 · {group.totalEvidence} 证据
                    </span>
                    {isOpen ? <ChevronDown size={15} /> : <ChevronRight size={15} />}
                  </button>

                  {isOpen && (
                    <div className="space-y-3 border-t border-[#d8dee4] bg-[#f6f8fa] px-4 py-3 text-xs">
                      <div className="flex flex-wrap items-center justify-between gap-2">
                        <p className="m-0 text-[#1f2328]">
                          <strong>复核建议：</strong>
                          {group.suggestedAction}
                        </p>
                        <button
                          type="button"
                          onClick={() => onOpenRuleCard(group.ruleId)}
                          className="primer-btn px-2 py-1 text-xs"
                        >
                          查看规则卡片
                        </button>
                      </div>

                      <div className="space-y-2">
                        {group.files.map((fileGroup) => {
                          const fileOpen = isFileExpanded(group.ruleId, fileGroup, group.fileCount);
                          return (
                            <div
                              key={fileGroup.path}
                              className="overflow-hidden rounded-md border border-[#d0d7de] bg-white"
                            >
                              <button
                                type="button"
                                onClick={() => toggleFile(group.ruleId, fileGroup, group.fileCount)}
                                aria-expanded={fileOpen}
                                className="flex w-full items-center justify-between gap-2 bg-[#f6f8fa]/70 px-3 py-2 text-left transition hover:bg-[#eaeef2]/70"
                              >
                                <div className="flex min-w-0 flex-1 items-center gap-2">
                                  {fileOpen ? (
                                    <ChevronDown size={14} className="shrink-0 text-[#59636e]" />
                                  ) : (
                                    <ChevronRight size={14} className="shrink-0 text-[#59636e]" />
                                  )}
                                  <FileCode2 size={14} className="shrink-0 text-[#0969da]" />
                                  <strong className="truncate font-mono text-xs text-[#1f2328]">
                                    {fileGroup.path}
                                  </strong>
                                </div>
                                <div className="flex shrink-0 items-center gap-2 text-[11px] text-[#59636e]">
                                  <code className="rounded bg-white px-1.5 py-0.5 font-mono text-[#0969da]">
                                    {lineRangeLabel(fileGroup)}
                                  </code>
                                  <span className="rounded-full bg-[#eaeef2] px-2 py-0.5 font-semibold text-[#1f2328]">
                                    {fileGroup.entries.length} 处证据
                                  </span>
                                </div>
                              </button>

                              {fileOpen && (
                                <div className="divide-y divide-[#d8dee4] border-t border-[#d8dee4]">
                                  {fileGroup.entries.map((entry) => {
                                    const ev = entry.evidence;
                                    const lines = ev.lines ?? [];
                                    const detail = evidenceDetail(ev);
                                    return (
                                      <div
                                        key={`${entry.findingIndex}-${entry.evidenceIndex}-${ev.node_id ?? ""}`}
                                        className="flex flex-wrap items-center justify-between gap-2 px-3 py-2"
                                      >
                                        <div className="min-w-0 flex-1">
                                          <div className="flex flex-wrap items-center gap-2 text-[11px] text-[#59636e]">
                                            <code className="rounded bg-[#f6f8fa] px-1.5 py-0.5 font-mono text-[#0969da]">
                                              {lines.length ? lines.map((l) => `L${l}`).join(", ") : "文件级证据"}
                                            </code>
                                            {ev.node_kind && <span>{ev.node_kind}</span>}
                                            {ev.qualified_name && (
                                              <span className="font-mono text-[#1f2328]">{ev.qualified_name}</span>
                                            )}
                                            {detail && <span>· {detail}</span>}
                                          </div>
                                          {entry.finding.message !== group.message && (
                                            <p className="mt-1 mb-0 text-[11px] text-[#59636e]">
                                              {entry.finding.message}
                                            </p>
                                          )}
                                        </div>
                                        <button
                                          type="button"
                                          onClick={() => onLocate(ev)}
                                          className="primer-btn text-xs"
                                        >
                                          定位代码 <ArrowUpRight size={13} />
                                        </button>
                                      </div>
                                    );
                                  })}
                                </div>
                              )}
                            </div>
                          );
                        })}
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

      {/* Complete Active-Rule Three-State Catalog Table */}
      <section className="overflow-hidden rounded-lg border border-[#d0d7de] bg-white">
        <div className="flex flex-wrap items-center justify-between gap-2 border-b border-[#d0d7de] bg-[#f6f8fa] px-4 py-3">
          <div>
            <h2 className="text-sm font-semibold text-[#1f2328]">
              {catalog.length || 36} 条活跃研究规则三态矩阵
            </h2>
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
                    <td className="px-3 py-2.5 text-xs whitespace-nowrap text-[#59636e]">{rule.domain_label}</td>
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
