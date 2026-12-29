"use client";

import { useMemo } from "react";
import { ArrowUpRight, Info, ShieldAlert, SlidersHorizontal } from "lucide-react";
import { groupFindingsByRuleAndFile } from "@/lib/evidence-groups";
import {
  classifyUnanalyzedOutcome,
  outcomesRecorded,
  packDisplayName,
  resolveReportPackInfo,
  ruleDomain,
  ruleLabel,
} from "@/lib/formatters";
import type { Evidence, PackSummary, Report, RuleCatalogItem } from "@/types/audit";
import { DomainIcon, PackPill } from "@/components/shared/Badges";
import { TermHint } from "@/components/shared/TermHint";

type Props = {
  report: Report | null;
  catalog: RuleCatalogItem[];
  catalogMap: Map<string, RuleCatalogItem>;
  packMap?: Map<string, PackSummary>;
  scoreDelta: number | null;
  onLocateEvidence: (ev: Evidence) => void;
  onOpenRuleCard: (ruleId: string) => void;
  onOpenRulesTab: (stateFilter?: string) => void;
  onOpenPolicyTab: () => void;
};

export function ReviewSidebar({
  report,
  catalog,
  catalogMap,
  packMap,
  scoreDelta,
  onLocateEvidence,
  onOpenRuleCard,
  onOpenRulesTab,
  onOpenPolicyTab,
}: Props) {
  const recorded = report ? outcomesRecorded(report) : false;
  const outcomes = recorded && report?.rule_outcomes ? report.rule_outcomes : [];
  const totalCatalog = catalog.length || 57;
  const packInfo = resolveReportPackInfo(report);
  const activePackRuleCount = report
    ? packInfo.activePackRuleCount ??
      (packInfo.excludedByStackCount > 0
        ? Math.max(outcomes.length, totalCatalog - packInfo.excludedByStackCount)
        : Math.max(totalCatalog, outcomes.length))
    : totalCatalog;
  const hitCount = outcomes.filter((o) => o.state === "Hit").length;
  const notFoundCount = outcomes.filter((o) => o.state === "NotFound").length;
  const unanalyzedOutcomes = outcomes.filter((o) => o.state === "Unanalyzed");
  const unanalyzedBoundaryCount = unanalyzedOutcomes.filter(
    (o) => classifyUnanalyzedOutcome(o) === "boundary",
  ).length;
  const unanalyzedNotApplicableCount = unanalyzedOutcomes.length - unanalyzedBoundaryCount;
  const disabledCount = recorded
    ? typeof report?.config_snapshot?.disabled_rule_count === "number"
      ? report.config_snapshot.disabled_rule_count
      : Math.max(0, activePackRuleCount - outcomes.length)
    : 0;
  const barDenom = Math.max(1, activePackRuleCount);

  const groupedRules = useMemo(
    () => (report ? groupFindingsByRuleAndFile(report, catalogMap) : []),
    [report, catalogMap],
  );

  return (
    <aside className="hidden w-[268px] shrink-0 flex-col border-r border-[#d0d7de] bg-[#f6f8fa] text-[13px] text-[#1f2328] lg:flex">
      {/* Compact Strategy Context Strip */}
      <div className="border-b border-[#d0d7de] bg-white p-3.5">
        {report ? (
          <div className="space-y-2">
            <div className="flex items-center justify-between gap-2">
              <span className="text-[11px] font-medium text-[#59636e]">当前审查策略</span>
              {scoreDelta !== null && scoreDelta !== 0 && (
                <span
                  className={`rounded px-1.5 py-0.5 font-mono text-[11px] font-semibold ${
                    scoreDelta > 0
                      ? "bg-[#ffebe9] text-[#cf222e]"
                      : "bg-[#dafbe1] text-[#1a7f37]"
                  }`}
                  title="相对于切换前策略的评分变化"
                >
                  策略分差 {scoreDelta > 0 ? `+${scoreDelta}` : scoreDelta}
                </span>
              )}
            </div>

            <button
              type="button"
              onClick={onOpenPolicyTab}
              className="flex w-full items-center justify-between gap-2 rounded-md border border-[#d0d7de] bg-[#f6f8fa] px-2.5 py-1.5 text-left text-xs font-medium text-[#1f2328] transition hover:border-[#0969da] hover:bg-[#ddf4ff]/40"
            >
              <span className="flex min-w-0 items-center gap-1.5 truncate">
                <SlidersHorizontal size={12} className="shrink-0 text-[#0969da]" />
                <span className="truncate">
                  {report.config_snapshot?.preset_name ?? "均衡全量基线"}
                  {report.config_snapshot?.customized ? " · 定制" : ""}
                </span>
              </span>
              <span className="shrink-0 text-[11px] text-[#0969da]">调整</span>
            </button>

            {packInfo.activePacks.length > 0 && (
              <div className="flex flex-wrap gap-1 pt-0.5">
                {packInfo.activePacks.map((pid) => (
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
          </div>
        ) : (
          <div className="py-1.5 text-xs text-[#59636e]">等待载入审查对象…</div>
        )}
      </div>

      {/* Rule Evaluation Distribution Bar (scoped to active_packs) */}
      <div className="border-b border-[#d0d7de] p-3.5">
        <div className="mb-1.5 flex items-center justify-between gap-1">
          <span className="inline-flex items-center gap-1 text-xs font-semibold text-[#1f2328]">
            {report ? `已激活 ${activePackRuleCount} 条规则分布` : `${totalCatalog} 条规则评估分布`}
            <TermHint termKey="unanalyzed" />
          </span>
          <button
            type="button"
            onClick={() => onOpenRulesTab("all")}
            className="text-[11px] font-medium text-[#0969da] hover:underline"
          >
            明细 →
          </button>
        </div>

        <div className="flex h-2 w-full overflow-hidden rounded-full bg-[#d0d7de]">
          {hitCount > 0 && (
            <div
              style={{ width: `${(hitCount / barDenom) * 100}%` }}
              className="bg-[#cf222e]"
              title={`命中 (Hit) ${hitCount}`}
            />
          )}
          {notFoundCount > 0 && (
            <div
              style={{ width: `${(notFoundCount / barDenom) * 100}%` }}
              className="bg-[#2da44e]"
              title={`未发现 (NotFound) ${notFoundCount}`}
            />
          )}
          {unanalyzedBoundaryCount > 0 && (
            <div
              style={{ width: `${(unanalyzedBoundaryCount / barDenom) * 100}%` }}
              className="bg-[#d4a72c]"
              title={`无法分析 · 静态分析边界 (Unanalyzed) ${unanalyzedBoundaryCount}（需人工确认）`}
            />
          )}
          {unanalyzedNotApplicableCount > 0 && (
            <div
              style={{ width: `${(unanalyzedNotApplicableCount / barDenom) * 100}%` }}
              className="bg-[#8c959f]"
              title={`无法分析 · 本次未涉及 (Unanalyzed) ${unanalyzedNotApplicableCount}（未修改对应模块/语法）`}
            />
          )}
          {disabledCount > 0 && (
            <div
              style={{ width: `${(disabledCount / barDenom) * 100}%` }}
              className="bg-[#d0d7de]"
              title={`策略未启用 ${disabledCount}`}
            />
          )}
        </div>

        <div className="mt-2 grid grid-cols-2 gap-1.5 text-[11px] text-[#59636e]">
          <button
            type="button"
            onClick={() => onOpenRulesTab("Hit")}
            className="flex items-center gap-1.5 rounded px-1 py-0.5 text-left hover:bg-white"
            title="点击筛选本次命中的规则"
          >
            <span className="h-2 w-2 rounded-full bg-[#cf222e]" /> 命中{" "}
            <strong className="text-[#1f2328]">{hitCount}</strong>
          </button>
          <button
            type="button"
            onClick={() => onOpenRulesTab("NotFound")}
            className="flex items-center gap-1.5 rounded px-1 py-0.5 text-left hover:bg-white"
            title="点击筛选未发现特征的规则"
          >
            <span className="h-2 w-2 rounded-full bg-[#2da44e]" /> 未发现{" "}
            <strong className="text-[#1f2328]">{notFoundCount}</strong>
          </button>
          <button
            type="button"
            onClick={() => onOpenRulesTab("Unanalyzed:boundary")}
            className="flex items-center gap-1.5 rounded px-1 py-0.5 text-left hover:bg-white"
            title="无法分析 · 静态分析边界：点击查看受框架/语法边界影响的规则"
          >
            <span className="h-2 w-2 rounded-full bg-[#d4a72c]" /> 静态边界{" "}
            <strong className="text-[#1f2328]">{unanalyzedBoundaryCount}</strong>
          </button>
          <button
            type="button"
            onClick={() => onOpenRulesTab("Unanalyzed:not_applicable")}
            className="flex items-center gap-1.5 rounded px-1 py-0.5 text-left hover:bg-white"
            title="无法分析 · 本次未涉及：点击查看本次 PR 未改动对应对象的规则"
          >
            <span className="h-2 w-2 rounded-full bg-[#8c959f]" /> 未涉及{" "}
            <strong className="text-[#1f2328]">{unanalyzedNotApplicableCount}</strong>
          </button>
          {disabledCount > 0 && (
            <button
              type="button"
              onClick={() => onOpenRulesTab("disabled")}
              className="col-span-2 flex items-center gap-1.5 rounded px-1 py-0.5 text-left hover:bg-white"
              title="点击筛选激活包内被预设或用户禁用的规则"
            >
              <span className="h-2 w-2 rounded-full bg-[#d0d7de]" /> 策略未启用{" "}
              <strong className="text-[#1f2328]">{disabledCount}</strong>
            </button>
          )}
        </div>

        {packInfo.excludedByStackCount > 0 && (
          <button
            type="button"
            onClick={() => onOpenRulesTab("excluded_by_stack")}
            className="mt-2 flex w-full items-center justify-between rounded border border-dashed border-[#c5d0dc] bg-white/70 px-2 py-1 text-[10.5px] text-[#526478] hover:border-[#0969da] hover:text-[#0969da]"
            title="规则所属包未在本次分析激活，不计入 Unanalyzed"
          >
            <span>按技术栈跳过</span>
            <strong className="font-mono">
              {packInfo.excludedByStackCount} 条（{packInfo.skippedPacks.length} 包）
            </strong>
          </button>
        )}
      </div>

      {/* Grouped Hit Rules Quick-Jump Navigator */}
      <div className="flex min-h-0 flex-1 flex-col">
        <div className="flex items-center justify-between px-3.5 pt-3 pb-1.5">
          <span className="text-xs font-semibold text-[#1f2328]">命中规则速跳</span>
          <span
            className="rounded-full bg-[#eaeef2] px-2 py-0.5 text-[11px] font-semibold text-[#59636e]"
            title={report ? `${groupedRules.length} 条命中规则，共 ${report.findings.length} 条线索` : undefined}
          >
            {report && report.findings.length > 0
              ? `${groupedRules.length} 规则 · ${report.findings.length} 线索`
              : `${groupedRules.length} 规则`}
          </span>
        </div>

        <div className="flex-1 overflow-y-auto px-2 pb-3">
          {report && groupedRules.length > 0 ? (
            <div className="space-y-1">
              {groupedRules.map((group) => (
                <div
                  key={group.ruleId}
                  className="group flex items-start gap-1 rounded-md border border-transparent bg-white p-2 shadow-2xs transition hover:border-[#0969da]/40"
                >
                  <button
                    type="button"
                    onClick={() =>
                      group.firstEvidence ? onLocateEvidence(group.firstEvidence) : onOpenRuleCard(group.ruleId)
                    }
                    className="flex min-w-0 flex-1 items-start gap-2 text-left"
                  >
                    <span className="mt-0.5 shrink-0 text-[#cf222e]">
                      <DomainIcon domain={ruleDomain(group.ruleId)} size={14} />
                    </span>
                    <div className="min-w-0 flex-1">
                      <div className="flex items-center gap-1">
                        <strong className="truncate text-xs font-semibold text-[#1f2328]">
                          {ruleLabel(group.ruleId, catalogMap)}
                        </strong>
                        {group.gatekeeper && (
                          <span title="红线规则（Gatekeeper）" className="shrink-0 text-[#cf222e]">
                            <ShieldAlert size={11} />
                          </span>
                        )}
                        {group.totalFindings > 1 && (
                          <span className="shrink-0 rounded-full bg-[#ffebe9] px-1.5 py-0.2 font-mono text-[10px] font-semibold text-[#cf222e]">
                            ×{group.totalFindings}
                          </span>
                        )}
                      </div>
                      <small className="block truncate text-[11px] text-[#59636e]">
                        {group.fileCount} 文件 · {group.totalEvidence} 证据
                      </small>
                    </div>
                    <ArrowUpRight
                      size={13}
                      className="mt-0.5 shrink-0 text-[#8c959f] opacity-0 transition group-hover:opacity-100"
                    />
                  </button>
                  <button
                    type="button"
                    onClick={() => onOpenRuleCard(group.ruleId)}
                    className="shrink-0 rounded p-1 text-[#8c959f] hover:bg-[#f6f8fa] hover:text-[#0969da]"
                    title="查看规则定义卡片"
                  >
                    <Info size={13} />
                  </button>
                </div>
              ))}
            </div>
          ) : (
            <div className="mx-1.5 mt-1 rounded-md border border-dashed border-[#d0d7de] bg-white/60 p-3 text-center text-xs text-[#59636e]">
              {report ? "本次未命中风险线索，请留意未覆盖规则范围" : "载入报告后显示命中线索"}
            </div>
          )}
        </div>
      </div>

      {/* Subtle Footer */}
      <div className="flex items-center justify-between border-t border-[#d0d7de] px-3.5 py-2 text-[11px] text-[#59636e]">
        <span>按红线与严重度排序</span>
        <span>
          {report ? `${activePackRuleCount}/${totalCatalog}` : totalCatalog} 规则
        </span>
      </div>
    </aside>
  );
}
