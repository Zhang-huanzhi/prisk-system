"use client";

import { useMemo } from "react";
import {
  AlertCircle,
  ArrowUpRight,
  ChevronRight,
  CircleHelp,
  ShieldAlert,
} from "lucide-react";
import { groupFindingsByRuleAndFile } from "@/lib/evidence-groups";
import { buildReportBreakdown } from "@/lib/scoring-model";
import {
  collaborationCopy,
  DOMAIN_LABELS,
  DOMAIN_ORDER,
  findingAbsenceCopy,
  gatekeeperSummary,
  reasonText,
  ruleDomain,
  ruleLabel,
  shortSha,
} from "@/lib/formatters";
import type { Evidence, Report, RuleCatalogItem } from "@/types/audit";
import { DomainIcon, GatekeeperPill, RiskPill, SeverityPill } from "@/components/shared/Badges";
import { FrameworkResolutionCard } from "@/components/overview/FrameworkResolutionCard";
import { ScoreBreakdownCard } from "@/components/scoring/ScoreBreakdownCard";

type Props = {
  report: Report;
  catalogMap: Map<string, RuleCatalogItem>;
  baselineScore: number | null;
  onShowRules: () => void;
  onShowCode: () => void;
  onShowScoring: () => void;
  onOpenRuleCard: (ruleId: string) => void;
  onLocate: (evidence: Evidence) => void;
};

export function OverviewTab({
  report,
  catalogMap,
  baselineScore,
  onShowRules,
  onShowCode,
  onShowScoring,
  onOpenRuleCard,
  onLocate,
}: Props) {
  const collaboration = collaborationCopy(report);
  const gatekeeper = gatekeeperSummary(report, catalogMap);
  const scoreBreakdown = useMemo(
    () => buildReportBreakdown(report, catalogMap),
    [report, catalogMap],
  );

  const groupedRules = useMemo(
    () => groupFindingsByRuleAndFile(report, catalogMap),
    [report, catalogMap],
  );
  const topGroups = groupedRules.slice(0, 6);

  const hitsByDomain = useMemo(() => {
    const map = new Map<string, { rules: number; findings: number }>();
    for (const group of groupedRules) {
      const d = ruleDomain(group.ruleId);
      const curr = map.get(d) ?? { rules: 0, findings: 0 };
      curr.rules += 1;
      curr.findings += group.totalFindings;
      map.set(d, curr);
    }
    return map;
  }, [groupedRules]);

  return (
    <div className="space-y-4">
      {/* Top Score & Change Summary Card */}
      <section className="grid gap-4 rounded-lg border border-[#d0d7de] bg-white p-5 md:grid-cols-[240px_1fr]">
        <div className="flex flex-col justify-between border-b border-[#d8dee4] pb-4 md:border-r md:border-b-0 md:pr-5 md:pb-0">
          <div>
            <span className="text-xs font-medium text-[#59636e]">人工复核优先级评分</span>
            <div className="mt-1 flex items-baseline gap-1.5">
              <strong className="text-4xl font-bold tracking-tight text-[#1f2328]">{report.score}</strong>
              <span className="text-sm text-[#59636e]">/ 100</span>
            </div>
            <div className="mt-2">
              <RiskPill level={report.risk_level} />
            </div>
          </div>
          <div className="mt-4 space-y-0.5 text-xs text-[#59636e]">
            <div title={`当前预设启用规则权重上限 ${report.score_basis.maximum_points} pts`}>
              累计权重：{report.score_basis.earned_points} pts（锚点 k={report.score_basis.saturation_anchor ?? 12}）
            </div>
            <div>
              基线：{baselineScore ?? report.score} · 阈值 {report.score_basis.configuration.thresholds.medium}/
              {report.score_basis.configuration.thresholds.high}
            </div>
          </div>
        </div>

        <div className="grid grid-cols-2 gap-3 sm:grid-cols-3">
          <div className="rounded-md border border-[#d8dee4] bg-[#f6f8fa] p-3">
            <span className="text-xs text-[#59636e]">变更文件</span>
            <strong className="mt-1 block text-xl font-bold text-[#1f2328]">{report.summary.files_changed}</strong>
            <small className="text-[11px] text-[#59636e]">
              业务 {report.summary.business_files} · 测试 {report.summary.test_files}
            </small>
          </div>
          <div className="rounded-md border border-[#d8dee4] bg-[#f6f8fa] p-3">
            <span className="text-xs text-[#59636e]">代码增删</span>
            <strong className="mt-1 block font-mono text-xl font-bold">
              <span className="text-[#1a7f37]">+{report.summary.additions}</span>{" "}
              <span className="text-sm text-[#cf222e]">−{report.summary.deletions}</span>
            </strong>
            <small className="font-mono text-[11px] text-[#59636e]">
              {shortSha(report.base_sha)} → {shortSha(report.head_sha)}
            </small>
          </div>
          <div className="rounded-md border border-[#d8dee4] bg-[#f6f8fa] p-3">
            <span className="text-xs text-[#59636e]">命中规则 / 线索</span>
            <strong className="mt-1 block text-xl font-bold text-[#1f2328]">
              {groupedRules.length}
              <span className="ml-1 text-sm font-normal text-[#59636e]">规则</span>
            </strong>
            <small className="text-[11px] text-[#59636e]">
              共 {report.findings.length} 条线索 · 覆盖 {(report.summary.domains ?? []).length} 个关注域
            </small>
          </div>

          {/* 6-Domain Matrix Strip */}
          <div className="col-span-2 rounded-md border border-[#d8dee4] bg-white p-3 sm:col-span-3">
            <span className="mb-2 block text-xs font-medium text-[#59636e]">六大关注域命中分布（命中规则数）</span>
            <div className="grid grid-cols-3 gap-2 sm:grid-cols-6">
              {DOMAIN_ORDER.map((domain) => {
                const stats = hitsByDomain.get(domain);
                const ruleCount = stats?.rules ?? 0;
                const findingCount = stats?.findings ?? 0;
                return (
                  <div
                    key={domain}
                    title={
                      findingCount > 0
                        ? `${DOMAIN_LABELS[domain]}：命中 ${ruleCount} 条规则，共 ${findingCount} 条线索`
                        : `${DOMAIN_LABELS[domain]}：无命中`
                    }
                    className={`flex items-center justify-between rounded border px-2 py-1.5 text-xs ${
                      ruleCount > 0
                        ? "border-[#ff8182] bg-[#ffebe9]/70 text-[#cf222e]"
                        : "border-[#d8dee4] bg-[#f6f8fa] text-[#59636e]"
                    }`}
                  >
                    <span className="flex items-center gap-1 truncate font-medium">
                      <DomainIcon domain={domain} size={13} />
                      <span className="truncate">{DOMAIN_LABELS[domain]}</span>
                    </span>
                    <strong className="ml-1 font-mono">{ruleCount}</strong>
                  </div>
                );
              })}
            </div>
          </div>
        </div>
      </section>

      {/* Gatekeeper Lift Alert */}
      {gatekeeper && (
        <div className="flex items-start gap-3 rounded-lg border border-[#ff8182] bg-[#ffebe9] p-4 text-[#1f2328]">
          <ShieldAlert size={20} className="mt-0.5 shrink-0 text-[#cf222e]" />
          <div className="space-y-1">
            <strong className="block text-[13px] font-semibold text-[#cf222e]">{gatekeeper.text}</strong>
            {gatekeeper.hits.length > 0 && (
              <small className="block font-mono text-xs text-[#59636e]">
                结构证据：{gatekeeper.hits.map((h) => `${h.path ?? "未知文件"} (${h.operation ?? "迁移操作"})`).join("；")}
              </small>
            )}
          </div>
        </div>
      )}

      {/* Test Collaboration Banner */}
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

      {/* White-box Score Breakdown */}
      <ScoreBreakdownCard
        breakdown={scoreBreakdown}
        variant="compact"
        onOpenRule={onOpenRuleCard}
        onLocateEvidence={onLocate}
        onOpenScoringPage={onShowScoring}
      />

      {/* Main Two-Column Insights */}
      <div className="grid gap-4 lg:grid-cols-[1.35fr_1fr]">
        {/* Top Grouped Findings Direct Jump */}
        <section className="overflow-hidden rounded-lg border border-[#d0d7de] bg-white">
          <div className="flex items-center justify-between border-b border-[#d0d7de] bg-[#f6f8fa] px-4 py-3">
            <div>
              <h2 className="text-sm font-semibold text-[#1f2328]">重点风险规则（按规则聚合，点击直达代码）</h2>
              <p className="text-xs text-[#59636e]">
                同类重复线索已自动聚合，避免大 PR 中单规则刷屏；完整文件分布见「规则三态」
              </p>
            </div>
            <button type="button" onClick={onShowRules} className="primer-btn text-xs">
              查看全部规则 <ChevronRight size={13} />
            </button>
          </div>

          {topGroups.length > 0 ? (
            <div className="divide-y divide-[#d8dee4]">
              {topGroups.map((group) => {
                const firstFile = group.files[0]?.path;
                return (
                  <button
                    key={group.ruleId}
                    type="button"
                    onClick={() => (group.firstEvidence ? onLocate(group.firstEvidence) : onShowRules())}
                    className="flex w-full items-center gap-3 px-4 py-3 text-left transition hover:bg-[#f6f8fa]"
                  >
                    <span className="shrink-0 text-[#0969da]">
                      <DomainIcon domain={ruleDomain(group.ruleId)} size={16} />
                    </span>
                    <div className="min-w-0 flex-1">
                      <div className="flex flex-wrap items-center gap-1.5">
                        <strong className="truncate text-[13px] font-semibold text-[#1f2328]">
                          {ruleLabel(group.ruleId, catalogMap)}
                        </strong>
                        <SeverityPill severity={group.severity} />
                        {group.gatekeeper && <GatekeeperPill compact />}
                        {group.totalFindings > 1 && (
                          <span className="rounded-full bg-[#ffebe9] px-1.5 py-0.5 font-mono text-[10px] font-semibold text-[#cf222e]">
                            ×{group.totalFindings}
                          </span>
                        )}
                      </div>
                      <small className="mt-0.5 block truncate font-mono text-[11px] text-[#59636e]">
                        {firstFile ?? group.ruleId}
                        {group.fileCount > 1 ? ` 等 ${group.fileCount} 个文件` : ""} · {group.totalEvidence} 处证据
                      </small>
                    </div>
                    <ArrowUpRight size={15} className="shrink-0 text-[#59636e]" />
                  </button>
                );
              })}
              {groupedRules.length > 6 && (
                <div className="bg-[#f6f8fa]/60 px-4 py-2 text-center text-xs text-[#59636e]">
                  其余 {groupedRules.length - 6} 条命中规则请在「规则三态」中按文件展开查看
                </div>
              )}
            </div>
          ) : (
            <div className="flex flex-col items-center gap-2 p-8 text-center text-xs text-[#59636e]">
              <CircleHelp size={20} />
              <p>{findingAbsenceCopy(report)}</p>
            </div>
          )}
        </section>

        {/* Scope & Unanalyzed Gaps Card */}
        <section className="overflow-hidden rounded-lg border border-[#d0d7de] bg-white">
          <div className="flex items-center justify-between border-b border-[#d0d7de] bg-[#f6f8fa] px-4 py-3">
            <div>
              <h2 className="text-sm font-semibold text-[#1f2328]">变更范围与分析缺口</h2>
              <p className="text-xs text-[#59636e]">
                {report.diff_mode === "three_dot" ? "base...head 三点对比快照" : "冻结 PR 三点快照"}
              </p>
            </div>
            <button type="button" onClick={onShowCode} className="primer-btn text-xs">
              审查代码 <ChevronRight size={13} />
            </button>
          </div>

          <div className="divide-y divide-[#d8dee4] px-4 text-[13px]">
            <div className="flex items-center justify-between py-2.5">
              <span className="text-[#59636e]">业务代码文件</span>
              <strong>{report.summary.business_files}</strong>
            </div>
            <div className="flex items-center justify-between py-2.5">
              <span className="text-[#59636e]">测试代码文件</span>
              <strong>{report.summary.test_files}</strong>
            </div>
            <div className="flex items-center justify-between py-2.5">
              <span className="text-[#59636e]">配置与其他文件</span>
              <strong>
                {Math.max(0, report.summary.files_changed - report.summary.business_files - report.summary.test_files)}
              </strong>
            </div>
            <div className="flex items-center justify-between py-2.5">
              <span className="text-[#59636e]">AST 解析降级</span>
              <strong className={report.summary.parse_degraded ? "text-[#9a6700]" : "text-[#1a7f37]"}>
                {report.summary.parse_degraded ? "存在降级" : "全部正常"}
              </strong>
            </div>
          </div>

          {report.summary.unanalyzed && report.summary.unanalyzed.length > 0 && (
            <div className="border-t border-[#d0d7de] bg-[#fff8c5]/60 p-3.5 text-xs text-[#6a4c00]">
              <strong className="mb-1 block font-semibold">
                分析缺口提醒（{report.summary.unanalyzed.length} 项，不视作代码安全通过）：
              </strong>
              <ul className="list-disc space-y-0.5 pl-4">
                {report.summary.unanalyzed.slice(0, 5).map((item, idx) => (
                  <li key={idx}>
                    <code className="font-mono">{item.path || "本次变更"}</code> · {reasonText(item.reason)}
                  </li>
                ))}
                {report.summary.unanalyzed.length > 5 && (
                  <li>其余 {report.summary.unanalyzed.length - 5} 项请前往「规则三态」视图查看</li>
                )}
              </ul>
            </div>
          )}
        </section>
      </div>

      {/* Zero-Config Framework Base Resolution Diagnostics (Local Branch Reports) */}
      {report.summary.framework_resolution && (
        <FrameworkResolutionCard resolution={report.summary.framework_resolution} />
      )}
    </div>
  );
}
