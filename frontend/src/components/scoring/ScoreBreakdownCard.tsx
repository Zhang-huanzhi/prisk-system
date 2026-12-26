"use client";

import { useState } from "react";
import { ArrowRight, Calculator, ChevronDown, ChevronUp, Info, MapPin, ShieldAlert } from "lucide-react";
import { DOMAIN_LABELS, riskLabel } from "@/lib/formatters";
import type { ScoreBreakdown } from "@/lib/scoring-model";
import type { Evidence } from "@/types/audit";
import { DomainIcon, GatekeeperPill, RiskPill, SeverityPill } from "@/components/shared/Badges";
import { TermHint } from "@/components/shared/TermHint";

type Props = {
  breakdown: ScoreBreakdown;
  variant?: "full" | "compact";
  modeLabel?: string;
  onOpenRule?: (ruleId: string) => void;
  onLocateEvidence?: (evidence: Evidence) => void;
  onOpenScoringPage?: () => void;
};

function formulaSumText(breakdown: ScoreBreakdown): string {
  if (breakdown.contributions.length === 0) return "0";
  const weights = breakdown.contributions.map((item) => item.weight);
  if (weights.length <= 8) return weights.join(" + ");
  return `${weights.slice(0, 6).join(" + ")} + … + ${weights[weights.length - 1]}`;
}

export function ScoreBreakdownCard({
  breakdown,
  variant = "full",
  modeLabel,
  onOpenRule,
  onLocateEvidence,
  onOpenScoringPage,
}: Props) {
  const [expanded, setExpanded] = useState(false);
  const compact = variant === "compact";
  const visibleRows =
    compact && !expanded ? breakdown.contributions.slice(0, 5) : breakdown.contributions;
  const hiddenCount = breakdown.contributions.length - visibleRows.length;

  const verdictText =
    breakdown.gatekeeperCase === "threshold_and_gatekeeper"
      ? `统计分 ${breakdown.score} 已达到优先复核阈值（≥ ${breakdown.thresholds.high}），且命中红线（Gatekeeper）规则，判定为「优先复核」。`
      : breakdown.gatekeeperCase === "lifted_by_gatekeeper"
        ? `统计分 ${breakdown.score} 原对应「${riskLabel(breakdown.baseLevel)}」（阈值 ${breakdown.thresholds.medium}/${breakdown.thresholds.high}），因命中红线（Gatekeeper）一票抬升至「优先复核」，统计分保持 ${breakdown.score} 不变。`
        : `按策略「${breakdown.presetName}${breakdown.customized ? " · 定制" : ""}」阈值（建议 ≥ ${breakdown.thresholds.medium} / 优先 ≥ ${breakdown.thresholds.high}），判定为「${riskLabel(breakdown.finalLevel)}」。`;

  return (
    <section className="overflow-hidden rounded-xl border border-[#d0d7de] bg-white">
      <div className="flex flex-wrap items-center justify-between gap-2 border-b border-[#d0d7de] bg-[#f6f8fa] px-4 py-3">
        <div className="flex flex-wrap items-center gap-2">
          <Calculator size={16} className="text-[#0969da]" />
          <h2 className="text-sm font-semibold text-[#1f2328]">
            {compact ? "本次评分计算明细（去重白盒拆解）" : "单规则去重权重明细与公式代入"}
          </h2>
          {modeLabel && (
            <span className="rounded-full border border-[#d0d7de] bg-white px-2 py-0.5 text-[11px] font-medium text-[#526478]">
              {modeLabel}
            </span>
          )}
        </div>
        <div className="flex flex-wrap items-center gap-2">
          <RiskPill level={breakdown.finalLevel} score={breakdown.score} />
          {breakdown.gatekeeperLift && <GatekeeperPill compact />}
          {onOpenScoringPage && (
            <button
              type="button"
              onClick={onOpenScoringPage}
              className="inline-flex items-center gap-1 text-xs font-semibold text-[#0969da] hover:underline"
            >
              饱和曲线与策略对照 <ArrowRight size={13} />
            </button>
          )}
        </div>
      </div>

      {/* White-box substitution strip */}
      <div className="border-b border-[#eaeef2] bg-[#fbfcfe] px-4 py-3.5">
        <div className="grid gap-3 md:grid-cols-3">
          <div className="rounded-lg border border-[#dbe4ee] bg-white px-3 py-2.5">
            <span className="text-[11px] font-medium text-[#526478]">① 按规则去重求和 W</span>
            <div className="mt-1 font-mono text-sm font-semibold break-all text-[#14243a]">
              W = {formulaSumText(breakdown)} ={" "}
              <span className="text-[#0969da]">{breakdown.earnedPoints}</span> pts
            </div>
            <p className="mt-1 text-[11px] text-[#59636e]">
              {breakdown.uniqueRuleCount} 条计分规则
              {breakdown.totalFindings > breakdown.uniqueRuleCount
                ? `（共 ${breakdown.totalFindings} 条线索，同规则重复命中只计 1 次）`
                : breakdown.totalFindings > 0
                  ? `（共 ${breakdown.totalFindings} 条线索）`
                  : "（无命中规则）"}
            </p>
          </div>

          <div className="rounded-lg border border-[#dbe4ee] bg-white px-3 py-2.5">
            <span className="inline-flex items-center gap-1 text-[11px] font-medium text-[#526478]">
              ② 指数饱和映射（k={breakdown.anchor}）
              <TermHint termKey="anchor_k" />
            </span>
            <div className="mt-1 font-mono text-sm font-semibold text-[#14243a]">
              100 × (1 − e<sup>−{breakdown.earnedPoints}/{breakdown.anchor}</sup>) ≈{" "}
              {breakdown.rawScore.toFixed(2)} →{" "}
              <span className="text-[#cf222e]">{breakdown.score}</span>
            </div>
            <p className="mt-1 text-[11px] text-[#59636e]">
              四舍五入并截断至 [0, 100]（当前启用权重上限 {breakdown.maximumPoints} pts）
            </p>
          </div>

          <div
            className={`rounded-lg border px-3 py-2.5 ${
              breakdown.gatekeeperCase === "lifted_by_gatekeeper"
                ? "border-[#ff8182] bg-[#ffebe9]/60"
                : breakdown.gatekeeperCase === "threshold_and_gatekeeper"
                  ? "border-[#ff8182] bg-[#ffebe9]/35"
                  : "border-[#dbe4ee] bg-white"
            }`}
          >
            <span className="text-[11px] font-medium text-[#526478]">③ 阈值划分与红线判定</span>
            <p className="mt-1 text-xs leading-relaxed text-[#14243a]">{verdictText}</p>
          </div>
        </div>
      </div>

      {/* Deduplicated per-rule contribution rows */}
      {breakdown.contributions.length > 0 ? (
        <div className="divide-y divide-[#eaeef2]">
          {visibleRows.map((item) => (
            <div
              key={item.ruleId}
              className="flex flex-wrap items-center justify-between gap-3 px-4 py-2.5 text-sm hover:bg-[#f6f8fa]/70"
            >
              <div className="flex min-w-0 flex-1 items-start gap-2.5">
                <span className="mt-0.5 shrink-0 text-[#0969da]">
                  <DomainIcon domain={item.domain} size={15} />
                </span>
                <div className="min-w-0 flex-1">
                  <div className="flex flex-wrap items-center gap-1.5">
                    {onOpenRule ? (
                      <button
                        type="button"
                        onClick={() => onOpenRule(item.ruleId)}
                        className="truncate text-left font-semibold text-[#1f2328] hover:text-[#0969da] hover:underline"
                      >
                        {item.name}
                      </button>
                    ) : (
                      <strong className="truncate font-semibold text-[#1f2328]">{item.name}</strong>
                    )}
                    <SeverityPill severity={item.severity} />
                    {item.gatekeeperTriggered && (
                      <span className="inline-flex items-center gap-1 rounded-full bg-[#ffebe9] px-2 py-0.5 text-[11px] font-semibold text-[#cf222e]">
                        <ShieldAlert size={11} /> 红线触发
                      </span>
                    )}
                  </div>
                  <div className="mt-0.5 flex flex-wrap items-center gap-x-2 gap-y-0.5 text-xs text-[#59636e]">
                    <span>{DOMAIN_LABELS[item.domain] ?? item.domain}</span>
                    <span>·</span>
                    <code className="font-mono text-[11px]">{item.ruleId}</code>
                    {item.fileCount > 0 && (
                      <>
                        <span>·</span>
                        <span>{item.fileCount} 文件</span>
                      </>
                    )}
                  </div>
                </div>
              </div>

              <div className="flex shrink-0 flex-wrap items-center gap-2">
                {item.findingCount > 1 ? (
                  <span
                    className="rounded-full border border-[#d4a72c]/70 bg-[#fff8c5] px-2 py-0.5 font-mono text-[11px] font-semibold text-[#6a4c00]"
                    title={`该规则命中 ${item.findingCount} 条线索，按规则去重仅计入 1 次权重`}
                  >
                    ×{item.findingCount} 线索 → 仅计 1 次
                  </span>
                ) : (
                  <span className="rounded-full bg-[#f1f3f5] px-2 py-0.5 font-mono text-[11px] text-[#526478]">
                    命中 {Math.max(1, item.findingCount)} 处
                  </span>
                )}
                <span className="min-w-[58px] rounded-md border border-[#d0d7de] bg-[#f6f8fa] px-2 py-0.5 text-center font-mono text-xs font-bold text-[#14243a]">
                  +{item.weight} pts
                </span>
                {item.firstEvidence && onLocateEvidence && (
                  <button
                    type="button"
                    onClick={() => onLocateEvidence(item.firstEvidence!)}
                    className="inline-flex items-center gap-1 rounded-md border border-[#d0d7de] bg-white px-2 py-1 text-xs font-medium text-[#0969da] hover:bg-[#edf6ff]"
                    title="定位到该规则的首条证据代码行"
                  >
                    <MapPin size={12} /> 证据
                  </button>
                )}
                {onOpenRule && (
                  <button
                    type="button"
                    onClick={() => onOpenRule(item.ruleId)}
                    className="rounded-md p-1 text-[#59636e] hover:bg-[#eaeef2] hover:text-[#0969da]"
                    title="查看规则说明卡片"
                    aria-label={`查看 ${item.name} 规则卡片`}
                  >
                    <Info size={14} />
                  </button>
                )}
              </div>
            </div>
          ))}

          {compact && (hiddenCount > 0 || expanded) && breakdown.contributions.length > 5 && (
            <div className="bg-[#f6f8fa]/70 px-4 py-2 text-center">
              <button
                type="button"
                onClick={() => setExpanded((v) => !v)}
                className="inline-flex items-center gap-1 text-xs font-medium text-[#0969da] hover:underline"
              >
                {expanded ? (
                  <>
                    收起计分规则列表 <ChevronUp size={13} />
                  </>
                ) : (
                  <>
                    展开其余 {hiddenCount} 条计分规则 <ChevronDown size={13} />
                  </>
                )}
              </button>
            </div>
          )}
        </div>
      ) : (
        <div className="px-4 py-5 text-xs leading-relaxed text-[#59636e]">
          <strong className="text-[#1f2328]">本次无命中计分规则（W = 0 → 0 分）。</strong>{" "}
          {breakdown.outcomesRecorded
            ? `已激活规则中 ${breakdown.notFoundCount} 条未发现特征，${breakdown.unanalyzedCount} 条无法分析，${breakdown.disabledCount} 条策略未启用${breakdown.excludedByStackCount > 0 ? `（另有 ${breakdown.excludedByStackCount} 条按技术栈跳过）` : ""}。0 分仅表示当前策略下无命中线索，不构成代码安全证明。`
            : "当前结果未记录完整规则终态，0 分不能解释为所有检查项通过或代码安全。"}
        </div>
      )}
    </section>
  );
}
