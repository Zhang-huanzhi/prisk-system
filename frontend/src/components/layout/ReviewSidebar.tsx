"use client";

import { useMemo } from "react";
import { ArrowUpRight, Info, ShieldAlert, SlidersHorizontal } from "lucide-react";
import { groupFindingsByRuleAndFile } from "@/lib/evidence-groups";
import {
  outcomesRecorded,
  rerunTierLabel,
  ruleDomain,
  ruleLabel,
} from "@/lib/formatters";
import type { Evidence, Report, RuleCatalogItem } from "@/types/audit";
import { DomainIcon, GatekeeperPill, RiskPill } from "@/components/shared/Badges";

type Props = {
  report: Report | null;
  catalog: RuleCatalogItem[];
  catalogMap: Map<string, RuleCatalogItem>;
  scoreDelta: number | null;
  onLocateEvidence: (ev: Evidence) => void;
  onOpenRuleCard: (ruleId: string) => void;
  onOpenRulesTab: () => void;
  onOpenPolicyTab: () => void;
};

export function ReviewSidebar({
  report,
  catalog,
  catalogMap,
  scoreDelta,
  onLocateEvidence,
  onOpenRuleCard,
  onOpenRulesTab,
  onOpenPolicyTab,
}: Props) {
  const recorded = report ? outcomesRecorded(report) : false;
  const outcomes = recorded && report?.rule_outcomes ? report.rule_outcomes : [];
  const totalRules = catalog.length || 36;
  const hitCount = outcomes.filter((o) => o.state === "Hit").length;
  const notFoundCount = outcomes.filter((o) => o.state === "NotFound").length;
  const unanalyzedCount = outcomes.filter((o) => o.state === "Unanalyzed").length;
  const disabledCount = Math.max(0, totalRules - outcomes.length);

  const groupedRules = useMemo(
    () => (report ? groupFindingsByRuleAndFile(report, catalogMap) : []),
    [report, catalogMap],
  );

  return (
    <aside className="flex w-[268px] shrink-0 flex-col border-r border-[#d0d7de] bg-[#f6f8fa] text-[13px] text-[#1f2328]">
      {/* Score & Policy Digest Card */}
      <div className="border-b border-[#d0d7de] bg-white p-3.5">
        {report ? (
          <>
            <div className="flex items-start justify-between gap-2">
              <div>
                <span className="block text-[11px] font-medium text-[#59636e]">人工复核优先级</span>
                <div className="mt-0.5 flex items-baseline gap-1.5">
                  <strong className="text-[28px] leading-none font-bold tracking-tight text-[#1f2328]">
                    {report.score}
                  </strong>
                  <span className="text-xs text-[#59636e]">/100</span>
                  {scoreDelta !== null && scoreDelta !== 0 && (
                    <span
                      className={`rounded px-1.5 py-0.5 font-mono text-[11px] font-semibold ${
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
              <RiskPill level={report.risk_level} />
            </div>

            {report.score_basis.gatekeeper_lift && (
              <div className="mt-2">
                <GatekeeperPill />
              </div>
            )}

            <div className="mt-2.5 flex items-center justify-between text-[11px] text-[#59636e]">
              <span title={`指数饱和锚点 k=${report.score_basis.saturation_anchor ?? 12}，当前预设上限 ${report.score_basis.maximum_points} pts`}>
                风险权重 {report.score_basis.earned_points} pts
              </span>
              <button
                type="button"
                onClick={onOpenPolicyTab}
                className="inline-flex items-center gap-1 font-medium text-[#0969da] hover:underline"
              >
                <SlidersHorizontal size={11} />
                {report.config_snapshot?.preset_name ?? "均衡全量基线"}
              </button>
            </div>
            {report.config_snapshot && (
              <div className="mt-1 flex items-center justify-between text-[11px] text-[#59636e]">
                <code className="font-mono text-[10px]">
                  #{report.config_snapshot.config_digest.slice(0, 8)}
                  {report.config_snapshot.customized ? " · 定制" : ""}
                </code>
                <span>{rerunTierLabel(report.snapshot_meta).split(" · ")[0]}</span>
              </div>
            )}
          </>
        ) : (
          <div className="py-2 text-xs text-[#59636e]">等待载入审查对象…</div>
        )}
      </div>

      {/* Visual Three-State Distribution Bar */}
      <div className="border-b border-[#d0d7de] p-3.5">
        <div className="mb-1.5 flex items-center justify-between">
          <span className="text-xs font-semibold text-[#1f2328]">{totalRules} 条活跃规则三态分布</span>
          <button
            type="button"
            onClick={onOpenRulesTab}
            className="text-[11px] font-medium text-[#0969da] hover:underline"
          >
            完整矩阵 →
          </button>
        </div>

        <div className="flex h-2 w-full overflow-hidden rounded-full bg-[#d0d7de]">
          {hitCount > 0 && (
            <div
              style={{ width: `${(hitCount / totalRules) * 100}%` }}
              className="bg-[#cf222e]"
              title={`命中 ${hitCount}`}
            />
          )}
          {notFoundCount > 0 && (
            <div
              style={{ width: `${(notFoundCount / totalRules) * 100}%` }}
              className="bg-[#2da44e]"
              title={`未发现 ${notFoundCount}`}
            />
          )}
          {unanalyzedCount > 0 && (
            <div
              style={{ width: `${(unanalyzedCount / totalRules) * 100}%` }}
              className="bg-[#bf8700]"
              title={`无法分析 ${unanalyzedCount}`}
            />
          )}
          {disabledCount > 0 && (
            <div
              style={{ width: `${(disabledCount / totalRules) * 100}%` }}
              className="bg-[#afb8c1]"
              title={`未启用 ${disabledCount}`}
            />
          )}
        </div>

        <div className="mt-2 grid grid-cols-2 gap-1.5 text-[11px] text-[#59636e]">
          <span className="flex items-center gap-1.5">
            <span className="h-2 w-2 rounded-full bg-[#cf222e]" /> 命中{" "}
            <strong className="text-[#1f2328]">{hitCount}</strong>
          </span>
          <span className="flex items-center gap-1.5">
            <span className="h-2 w-2 rounded-full bg-[#2da44e]" /> 未发现{" "}
            <strong className="text-[#1f2328]">{notFoundCount}</strong>
          </span>
          <span className="flex items-center gap-1.5">
            <span className="h-2 w-2 rounded-full bg-[#bf8700]" /> 无法分析{" "}
            <strong className="text-[#1f2328]">{unanalyzedCount}</strong>
          </span>
          <span className="flex items-center gap-1.5">
            <span className="h-2 w-2 rounded-full bg-[#afb8c1]" /> 未启用{" "}
            <strong className="text-[#1f2328]">{disabledCount}</strong>
          </span>
        </div>
      </div>

      {/* Grouped Hit Rules Quick-Jump Navigator */}
      <div className="flex min-h-0 flex-1 flex-col">
        <div className="flex items-center justify-between px-3.5 pt-3 pb-1.5">
          <span className="text-xs font-semibold text-[#1f2328]">命中规则速跳</span>
          <span
            className="rounded-full bg-[#eaeef2] px-1.5 py-0.5 text-[11px] font-semibold text-[#59636e]"
            title={report ? `${groupedRules.length} 条命中规则，共 ${report.findings.length} 条线索` : undefined}
          >
            {groupedRules.length}
            {report && report.findings.length > groupedRules.length ? `/${report.findings.length}` : ""}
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
                        {group.gatekeeper && <ShieldAlert size={11} className="shrink-0 text-[#cf222e]" />}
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
              {report ? "本次分析未命中风险线索" : "载入报告后显示命中线索"}
            </div>
          )}
        </div>
      </div>

      {/* Footer */}
      <div className="flex items-center justify-between border-t border-[#d0d7de] px-3.5 py-2 text-[11px] text-[#59636e]">
        <span className="flex items-center gap-1.5">
          <span className="h-2 w-2 rounded-full bg-[#2da44e]" /> FastAPI /api/v1
        </span>
        <span>{totalRules} 条活跃规则</span>
      </div>
    </aside>
  );
}
