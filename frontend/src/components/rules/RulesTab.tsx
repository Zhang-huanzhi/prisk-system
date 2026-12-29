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
  packDisplayName,
  ruleDomain,
  ruleLabel,
} from "@/lib/formatters";
import type { Evidence, PackSummary, Report, RuleCatalogItem } from "@/types/audit";
import {
  DomainIcon,
  GatekeeperPill,
  OutcomePill,
  PackPill,
  SeverityPill,
} from "@/components/shared/Badges";
import { TermHint } from "@/components/shared/TermHint";

type Props = {
  report: Report;
  catalog: RuleCatalogItem[];
  catalogMap: Map<string, RuleCatalogItem>;
  packs?: PackSummary[];
  packMap?: Map<string, PackSummary>;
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
  packs = [],
  packMap,
  initialStateFilter = "all",
  onLocate,
  onOpenRuleCard,
}: Props) {
  const [expandedRules, setExpandedRules] = useState<Record<string, boolean>>({});
  const [expandedFiles, setExpandedFiles] = useState<Record<string, boolean>>({});
  const [gapsExpanded, setGapsExpanded] = useState(false);
  const [glossaryExpanded, setGlossaryExpanded] = useState(false);
  const [expandedGapReasons, setExpandedGapReasons] = useState<Record<string, boolean>>({});
  const [stateFilter, setStateFilter] = useState(initialStateFilter);
  const [domainFilter, setDomainFilter] = useState("all");
  const [packFilter, setPackFilter] = useState("all");
  const [showExcludedByStack, setShowExcludedByStack] = useState(
    initialStateFilter === "excluded_by_stack",
  );
  const [gatekeeperOnly, setGatekeeperOnly] = useState(false);

  const groupedRules = useMemo(
    () => groupFindingsByRuleAndFile(report, catalogMap),
    [report, catalogMap],
  );
  const coverageGaps = useMemo(
    () => summarizeCoverageGaps(report, catalog.length || 57),
    [report, catalog.length],
  );

  const isRuleExpanded = (ruleId: string, index: number): boolean => {
    if (ruleId in expandedRules) return expandedRules[ruleId];
    return index === 0;
  };

  const recorded = outcomesRecorded(report);
  const outcomeSummary = recorded
    ? `命中 ${coverageGaps.hitCount} · 未发现 ${coverageGaps.notFoundCount} · 无法分析 ${coverageGaps.unanalyzedCount}（未涉及 ${coverageGaps.unanalyzedNotApplicableCount} / 静态边界 ${coverageGaps.unanalyzedBoundaryCount}）`
    : "评估状态未记录";

  const includeStackExcluded =
    showExcludedByStack ||
    stateFilter === "excluded_by_stack" ||
    (packFilter !== "all" && coverageGaps.skippedPacks.includes(packFilter));

  const availablePackIds = useMemo(() => {
    const ordered = packs.length > 0
      ? packs.map((p) => p.pack_id)
      : [...new Set(catalog.map((r) => r.pack).filter(Boolean))];
    if (includeStackExcluded || coverageGaps.activePacks.length === 0) return ordered;
    const activeSet = new Set(coverageGaps.activePacks);
    return ordered.filter((pid) => activeSet.has(pid));
  }, [packs, catalog, includeStackExcluded, coverageGaps.activePacks]);

  const filteredCatalog = catalog.filter((rule) => {
    const st = catalogState(report, rule.rule_id, rule.pack);
    if (st.stateKey === "excluded_by_stack" && !includeStackExcluded) return false;
    if (packFilter !== "all" && rule.pack !== packFilter) return false;
    if (domainFilter !== "all" && rule.domain !== domainFilter) return false;
    if (gatekeeperOnly && !rule.gatekeeper) return false;
    if (stateFilter === "all") return true;
    if (stateFilter === "Unanalyzed:boundary") {
      return st.stateKey === "Unanalyzed" && st.unanalyzedKind === "boundary";
    }
    if (stateFilter === "Unanalyzed:not_applicable") {
      return st.stateKey === "Unanalyzed" && st.unanalyzedKind === "not_applicable";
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
          <div
            className={`border-b text-xs ${
              coverageGaps.hasParseDegradation
                ? "border-[#d4a72c]/70 bg-[#fff8c5]/70 text-[#6a4c00]"
                : "border-[#d8dee4] bg-[#f6f8fa]/90 text-[#45576b]"
            }`}
          >
            <button
              type="button"
              onClick={() => setGapsExpanded((v) => !v)}
              aria-expanded={gapsExpanded}
              className={`flex w-full flex-wrap items-center justify-between gap-2 px-4 py-2.5 text-left transition ${
                coverageGaps.hasParseDegradation ? "hover:bg-[#fff8c5]" : "hover:bg-[#eaeef2]/70"
              }`}
            >
              <span className="flex min-w-0 flex-wrap items-center gap-x-2 gap-y-1">
                <AlertCircle
                  size={14}
                  className={`shrink-0 ${coverageGaps.hasParseDegradation ? "text-[#9a6700]" : "text-[#59636e]"}`}
                />
                <strong className="font-semibold text-[#1f2328]">
                  静态分析边界（{coverageGaps.gapItemCount} 处 · 涉及 {coverageGaps.gapFileCount} 个文件，按三态原则保守跳过）
                </strong>
                <span className="text-[#59636e]">
                  {coverageGaps.reasonBuckets.map((b) => `${b.label} (${b.paths.length} 文件)`).join(" · ")}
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
                  return (
                    <div
                      key={bucket.reason}
                      className={`rounded-md border p-2.5 ${
                        bucket.category === "parse"
                          ? "border-[#e5d59c] bg-[#fffef5]"
                          : "border-[#d8dee4] bg-[#fbfcfe]"
                      }`}
                    >
                      <div className="mb-1 flex items-center justify-between gap-2">
                        <span className="font-semibold text-[#1f2328]">
                          {bucket.label}
                          <span className="ml-1.5 rounded-full bg-[#eaeef2] px-1.5 py-0.5 font-mono text-[10.5px] text-[#45576b]">
                            {bucket.paths.length} 文件 / {bucket.itemCount} 处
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
                      <p className="mb-2 text-[11px] text-[#59636e]">{bucket.description}</p>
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
            <h2 className="inline-flex flex-wrap items-center gap-1.5 text-sm font-semibold text-[#1f2328]">
              已激活 {coverageGaps.activePackRuleCount} 条规则评估结果明细
              <TermHint termKey="unanalyzed" />
              {coverageGaps.excludedByStackCount > 0 && (
                <span className="rounded-full border border-dashed border-[#c5d0dc] bg-white px-2 py-0.2 text-[11px] font-medium text-[#526478]">
                  另按栈跳过 {coverageGaps.excludedByStackCount} 条
                </span>
              )}
            </h2>
            <p className="text-xs text-[#59636e]">
              每条已启用规则均记录明确评估状态（Hit / NotFound / Unanalyzed）；按技术栈未激活的规则不进入评估结果，也不计入无法分析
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
              仅看红线
            </label>
            {coverageGaps.excludedByStackCount > 0 && (
              <label className="inline-flex cursor-pointer items-center gap-1.5 rounded-md border border-dashed border-[#c5d0dc] bg-white px-2.5 py-1 text-xs text-[#526478] select-none">
                <input
                  type="checkbox"
                  checked={includeStackExcluded}
                  onChange={(e) => {
                    const checked = e.target.checked;
                    setShowExcludedByStack(checked);
                    if (!checked) {
                      if (stateFilter === "excluded_by_stack") {
                        setStateFilter("all");
                      }
                      if (packFilter !== "all" && coverageGaps.skippedPacks.includes(packFilter)) {
                        setPackFilter("all");
                      }
                    }
                  }}
                  className="accent-[#0969da]"
                />
                显示按栈跳过 (+{coverageGaps.excludedByStackCount})
              </label>
            )}
            <select
              aria-label="按评估状态筛选"
              value={stateFilter}
              onChange={(e) => {
                const next = e.target.value;
                setStateFilter(next);
                if (next === "excluded_by_stack") setShowExcludedByStack(true);
              }}
              className="rounded-md border border-[#d0d7de] bg-white px-2.5 py-1 text-xs text-[#1f2328]"
            >
              <option value="all">全部评估状态</option>
              <option value="Hit">命中 (Hit)</option>
              <option value="NotFound">未发现 (NotFound)</option>
              <option value="Unanalyzed">无法分析 · 全部 (Unanalyzed)</option>
              <option value="Unanalyzed:boundary">无法分析 · 静态分析边界</option>
              <option value="Unanalyzed:not_applicable">无法分析 · 本次未涉及</option>
              <option value="disabled">策略未启用</option>
              {coverageGaps.excludedByStackCount > 0 && (
                <option value="excluded_by_stack">未适用技术栈 (excluded_by_stack)</option>
              )}
            </select>
            <select
              aria-label="按规则包筛选"
              value={packFilter}
              onChange={(e) => setPackFilter(e.target.value)}
              className="rounded-md border border-[#d0d7de] bg-white px-2.5 py-1 text-xs text-[#1f2328]"
            >
              <option value="all">全部规则包</option>
              {availablePackIds.map((pid) => (
                <option key={pid} value={pid}>
                  {pid} · {packDisplayName(pid, packMap)}
                </option>
              ))}
            </select>
            <select
              aria-label="按关注域筛选"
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

        {/* Collapsible Four-Layer State Glossary Strip */}
        <div className="border-b border-[#eaeef2] bg-[#fbfcfe] text-[11.5px] text-[#526478]">
          <button
            type="button"
            onClick={() => setGlossaryExpanded((v) => !v)}
            aria-expanded={glossaryExpanded}
            className="flex w-full items-center justify-between gap-2 px-4 py-2 text-left hover:bg-[#f6f8fa]"
          >
            <span className="flex items-center gap-1.5 font-medium text-[#45576b]">
              {glossaryExpanded ? <ChevronDown size={13} /> : <ChevronRight size={13} />}
              评估状态定义说明（Hit / NotFound / Unanalyzed / 按栈跳过）
            </span>
            <span className="font-medium text-[#0969da]">
              {glossaryExpanded ? "收起" : "展开说明"}
            </span>
          </button>
          {glossaryExpanded && (
            <div className="grid gap-2 border-t border-[#eaeef2] px-4 py-2.5 md:grid-cols-4">
              <div>
                <strong className="text-[#cf222e]">Hit（命中）</strong>：检测到明确风险特征，生成证据并计入去重评分。
              </div>
              <div>
                <strong className="text-[#1a7f37]">NotFound（未发现）</strong>：在适用上下文内完整扫描且未命中（非全局安全证明）。
              </div>
              <div>
                <strong className="text-[#45576b]">Unanalyzed（无法分析）</strong>：含<strong>本次未涉及</strong>或<strong>静态分析边界</strong>两类，均<strong>不视作通过</strong>。
              </div>
              <div>
                <strong className="text-[#6e7781]">未适用技术栈 / 未启用</strong>：按栈跳过的包不参与本次评估；激活包内被预设或用户关闭的规则记为未启用。
              </div>
            </div>
          )}
        </div>

        <div className="overflow-x-auto">
          <table className="w-full border-collapse text-left text-[13px]">
            <thead>
              <tr className="border-b border-[#d0d7de] bg-[#f6f8fa] text-xs font-semibold text-[#59636e]">
                <th className="w-10 px-3 py-2.5" />
                <th className="px-3 py-2.5">规则名称 / ID</th>
                <th className="px-3 py-2.5">规则包</th>
                <th className="px-3 py-2.5">关注域</th>
                <th className="px-3 py-2.5">严重度</th>
                <th className="px-3 py-2.5">评估结果</th>
                <th className="px-3 py-2.5 text-right">操作</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-[#d8dee4]">
              {filteredCatalog.map((rule) => {
                const st = catalogState(report, rule.rule_id, rule.pack);
                return (
                  <tr
                    key={rule.rule_id}
                    className={
                      st.stateKey === "excluded_by_stack"
                        ? "bg-[#f6f8fa]/50 text-[#6e7781]"
                        : "hover:bg-[#f6f8fa]/70"
                    }
                  >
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
                            st.stateKey === "excluded_by_stack" ||
                            st.stateKey === "disabled" ||
                            st.unanalyzedKind === "not_applicable"
                              ? "text-[#6e7781]"
                              : "text-[#7d5500]"
                          }`}
                        >
                          {st.note}
                        </small>
                      )}
                    </td>
                    <td className="px-3 py-2.5 whitespace-nowrap">
                      {rule.pack && (
                        <PackPill
                          pack={rule.pack}
                          label={packDisplayName(rule.pack, packMap)}
                          alwaysOn={packMap?.get(rule.pack)?.always_on}
                          compact
                        />
                      )}
                    </td>
                    <td className="px-3 py-2.5 text-xs whitespace-nowrap text-[#59636e]">{rule.domain_label}</td>
                    <td className="px-3 py-2.5">
                      <SeverityPill severity={rule.severity} />
                    </td>
                    <td className="px-3 py-2.5">
                      <OutcomePill stateKey={st.stateKey} label={st.label} variant={st.unanalyzedKind} />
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
                  <td colSpan={7} className="p-8 text-center text-xs text-[#59636e]">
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
