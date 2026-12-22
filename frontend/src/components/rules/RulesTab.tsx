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
import { summarizeCoverageGaps } from "@/lib/workbench-insights";
import {
  catalogState,
  DOMAIN_LABELS,
  evidenceDetail,
  findingAbsenceCopy,
  outcomesRecorded,
  ruleDomain,
  ruleLabel,
} from "@/lib/formatters";
import type { Evidence, Report, RuleCatalogItem } from "@/types/audit";
import { DomainIcon, GatekeeperPill, OutcomePill, SeverityPill } from "@/components/shared/Badges";
import { TermHint } from "@/components/shared/TermHint";

type Props = {
  report: Report;
  catalog: RuleCatalogItem[];
  catalogMap: Map<string, RuleCatalogItem>;
  initialStateFilter?: string;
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
  initialStateFilter = "all",
  onLocate,
  onOpenRuleCard,
}: Props) {
  const [expandedRules, setExpandedRules] = useState<Record<string, boolean>>({});
  const [expandedFiles, setExpandedFiles] = useState<Record<string, boolean>>({});
  const [gapsExpanded, setGapsExpanded] = useState(false);
  const [expandedGapReasons, setExpandedGapReasons] = useState<Record<string, boolean>>({});
  const [stateFilter, setStateFilter] = useState(initialStateFilter);
  const [domainFilter, setDomainFilter] = useState("all");
  const [gatekeeperOnly, setGatekeeperOnly] = useState(false);

  const groupedRules = useMemo(
    () => groupFindingsByRuleAndFile(report, catalogMap),
    [report, catalogMap],
  );
  const coverageGaps = useMemo(
    () => summarizeCoverageGaps(report, catalog.length || 36),
    [report, catalog.length],
  );

  const isRuleExpanded = (ruleId: string, index: number): boolean => {
    if (ruleId in expandedRules) return expandedRules[ruleId];
    return index === 0;
  };

  const recorded = outcomesRecorded(report);
  const outcomeSummary = recorded
    ? `命中 ${coverageGaps.hitCount} · 未发现 ${coverageGaps.notFoundCount} · 无法分析 ${coverageGaps.unanalyzedCount}（未涉及 ${coverageGaps.notInvolvedRuleCount} / 静态边界 ${coverageGaps.boundaryRuleCount}）`
    : "评估状态未记录";

  const filteredCatalog = catalog.filter((rule) => {
    if (domainFilter !== "all" && rule.domain !== domainFilter) return false;
    if (gatekeeperOnly && !rule.gatekeeper) return false;
    if (stateFilter === "all") return true;
    const st = catalogState(report, rule.rule_id);
    if (stateFilter === "Unanalyzed:boundary") {
      return st.stateKey === "Unanalyzed" && st.unanalyzedSubstate === "boundary";
    }
    if (stateFilter === "Unanalyzed:not_involved") {
      return st.stateKey === "Unanalyzed" && st.unanalyzedSubstate === "not_involved";
    }
    return st.stateKey === stateFilter;
  });

  const isFileExpanded = (ruleId: string, fileGroup: FileEvidenceGroup, fileCount: number): boolean => {
    const key = `${ruleId}::${fileGroup.path}`;
    if (key in expandedFiles) return expandedFiles[key];
    return fileCount <= 2 && fileGroup.entries.length <= 5;
  };

  const toggleRule = (ruleId: string, index: number) => {
    const current = isRuleExpanded(ruleId, index);
    setExpandedRules((prev) => ({ ...prev, [ruleId]: !current }));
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

        {coverageGaps.gapItemCount > 0 && (
          <div className="border-b border-[#d8dee4] bg-[#fbfcfe] text-xs text-[#45576b]">
            <button
              type="button"
              onClick={() => setGapsExpanded((v) => !v)}
              aria-expanded={gapsExpanded}
              className="flex w-full flex-wrap items-center justify-between gap-2 px-4 py-2.5 text-left transition hover:bg-[#f6f8fa]"
            >
              <span className="flex min-w-0 flex-wrap items-center gap-x-2 gap-y-1">
                <AlertCircle size={14} className="shrink-0 text-[#9a6700]" />
                <strong className="font-semibold text-[#1f2328]">
                  本次静态分析边界（{coverageGaps.gapItemCount} 项 · 涉及 {coverageGaps.gapFileCount} 个文件，不视作安全通过）
                </strong>
                <span className="text-[#59636e]">
                  {coverageGaps.reasonBuckets.map((b) => `${b.label} ×${b.itemCount}`).join(" · ")}
                </span>
              </span>
              <span className="inline-flex shrink-0 items-center gap-1 font-medium text-[#0969da]">
                {gapsExpanded ? "收起清单" : "展开按原因分组清单"}
                {gapsExpanded ? <ChevronDown size={13} /> : <ChevronRight size={13} />}
              </span>
            </button>

            {gapsExpanded && (
              <div className="space-y-2.5 border-t border-[#d8dee4] bg-white px-4 py-3 text-[#1f2328]">
                {coverageGaps.reasonBuckets.map((bucket) => {
                  const showAll = Boolean(expandedGapReasons[bucket.reason]);
                  const visiblePaths = showAll ? bucket.paths : bucket.paths.slice(0, 8);
                  const isSoftPath = bucket.category === "path_boundary";
                  return (
                    <div
                      key={bucket.reason}
                      className={`rounded-md border p-2.5 ${
                        isSoftPath
                          ? "border-[#d8dee4] bg-[#f6f8fa]/70"
                          : "border-[#e5d59c] bg-[#fffef5]"
                      }`}
                    >
                      <div className="mb-1 flex items-center justify-between gap-2">
                        <span className={`font-semibold ${isSoftPath ? "text-[#1f2328]" : "text-[#6a4c00]"}`}>
                          {bucket.label}
                          <span
                            className={`ml-1.5 rounded-full px-1.5 py-0.5 font-mono text-[10.5px] ${
                              isSoftPath ? "bg-[#eaeef2] text-[#45576b]" : "bg-[#fff3b0] text-[#6a4c00]"
                            }`}
                          >
                            {bucket.paths.length} 文件 / {bucket.itemCount} 项
                          </span>
                        </span>
                        {bucket.paths.length > 8 && (
                          <button
                            type="button"
                            onClick={() =>
                              setExpandedGapReasons((prev) => ({
                                ...prev,
                                [bucket.reason]: !showAll,
                              }))
                            }
                            className="text-[11px] font-medium text-[#0969da] hover:underline"
                          >
                            {showAll ? "收起" : `展开全部 ${bucket.paths.length} 个文件`}
                          </button>
                        )}
                      </div>
                      <p className="mt-0 mb-2 text-[11px] text-[#59636e]">{bucket.explanation}</p>
                      <div className="flex flex-wrap gap-1.5">
                        {visiblePaths.map((p) => (
                          <code
                            key={p}
                            className="rounded border border-[#d8dee4] bg-white px-2 py-0.5 font-mono text-[11px] text-[#45576b]"
                          >
                            {p}
                          </code>
                        ))}
                      </div>
                    </div>
                  );
                })}
              </div>
            )}
          </div>
        )}

        {groupedRules.length > 0 ? (
          <div className="divide-y divide-[#d8dee4]">
            {groupedRules.map((group, groupIdx) => {
              const isOpen = isRuleExpanded(group.ruleId, groupIdx);
              return (
                <article key={group.ruleId}>
                  <button
                    type="button"
                    onClick={() => toggleRule(group.ruleId, groupIdx)}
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

      {/* Complete Active-Rule Evaluation Table */}
      <section className="overflow-hidden rounded-lg border border-[#d0d7de] bg-white">
        <div className="flex flex-wrap items-center justify-between gap-2 border-b border-[#d0d7de] bg-[#f6f8fa] px-4 py-3">
          <div>
            <h2 className="inline-flex items-center gap-1.5 text-sm font-semibold text-[#1f2328]">
              {catalog.length || 36} 条活跃规则评估结果明细
              <TermHint termKey="unanalyzed" />
            </h2>
            <p className="text-xs text-[#59636e]">
              每条已启用规则均记录明确评估状态（Hit / NotFound / Unanalyzed）；未发现与无法分析均不构成安全证明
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
              仅看红线 (Gatekeeper)
            </label>
            <select
              value={stateFilter}
              onChange={(e) => setStateFilter(e.target.value)}
              className="rounded-md border border-[#d0d7de] bg-white px-2.5 py-1 text-xs text-[#1f2328]"
            >
              <option value="all">全部评估状态</option>
              <option value="Hit">命中 (Hit)</option>
              <option value="NotFound">未发现 (NotFound)</option>
              <option value="Unanalyzed">无法分析 (全部 Unanalyzed)</option>
              <option value="Unanalyzed:boundary">无法分析 · 存在静态边界</option>
              <option value="Unanalyzed:not_involved">无法分析 · 未涉及目标对象</option>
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

        {/* Inline State Glossary Strip */}
        <div className="grid gap-2 border-b border-[#eaeef2] bg-[#fbfcfe] px-4 py-2.5 text-[11.5px] text-[#526478] md:grid-cols-3">
          <div>
            <strong className="text-[#cf222e]">Hit（命中）</strong>：检测到明确风险特征，生成证据并计入去重评分。
          </div>
          <div>
            <strong className="text-[#1a7f37]">NotFound（未发现）</strong>：在适用上下文内完整扫描且未命中（非全局安全证明）。
          </div>
          <div>
            <strong className="text-[#9a6700]">Unanalyzed（无法分析）</strong>：区分“本次未涉及目标对象（正常跳过）”与“静态分析边界（框架/动态语法/解析降级）”，均<strong>不视作通过</strong>。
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
                <th className="px-3 py-2.5">评估结果</th>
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
                      {st.note && (
                        <small
                          className={`mt-0.5 block text-[11px] ${
                            st.unanalyzedSubstate === "not_involved" ? "text-[#59636e]" : "text-[#9a6700]"
                          }`}
                        >
                          {st.note}
                        </small>
                      )}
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
