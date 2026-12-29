"use client";

import { useMemo, useState } from "react";
import {
  AlertCircle,
  AlertTriangle,
  ArrowRight,
  ArrowUpRight,
  Calculator,
  ChevronDown,
  ChevronRight,
  CircleHelp,
  FileCode2,
  Info,
  MapPin,
  Package,
  ShieldAlert,
} from "lucide-react";
import { groupFindingsByRuleAndFile, type FileEvidenceGroup } from "@/lib/evidence-groups";
import { buildReportBreakdown, type RuleScoreContribution } from "@/lib/scoring-model";
import { buildWorkbenchVerdict, summarizeCoverageGaps } from "@/lib/workbench-insights";
import {
  collaborationCopy,
  DOMAIN_LABELS,
  DOMAIN_ORDER,
  findingAbsenceCopy,
  packDisplayName,
  packSourceLabel,
  ruleDomain,
  ruleLabel,
} from "@/lib/formatters";
import type { Evidence, PackSummary, Report, RuleCatalogItem } from "@/types/audit";
import {
  DomainIcon,
  GatekeeperPill,
  PackPill,
  RiskPill,
  SeverityPill,
} from "@/components/shared/Badges";
import { TermHint } from "@/components/shared/TermHint";
import { DisclosureSection } from "@/components/shared/DisclosureSection";
import { TechnicalDiagnosticsPanel } from "@/components/overview/TechnicalDiagnosticsPanel";

type Props = {
  report: Report;
  catalogMap: Map<string, RuleCatalogItem>;
  packMap?: Map<string, PackSummary>;
  totalCatalogRules: number;
  baselineScore: number | null;
  scoreDelta: number | null;
  expandCoverageNonce?: number;
  onShowRules: (stateFilter?: string) => void;
  onShowCode: () => void;
  onShowScoring: () => void;
  onOpenRuleCard: (ruleId: string) => void;
  onLocate: (evidence: Evidence) => void;
};

function fileLineRange(fileGroup: FileEvidenceGroup): string {
  if (fileGroup.firstLine === null) return "文件级证据";
  if (fileGroup.lastLine !== null && fileGroup.lastLine !== fileGroup.firstLine) {
    return `L${fileGroup.firstLine}..L${fileGroup.lastLine}`;
  }
  return `L${fileGroup.firstLine}`;
}

function formulaSumText(contributions: RuleScoreContribution[]): string {
  if (contributions.length === 0) return "0";
  const weights = contributions.map((item) => item.weight);
  if (weights.length <= 8) return weights.join(" + ");
  return `${weights.slice(0, 6).join(" + ")} + … + ${weights[weights.length - 1]}`;
}

export function OverviewTab({
  report,
  catalogMap,
  packMap,
  totalCatalogRules,
  baselineScore,
  scoreDelta,
  expandCoverageNonce = 0,
  onShowRules,
  onShowCode,
  onShowScoring,
  onOpenRuleCard,
  onLocate,
}: Props) {
  const [expandedRuleFiles, setExpandedRuleFiles] = useState<Record<string, boolean>>({});
  const [showAllGroups, setShowAllGroups] = useState(false);
  const [showAllUnsupportedDeps, setShowAllUnsupportedDeps] = useState(false);
  const [formulaExpanded, setFormulaExpanded] = useState(false);

  const collaboration = collaborationCopy(report);
  const scoreBreakdown = useMemo(
    () => buildReportBreakdown(report, catalogMap),
    [report, catalogMap],
  );
  const contributionMap = useMemo(
    () => new Map(scoreBreakdown.contributions.map((item) => [item.ruleId, item])),
    [scoreBreakdown.contributions],
  );
  const groupedRules = useMemo(
    () => groupFindingsByRuleAndFile(report, catalogMap),
    [report, catalogMap],
  );
  const verdict = useMemo(
    () => buildWorkbenchVerdict(report, groupedRules, catalogMap),
    [report, groupedRules, catalogMap],
  );
  const coverage = useMemo(
    () => summarizeCoverageGaps(report, totalCatalogRules),
    [report, totalCatalogRules],
  );

  const visibleGroups = showAllGroups ? groupedRules : groupedRules.slice(0, 6);

  const activeDomains = useMemo(() => {
    const map = new Map<string, { rules: number; findings: number }>();
    for (const group of groupedRules) {
      const d = ruleDomain(group.ruleId);
      const curr = map.get(d) ?? { rules: 0, findings: 0 };
      curr.rules += 1;
      curr.findings += group.totalFindings;
      map.set(d, curr);
    }
    return DOMAIN_ORDER.filter((d) => (map.get(d)?.rules ?? 0) > 0).map((d) => ({
      domain: d,
      label: DOMAIN_LABELS[d],
      rules: map.get(d)!.rules,
      findings: map.get(d)!.findings,
    }));
  }, [groupedRules]);

  const inactiveDomainCount = DOMAIN_ORDER.length - activeDomains.length;

  const isRuleFilesOpen = (ruleId: string, index: number): boolean => {
    if (ruleId in expandedRuleFiles) return expandedRuleFiles[ruleId];
    return index === 0;
  };

  const toggleRuleFiles = (ruleId: string, index: number) => {
    const current = isRuleFilesOpen(ruleId, index);
    setExpandedRuleFiles((prev) => ({ ...prev, [ruleId]: !current }));
  };

  return (
    <div className="space-y-4">
      {/* ① Single-Source Risk Verdict, Rationale & Next Action Hero Card */}
      <section className="overflow-hidden rounded-xl border border-[#d0d7de] bg-white">
        <div className="grid gap-4 p-5 lg:grid-cols-[1.45fr_1fr]">
          {/* Verdict & Rationale */}
          <div className="flex flex-col justify-between gap-3">
            <div className="flex flex-wrap items-start gap-4">
              <div className="shrink-0">
                <span className="inline-flex items-center gap-1 text-xs font-medium text-[#59636e]">
                  人工复核优先级评分
                  <TermHint termKey="anchor_k" />
                </span>
                <div className="mt-0.5 flex items-baseline gap-1.5">
                  <strong className="text-4xl leading-none font-bold tracking-tight text-[#1f2328] tabular-nums">
                    {report.score}
                  </strong>
                  <span className="text-sm text-[#59636e]">/ 100</span>
                  {scoreDelta !== null && scoreDelta !== 0 && (
                    <span
                      className={`rounded px-1.5 py-0.5 font-mono text-xs font-semibold ${
                        scoreDelta > 0
                          ? "bg-[#ffebe9] text-[#cf222e]"
                          : "bg-[#dafbe1] text-[#1a7f37]"
                      }`}
                    >
                      {scoreDelta > 0 ? `+${scoreDelta}` : scoreDelta}
                    </span>
                  )}
                </div>
              </div>

              <div className="min-w-0 flex-1 space-y-1.5">
                <div className="flex flex-wrap items-center gap-2">
                  <RiskPill level={report.risk_level} />
                  {verdict.gatekeeperCase !== "none" && (
                    <span className="inline-flex items-center gap-1">
                      <GatekeeperPill />
                      <TermHint termKey="gatekeeper" />
                    </span>
                  )}
                </div>
                <h2 className="m-0 text-base font-semibold text-[#1f2328]">{verdict.headline}</h2>
                <p className="m-0 text-[13px] leading-relaxed text-[#45576b]">{verdict.rationale}</p>
              </div>
            </div>

            {verdict.gatekeeperStructuralLines.length > 0 && (
              <div className="flex items-start gap-2 rounded-md border border-[#ff8182]/80 bg-[#ffebe9]/55 px-3 py-2 text-xs text-[#1f2328]">
                <ShieldAlert size={14} className="mt-0.5 shrink-0 text-[#cf222e]" />
                <div className="min-w-0">
                  <span className="font-semibold text-[#cf222e]">红线结构证据：</span>
                  <span className="font-mono text-[11.5px] text-[#59636e]">
                    {verdict.gatekeeperStructuralLines.join("；")}
                  </span>
                </div>
              </div>
            )}

            {/* Active Domain Chips (full-text, zero truncation) */}
            <div className="flex flex-wrap items-center gap-2 pt-0.5 text-xs">
              {activeDomains.length > 0 ? (
                <>
                  {activeDomains.map((item) => (
                    <span
                      key={item.domain}
                      className="inline-flex items-center gap-1.5 rounded-full border border-[#ff8182] bg-[#ffebe9]/70 px-2.5 py-1 font-medium text-[#cf222e]"
                      title={`${item.label}：命中 ${item.rules} 条规则，共 ${item.findings} 条线索`}
                    >
                      <DomainIcon domain={item.domain} size={13} />
                      <span>{item.label}</span>
                      <strong className="font-mono">{item.rules} 规则</strong>
                    </span>
                  ))}
                  {inactiveDomainCount > 0 && (
                    <span className="rounded-full border border-[#d8dee4] bg-[#f6f8fa] px-2.5 py-1 text-[11.5px] text-[#59636e]">
                      其余 {inactiveDomainCount} 个关注域无命中
                    </span>
                  )}
                </>
              ) : (
                <span className="rounded-full border border-[#d8dee4] bg-[#f6f8fa] px-2.5 py-1 text-[11.5px] text-[#59636e]">
                  6 个关注域均无命中线索
                </span>
              )}
            </div>
          </div>

          {/* Next Step Action Box + Compact Change Stats */}
          <div className="flex flex-col justify-between gap-3 rounded-lg border border-[#dbe4ee] bg-[#f6f8fa] p-4">
            <div className="space-y-1.5">
              <div className="flex items-center justify-between text-xs">
                <span className="font-semibold text-[#1f2328]">推荐下一步操作</span>
                <span className="font-mono text-[11px] text-[#59636e]">
                  阈值 {report.score_basis.configuration.thresholds.medium}/
                  {report.score_basis.configuration.thresholds.high}
                </span>
              </div>
              <p className="m-0 text-xs leading-relaxed text-[#45576b]">{verdict.nextStepSummary}</p>
            </div>

            <div className="flex flex-wrap items-center gap-2">
              {verdict.firstTarget ? (
                <>
                  <button
                    type="button"
                    onClick={() => onLocate(verdict.firstTarget!.evidence)}
                    className="primer-btn-primary text-xs"
                  >
                    <MapPin size={13} />
                    {verdict.primaryCtaLabel}
                    <ArrowRight size={13} />
                  </button>
                  <button type="button" onClick={onShowCode} className="primer-btn text-xs">
                    审查全部文件 ({report.summary.files_changed})
                  </button>
                </>
              ) : (
                <>
                  <button type="button" onClick={onShowCode} className="primer-btn-primary text-xs">
                    <FileCode2 size={13} />
                    {verdict.primaryCtaLabel} ({report.summary.files_changed})
                    <ArrowRight size={13} />
                  </button>
                  {coverage.unanalyzedBoundaryCount > 0 ? (
                    <button
                      type="button"
                      onClick={() => onShowRules("Unanalyzed:boundary")}
                      className="primer-btn text-xs"
                    >
                      查看静态分析边界 ({coverage.unanalyzedBoundaryCount})
                    </button>
                  ) : coverage.unanalyzedCount > 0 ? (
                    <button
                      type="button"
                      onClick={() => onShowRules("all")}
                      className="primer-btn text-xs"
                    >
                      查看规则评估明细
                    </button>
                  ) : null}
                </>
              )}
            </div>

            <div className="grid grid-cols-3 gap-2 border-t border-[#d8dee4] pt-2.5 text-xs">
              <div>
                <span className="block text-[11px] text-[#59636e]">变更文件</span>
                <strong className="font-semibold text-[#1f2328]">{report.summary.files_changed}</strong>
                <small className="ml-1 text-[10.5px] text-[#59636e]">
                  (业务 {report.summary.business_files})
                </small>
              </div>
              <div>
                <span className="block text-[11px] text-[#59636e]">代码增删</span>
                <strong className="font-mono font-semibold">
                  <span className="text-[#1a7f37]">+{report.summary.additions}</span>{" "}
                  <span className="text-[#cf222e]">−{report.summary.deletions}</span>
                </strong>
              </div>
              <div>
                <span className="block text-[11px] text-[#59636e]">命中 / 线索</span>
                <strong className="font-semibold text-[#1f2328]">
                  {groupedRules.length} 规则
                </strong>
                <small className="ml-1 text-[10.5px] text-[#59636e]">/ {report.findings.length}</small>
              </div>
            </div>
          </div>
        </div>

        {/* Compact White-Box Formula Toggle Strip (progressive disclosure) */}
        <div className="border-t border-[#eaeef2] bg-[#fbfcfe] px-5 py-2.5 text-xs">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <div className="flex flex-wrap items-center gap-x-2.5 gap-y-1 text-[#45576b]">
              <span className="inline-flex items-center gap-1.5 font-semibold text-[#1f2328]">
                <Calculator size={14} className="text-[#0969da]" />
                算分摘要：
              </span>
              <span className="font-mono text-[#14243a]">
                W = <strong className="text-[#0969da]">{scoreBreakdown.earnedPoints}</strong> pts →{" "}
                <strong className="text-[#cf222e]">{scoreBreakdown.score} 分</strong>
              </span>
              {scoreBreakdown.totalFindings > scoreBreakdown.uniqueRuleCount && (
                <span className="rounded-full bg-[#fff8c5] px-2 py-0.5 text-[11px] font-medium text-[#6a4c00]">
                  {scoreBreakdown.totalFindings} 线索按规则去重为 {scoreBreakdown.uniqueRuleCount} 项
                </span>
              )}
              <button
                type="button"
                onClick={() => setFormulaExpanded((v) => !v)}
                aria-expanded={formulaExpanded}
                className="inline-flex items-center gap-0.5 font-medium text-[#526478] hover:text-[#0969da]"
              >
                {formulaExpanded ? <ChevronDown size={13} /> : <ChevronRight size={13} />}
                {formulaExpanded ? "收起公式" : "展开公式代入"}
              </button>
            </div>
            <button
              type="button"
              onClick={onShowScoring}
              className="inline-flex shrink-0 items-center gap-1 font-semibold text-[#0969da] hover:underline"
            >
              饱和曲线与策略对照 <ArrowRight size={13} />
            </button>
          </div>
          {formulaExpanded && (
            <div className="mt-2 flex flex-wrap items-center gap-x-3 gap-y-1 rounded-md border border-[#eaeef2] bg-white px-3 py-2 font-mono text-[11.5px] text-[#14243a]">
              <span>
                W = {formulaSumText(scoreBreakdown.contributions)} ={" "}
                <strong className="text-[#0969da]">{scoreBreakdown.earnedPoints}</strong> pts
              </span>
              <span className="text-[#8c959f]">→</span>
              <span>
                S = 100 × (1 − e<sup>−{scoreBreakdown.earnedPoints}/{scoreBreakdown.anchor}</sup>) ≈{" "}
                {scoreBreakdown.rawScore.toFixed(1)} →{" "}
                <strong className="text-[#cf222e]">{scoreBreakdown.score} 分</strong>
              </span>
            </div>
          )}
        </div>
      </section>

      {/* ② Two-Column: Unified Prioritized Review Order (with inline weights + file grouping) & Coverage Scope */}
      <div className="grid gap-4 lg:grid-cols-[1.45fr_1fr]">
        {/* Prioritized Review Order with Inline Weight + File Grouping */}
        <section className="overflow-hidden rounded-lg border border-[#d0d7de] bg-white">
          <div className="flex flex-wrap items-center justify-between gap-2 border-b border-[#d0d7de] bg-[#f6f8fa] px-4 py-3">
            <div>
              <h2 className="text-sm font-semibold text-[#1f2328]">优先复核顺序（含权重贡献与按文件聚合）</h2>
              <p className="text-xs text-[#59636e]">
                同一规则多处命中只计 1 次权重；展开规则可按文件定位具体代码行
              </p>
            </div>
            <button type="button" onClick={() => onShowRules("all")} className="primer-btn text-xs">
              规则评估结果 <ChevronRight size={13} />
            </button>
          </div>

          {visibleGroups.length > 0 ? (
            <div className="divide-y divide-[#d8dee4]">
              {visibleGroups.map((group, idx) => {
                const filesOpen = isRuleFilesOpen(group.ruleId, idx);
                const contrib = contributionMap.get(group.ruleId);
                return (
                  <div key={group.ruleId}>
                    <div className="flex flex-wrap items-center gap-2.5 px-4 py-3 hover:bg-[#f6f8fa]/70">
                      <span className="inline-flex h-5 w-5 shrink-0 items-center justify-center rounded-full bg-[#eaeef2] font-mono text-[11px] font-semibold text-[#526478]">
                        {idx + 1}
                      </span>
                      <span className="shrink-0 text-[#0969da]">
                        <DomainIcon domain={ruleDomain(group.ruleId)} size={15} />
                      </span>
                      <div className="min-w-0 flex-1">
                        <div className="flex flex-wrap items-center gap-1.5">
                          <button
                            type="button"
                            onClick={() => onOpenRuleCard(group.ruleId)}
                            className="truncate text-left text-[13px] font-semibold text-[#1f2328] hover:text-[#0969da] hover:underline"
                          >
                            {ruleLabel(group.ruleId, catalogMap)}
                          </button>
                          <SeverityPill severity={group.severity} />
                          {group.gatekeeper && <GatekeeperPill compact />}
                          {contrib && (
                            <span
                              className="rounded border border-[#d0d7de] bg-[#f6f8fa] px-1.5 py-0.5 font-mono text-[10.5px] font-semibold text-[#14243a]"
                              title={
                                group.totalFindings > 1
                                  ? `命中 ${group.totalFindings} 条线索，按规则去重仅计入 +${contrib.weight} pts`
                                  : `该规则计入 +${contrib.weight} pts`
                              }
                            >
                              +{contrib.weight} pts
                            </span>
                          )}
                          {group.totalFindings > 1 && (
                            <span
                              className="rounded-full border border-[#d4a72c]/70 bg-[#fff8c5] px-1.5 py-0.5 font-mono text-[10px] font-semibold text-[#6a4c00]"
                              title={`命中 ${group.totalFindings} 条线索，按规则去重仅计 1 次权重`}
                            >
                              ×{group.totalFindings} 仅计 1 次
                            </span>
                          )}
                        </div>
                        <small className="mt-0.5 block truncate text-[11.5px] text-[#59636e]">
                          {group.fileCount} 个文件 · {group.totalEvidence} 处证据 · {group.suggestedAction}
                        </small>
                      </div>

                      <div className="flex shrink-0 items-center gap-1.5">
                        {group.files.length > 0 && (
                          <button
                            type="button"
                            onClick={() => toggleRuleFiles(group.ruleId, idx)}
                            aria-expanded={filesOpen}
                            className="inline-flex items-center gap-1 rounded border border-[#d0d7de] bg-white px-2 py-1 text-[11px] font-medium text-[#1f2328] hover:bg-[#f6f8fa]"
                          >
                            {filesOpen ? <ChevronDown size={12} /> : <ChevronRight size={12} />}
                            {group.fileCount} 文件
                          </button>
                        )}
                        <button
                          type="button"
                          onClick={() =>
                            group.firstEvidence ? onLocate(group.firstEvidence) : onShowRules("Hit")
                          }
                          className="inline-flex items-center gap-1 rounded border border-[#d0d7de] bg-white px-2 py-1 text-[11px] font-medium text-[#0969da] hover:bg-[#edf6ff]"
                        >
                          定位 <ArrowUpRight size={12} />
                        </button>
                        <button
                          type="button"
                          onClick={() => onOpenRuleCard(group.ruleId)}
                          className="rounded p-1 text-[#59636e] hover:bg-[#eaeef2] hover:text-[#0969da]"
                          title="查看规则卡片"
                          aria-label={`查看 ${ruleLabel(group.ruleId, catalogMap)} 规则卡片`}
                        >
                          <Info size={13} />
                        </button>
                      </div>
                    </div>

                    {filesOpen && group.files.length > 0 && (
                      <div className="border-t border-[#eaeef2] bg-[#fbfcfe] px-4 py-2.5 pl-11">
                        <div className="space-y-1.5">
                          {group.files.slice(0, 6).map((fileGroup) => {
                            const targetEv = fileGroup.entries[0]?.evidence;
                            return (
                              <button
                                key={fileGroup.path}
                                type="button"
                                onClick={() => targetEv && onLocate(targetEv)}
                                className="flex w-full items-center justify-between gap-2 rounded-md border border-[#d8dee4] bg-white px-2.5 py-1.5 text-left text-xs transition hover:border-[#0969da] hover:bg-[#edf6ff]/40"
                              >
                                <span className="flex min-w-0 items-center gap-1.5">
                                  <FileCode2 size={13} className="shrink-0 text-[#0969da]" />
                                  <code className="truncate font-mono text-[11.5px] text-[#1f2328]">
                                    {fileGroup.path}
                                  </code>
                                </span>
                                <span className="flex shrink-0 items-center gap-2 text-[11px] text-[#59636e]">
                                  <code className="rounded bg-[#f6f8fa] px-1.5 py-0.5 font-mono text-[#0969da]">
                                    {fileLineRange(fileGroup)}
                                  </code>
                                  <span>{fileGroup.entries.length} 处</span>
                                  <ArrowUpRight size={12} className="text-[#0969da]" />
                                </span>
                              </button>
                            );
                          })}
                          {group.files.length > 6 && (
                            <button
                              type="button"
                              onClick={() => onShowRules("Hit")}
                              className="text-[11px] font-medium text-[#0969da] hover:underline"
                            >
                              其余 {group.files.length - 6} 个文件请在「规则评估结果」中展开查看 →
                            </button>
                          )}
                        </div>
                      </div>
                    )}
                  </div>
                );
              })}

              {groupedRules.length > 6 && (
                <div className="bg-[#f6f8fa]/60 px-4 py-2 text-center">
                  <button
                    type="button"
                    onClick={() => setShowAllGroups((v) => !v)}
                    className="text-xs font-medium text-[#0969da] hover:underline"
                  >
                    {showAllGroups
                      ? "收起规则列表"
                      : `展开其余 ${groupedRules.length - 6} 条命中规则`}
                  </button>
                </div>
              )}
            </div>
          ) : (
            <div className="flex flex-col items-center gap-2 p-8 text-center text-xs text-[#59636e]">
              <CircleHelp size={20} className="text-[#1a7f37]" />
              <p className="m-0 max-w-md leading-relaxed text-[#1f2328]">{findingAbsenceCopy(report)}</p>
              {coverage.unanalyzedBoundaryCount > 0 ? (
                <button
                  type="button"
                  onClick={() => onShowRules("Unanalyzed:boundary")}
                  className="mt-1 inline-flex items-center gap-1 text-xs font-semibold text-[#0969da] hover:underline"
                >
                  查看 {coverage.unanalyzedBoundaryCount} 条静态分析边界规则 <ArrowRight size={12} />
                </button>
              ) : coverage.unanalyzedCount > 0 ? (
                <button
                  type="button"
                  onClick={() => onShowRules("Unanalyzed:not_applicable")}
                  className="mt-1 inline-flex items-center gap-1 text-xs font-semibold text-[#0969da] hover:underline"
                >
                  查看 {coverage.unanalyzedNotApplicableCount} 条本次未涉及规则明细 <ArrowRight size={12} />
                </button>
              ) : null}
            </div>
          )}
        </section>

        {/* Scope & Uncovered Boundary Card */}
        <section className="rounded-lg border border-[#d0d7de] bg-white">
          <div className="flex items-center justify-between rounded-t-lg border-b border-[#d0d7de] bg-[#f6f8fa] px-4 py-3">
            <div>
              <h2 className="inline-flex items-center gap-1 text-sm font-semibold text-[#1f2328]">
                分析覆盖与未覆盖范围
                <TermHint termKey="unanalyzed" align="right" />
              </h2>
              <p className="text-xs text-[#59636e]">
                {report.diff_mode === "three_dot" ? "base...head 三点对比快照" : "冻结 PR 三点快照"}
              </p>
            </div>
            <button type="button" onClick={onShowCode} className="primer-btn text-xs">
              代码审查 <ChevronRight size={13} />
            </button>
          </div>

          <div className="space-y-3 p-4 text-xs">
            {/* Layer 1: Primary Three-State Summary Tiles */}
            {coverage.recorded && (
              <div className="space-y-2">
                <div className="grid grid-cols-3 gap-2 text-center">
                  <button
                    type="button"
                    onClick={() => onShowRules("Hit")}
                    className="rounded-md border border-[#ff8182]/70 bg-[#ffebe9]/45 px-2 py-2 transition hover:border-[#cf222e]"
                  >
                    <strong className="block font-mono text-base font-bold text-[#cf222e]">
                      {coverage.hitCount}
                    </strong>
                    <span className="text-[11px] text-[#59636e]">命中 (Hit)</span>
                  </button>
                  <button
                    type="button"
                    onClick={() => onShowRules("NotFound")}
                    className="rounded-md border border-[#4ac26b]/70 bg-[#dafbe1]/45 px-2 py-2 transition hover:border-[#1a7f37]"
                  >
                    <strong className="block font-mono text-base font-bold text-[#1a7f37]">
                      {coverage.notFoundCount}
                    </strong>
                    <span className="text-[11px] text-[#59636e]">未发现</span>
                  </button>
                  <button
                    type="button"
                    onClick={() => onShowRules("Unanalyzed")}
                    className={`rounded-md border px-2 py-2 transition ${
                      coverage.hasParseDegradation
                        ? "border-[#d4a72c]/80 bg-[#fff8c5]/60 hover:border-[#9a6700]"
                        : "border-[#d0d7de] bg-[#f6f8fa] hover:border-[#0969da]"
                    }`}
                  >
                    <strong
                      className={`block font-mono text-base font-bold ${
                        coverage.hasParseDegradation ? "text-[#9a6700]" : "text-[#45576b]"
                      }`}
                    >
                      {coverage.unanalyzedCount}
                    </strong>
                    <span className="text-[11px] text-[#59636e]">无法分析</span>
                  </button>
                </div>

                {coverage.unanalyzedCount > 0 && (
                  <div className="flex flex-wrap items-center gap-1.5 text-[11px]">
                    <button
                      type="button"
                      onClick={() => onShowRules("Unanalyzed:not_applicable")}
                      className="inline-flex items-center gap-1 rounded-full border border-[#d0d7de] bg-[#f6f8fa] px-2.5 py-0.5 text-[#45576b] transition hover:border-[#0969da] hover:text-[#0969da]"
                      title="本次 PR 未修改该规则对应的模块、类或语法结构"
                    >
                      <span className="h-1.5 w-1.5 rounded-full bg-[#8c959f]" />
                      本次未涉及 <strong className="font-mono">{coverage.unanalyzedNotApplicableCount}</strong>
                    </button>
                    <button
                      type="button"
                      onClick={() => onShowRules("Unanalyzed:boundary")}
                      className={`inline-flex items-center gap-1 rounded-full border px-2.5 py-0.5 transition ${
                        coverage.unanalyzedBoundaryCount > 0
                          ? "border-[#d4a72c]/70 bg-[#fff8c5]/65 text-[#7d5500] hover:border-[#9a6700]"
                          : "border-[#d8dee4] bg-white text-[#6e7781] hover:border-[#0969da]"
                      }`}
                      title="因第三方基类、动态结构或解析降级触发保守跳过"
                    >
                      <span
                        className={`h-1.5 w-1.5 rounded-full ${
                          coverage.unanalyzedBoundaryCount > 0 ? "bg-[#bf8700]" : "bg-[#afb8c1]"
                        }`}
                      />
                      静态边界 <strong className="font-mono">{coverage.unanalyzedBoundaryCount}</strong>
                    </button>
                  </div>
                )}
              </div>
            )}

            {/* Layer 1: Compact Active Rule Packs Summary */}
            {(coverage.activePacks.length > 0 || coverage.excludedByStackCount > 0) && (
              <div
                id="stack-transparency-panel"
                className="space-y-2 rounded-md border border-[#d8dee4] bg-[#fbfcfe] p-3"
              >
                <div className="flex flex-wrap items-center justify-between gap-1.5">
                  <span className="inline-flex items-center gap-1.5 font-semibold text-[#1f2328]">
                    <Package size={13} className="text-[#0969da]" />
                    已激活规则包
                  </span>
                  <span className="font-mono text-[11px] text-[#59636e]">
                    {coverage.activePackRuleCount}/{coverage.totalRules} 条
                    {coverage.packSource ? ` · ${packSourceLabel(coverage.packSource)}` : ""}
                  </span>
                </div>

                {coverage.activePacks.length > 0 && (
                  <div className="flex flex-wrap items-center gap-1.5">
                    {coverage.activePacks.map((pid) => (
                      <PackPill
                        key={pid}
                        pack={pid}
                        label={packDisplayName(pid, packMap)}
                        alwaysOn={packMap?.get(pid)?.always_on}
                        compact
                      />
                    ))}
                  </div>
                )}

                {coverage.excludedByStackCount > 0 && (
                  <div className="flex items-center justify-between gap-2 border-t border-[#eaeef2] pt-1.5 text-[11px] text-[#526478]">
                    <span>
                      按技术栈跳过 <strong className="font-mono text-[#1f2328]">{coverage.excludedByStackCount}</strong> 条（不计入 Unanalyzed）
                    </span>
                    <button
                      type="button"
                      onClick={() => onShowRules("excluded_by_stack")}
                      className="shrink-0 font-semibold text-[#0969da] hover:underline"
                    >
                      明细 →
                    </button>
                  </div>
                )}
              </div>
            )}

            {/* Layer 2: Collapsible Deep Coverage, File Breakdown & Static Boundary Details */}
            <DisclosureSection
              key={`cov-${expandCoverageNonce}`}
              defaultOpen={expandCoverageNonce > 0}
              compact
              title="覆盖明细与静态分析边界"
              tone={coverage.hasParseDegradation ? "warning" : "default"}
              badge={
                coverage.hasParseDegradation ? (
                  <span className="rounded-full bg-[#fff8c5] px-1.5 py-0.2 text-[10.5px] font-semibold text-[#804d00]">
                    解析降级
                  </span>
                ) : coverage.gapItemCount > 0 ? (
                  <span className="rounded-full bg-[#eaeef2] px-1.5 py-0.2 font-mono text-[10.5px] text-[#45576b]">
                    {coverage.gapItemCount} 处边界
                  </span>
                ) : undefined
              }
              summary={
                [
                  `${report.summary.files_changed} 文件`,
                  coverage.detectedUnsupportedDeps.length > 0
                    ? `${coverage.detectedUnsupportedDeps.length} 项未覆盖依赖`
                    : null,
                ]
                  .filter(Boolean)
                  .join(" · ")
              }
            >
              <div className="space-y-3">
                {/* Explicit Coverage Boundary Explanation */}
                <div
                  className={`rounded-md border p-2.5 leading-relaxed ${
                    coverage.hasParseDegradation
                      ? "border-[#d4a72c] bg-[#fff8c5]/65 text-[#6a4c00]"
                      : "border-[#d8dee4] bg-[#f6f8fa] text-[#45576b]"
                  }`}
                >
                  {coverage.boundaryNote}
                </div>

                {coverage.manifestFiles.length > 0 && (
                  <div
                    className="truncate font-mono text-[11px] text-[#59636e]"
                    title={coverage.manifestFiles.join("、")}
                  >
                    依赖清单：{coverage.manifestFiles.join("、")}
                  </div>
                )}

                {coverage.detectedUnsupportedDeps.length > 0 && (
                  <div className="rounded-md border border-[#d4a72c]/70 bg-[#fff8c5]/55 p-2.5 text-[11px] text-[#6a4c00]">
                    <div className="flex items-center justify-between gap-2">
                      <span className="inline-flex items-center gap-1 font-semibold">
                        <AlertTriangle size={12} className="shrink-0 text-[#9a6700]" />
                        {coverage.detectedUnsupportedDeps.length} 项暂无专属规则包的运行时依赖
                      </span>
                      {coverage.detectedUnsupportedDeps.length > 10 && (
                        <button
                          type="button"
                          onClick={() => setShowAllUnsupportedDeps((v) => !v)}
                          className="shrink-0 font-medium text-[#0969da] hover:underline"
                        >
                          {showAllUnsupportedDeps ? "收起" : `全部 (${coverage.detectedUnsupportedDeps.length})`}
                        </button>
                      )}
                    </div>
                    <div className="mt-1.5 flex flex-wrap gap-1">
                      {(showAllUnsupportedDeps
                        ? coverage.detectedUnsupportedDeps
                        : coverage.detectedUnsupportedDeps.slice(0, 10)
                      ).map((dep) => (
                        <code
                          key={dep}
                          className="rounded border border-[#d4a72c]/50 bg-white/85 px-1.5 py-0.2 font-mono text-[10.5px] text-[#6a4c00]"
                        >
                          {dep}
                        </code>
                      ))}
                    </div>
                  </div>
                )}

                {/* File Breakdown */}
                <div className="divide-y divide-[#eaeef2] rounded-md border border-[#d8dee4] px-3">
                  <div className="flex items-center justify-between py-1.5">
                    <span className="text-[#59636e]">业务 / 测试 / 其他文件</span>
                    <strong className="font-mono text-[#1f2328]">
                      {report.summary.business_files} / {report.summary.test_files} /{" "}
                      {Math.max(
                        0,
                        report.summary.files_changed -
                          report.summary.business_files -
                          report.summary.test_files,
                      )}
                    </strong>
                  </div>
                  <div className="flex items-center justify-between py-1.5">
                    <span className="text-[#59636e]">AST 语法解析状态</span>
                    <strong className={report.summary.parse_degraded ? "text-[#9a6700]" : "text-[#1a7f37]"}>
                      {report.summary.parse_degraded ? "存在降级" : "全部正常"}
                    </strong>
                  </div>
                </div>

                {/* Reason-Grouped Static Analysis Boundaries */}
                {coverage.reasonBuckets.length > 0 && (
                  <div
                    className={`rounded-md border p-2.5 ${
                      coverage.hasParseDegradation
                        ? "border-[#d4a72c]/70 bg-[#fff8c5]/50 text-[#6a4c00]"
                        : "border-[#d8dee4] bg-[#fbfcfe] text-[#45576b]"
                    }`}
                  >
                    <strong className="mb-1.5 block font-semibold text-[#1f2328]">
                      静态分析边界明细（{coverage.gapFileCount} 文件 · {coverage.gapItemCount} 处）
                    </strong>
                    <ul className="space-y-2">
                      {coverage.reasonBuckets.slice(0, 4).map((bucket) => (
                        <li key={bucket.reason} className="text-[11.5px]">
                          <div className="flex flex-wrap items-center gap-1.5">
                            <span className="font-medium text-[#1f2328]">{bucket.label}</span>
                            <span className="rounded-full bg-[#eaeef2] px-1.5 py-0.2 font-mono text-[10.5px] text-[#45576b]">
                              {bucket.paths.length} 文件
                            </span>
                          </div>
                          <p className="mt-0.5 mb-0 text-[11px] text-[#59636e]">{bucket.description}</p>
                          {bucket.samplePaths.length > 0 && (
                            <div className="mt-0.5 truncate font-mono text-[10.5px] text-[#526478]">
                              例：{bucket.samplePaths.join("、")}
                            </div>
                          )}
                        </li>
                      ))}
                    </ul>
                    {coverage.unanalyzedBoundaryCount > 0 && (
                      <button
                        type="button"
                        onClick={() => onShowRules("Unanalyzed:boundary")}
                        className="mt-2 inline-flex items-center gap-1 text-[11.5px] font-semibold text-[#0969da] hover:underline"
                      >
                        在「规则评估结果」中按规则查看静态边界 <ArrowRight size={12} />
                      </button>
                    )}
                  </div>
                )}
              </div>
            </DisclosureSection>
          </div>
        </section>
      </div>

      {/* ③ Test Collaboration Signal */}
      <div
        className={`flex items-center justify-between gap-3 rounded-lg border px-4 py-3 text-[13px] ${
          collaboration.tone === "attention"
            ? "border-[#d4a72c] bg-[#fff8c5] text-[#6a4c00]"
            : collaboration.tone === "ok"
              ? "border-[#4ac26b] bg-[#dafbe1]/60 text-[#1a7f37]"
              : "border-[#d0d7de] bg-[#f6f8fa] text-[#59636e]"
        }`}
      >
        <div className="flex items-center gap-2.5">
          {collaboration.tone === "attention" ? <AlertCircle size={16} /> : <CircleHelp size={16} />}
          <span>{collaboration.text}</span>
        </div>
        <span className="shrink-0 text-[11px] font-medium opacity-80">过程协同信号</span>
      </div>

      {/* ④ Collapsible Technical Diagnostics (default collapsed) */}
      <TechnicalDiagnosticsPanel report={report} baselineScore={baselineScore} />
    </div>
  );
}
