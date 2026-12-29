"use client";

import { ExternalLink, Layers, ShieldAlert, Sliders } from "lucide-react";
import { formatPct, type EvaluationSummary } from "@/lib/evaluation-types";
import { packDisplayName, riskLabel } from "@/lib/formatters";
import type { PackSummary, RuleCatalogItem } from "@/types/audit";
import { PackPill, RiskPill } from "@/components/shared/Badges";
import { DisclosureSection } from "@/components/shared/DisclosureSection";

type Props = {
  section?: "all" | "macro" | "presets";
  summary: EvaluationSummary;
  catalogMap: Map<string, RuleCatalogItem>;
  packMap: Map<string, PackSummary>;
  onOpenRule: (ruleId: string) => void;
};

const PRESET_NAMES: Record<string, string> = {
  balanced: "均衡全量基线",
  security_focus: "安全审阅优先",
  release_migration: "发布与迁移护栏",
  daily_review: "日常开发复核",
};

function trackLabel(track: string): string {
  if (track.endsWith("_targeted")) return "定向抽样";
  if (track.endsWith("_random")) return "随机抽样";
  return track;
}

function UnanalyzedStackedBar({
  label,
  cneRate,
  staticRate,
  cneCount,
  mfc,
  pcu,
  usd,
}: {
  label: string;
  cneRate: number;
  staticRate: number;
  cneCount: number;
  mfc: number;
  pcu: number;
  usd: number;
}) {
  const cnePct = Math.max(0, Math.min(100, cneRate * 100));
  const staticPct = Math.max(0, Math.min(100 - cnePct, staticRate * 100));
  return (
    <div className="space-y-1.5">
      <div className="flex flex-wrap items-baseline justify-between gap-2 text-xs">
        <strong className="font-semibold text-[#14243a]">{label}</strong>
        <span className="font-mono text-[#526478]">
          未涉及 {formatPct(cneRate)} ({cneCount}) · 静态边界{" "}
          <strong className="text-[#9a6700]">{formatPct(staticRate)}</strong> ({mfc + pcu + usd})
        </span>
      </div>
      <div className="flex h-2.5 w-full overflow-hidden rounded-full bg-[#eaeef2]">
        <div
          className="h-full bg-[#9ec5fe]"
          style={{ width: `${cnePct.toFixed(1)}%` }}
          title={`本次未涉及：${formatPct(cneRate)}`}
        />
        <div
          className="h-full bg-[#d4a72c]"
          style={{ width: `${staticPct.toFixed(1)}%` }}
          title={`真实静态边界：${formatPct(staticRate)}`}
        />
      </div>
      <p className="m-0 text-[11px] text-[#59636e]">
        静态边界细分：缺框架上下文 {mfc} · 路径分类不可用 {pcu} · 结构细节受限 {usd}
      </p>
    </div>
  );
}

export function CrossParadigmPanel({
  section = "all",
  summary,
  catalogMap,
  packMap,
  onOpenRule,
}: Props) {
  const drf = summary.drf_baseline;
  const fa = summary.fastapi_3repo_final;
  const { presets, pairwise } = fa.preset_distinction;
  const showMacro = section === "all" || section === "macro";
  const showPresets = section === "all" || section === "presets";

  return (
    <section className="space-y-4">
      {showMacro && (
        <div className="overflow-hidden rounded-xl border border-[#d0d7de] bg-white">
          <div className="border-b border-[#d0d7de] bg-[#f6f8fa] px-5 py-3">
            <h2 className="flex items-center gap-2 text-[15.5px] font-semibold text-[#14243a]">
              <Layers size={17} className="text-[#0969da]" />
              多框架对照：FastAPI 3 仓（240 PR）vs DRF 3 仓（240 PR）
            </h2>
            <p className="mt-0.5 text-xs text-[#59636e]">
              相同 240 PR 抽样结构（180 随机 + 60 定向）与评分参数（k=12，30/65 阈值），未反向调权。
            </p>
          </div>

          <div className="grid gap-5 p-5 lg:grid-cols-2">
            {/* Macro cross-paradigm comparison */}
            <div className="overflow-x-auto">
              <table className="w-full text-left text-[13px]">
                <thead className="border-b border-[#dbe4ee] text-[#526478]">
                  <tr>
                    <th className="py-2 pr-3 font-semibold">对照指标</th>
                    <th className="px-3 py-2 font-semibold">FastAPI (n=240)</th>
                    <th className="py-2 pl-3 font-semibold">DRF (n=240)</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-[#eaeef2] font-mono text-[12.5px]">
                  <tr>
                    <td className="py-2 pr-3 font-sans text-[#1f2328]">零分 PR 占比</td>
                    <td className="px-3 py-2">{formatPct(fa.score_summary.zero_rate)}</td>
                    <td className="py-2 pl-3">{formatPct(drf.score_summary.zero_rate)}</td>
                  </tr>
                  <tr>
                    <td className="py-2 pr-3 font-sans text-[#1f2328]">均值 / P50 / P90 / 最大值</td>
                    <td className="px-3 py-2">
                      {fa.score_summary.mean} / {fa.score_summary.p50} / {fa.score_summary.p90} / {fa.score_summary.max}
                    </td>
                    <td className="py-2 pl-3">
                      {drf.score_summary.mean} / {drf.score_summary.p50} / {drf.score_summary.p90} / {drf.score_summary.max}
                    </td>
                  </tr>
                  <tr>
                    <td className="py-2 pr-3 font-sans text-[#1f2328]">中高风险 PR 占比</td>
                    <td className="px-3 py-2 font-semibold text-[#0969da]">
                      {formatPct(fa.score_summary.med_high_rate)} ({fa.score_summary.med_high_count}/240)
                    </td>
                    <td className="py-2 pl-3">
                      {formatPct(drf.score_summary.med_high_rate)} ({drf.score_summary.med_high_count}/240)
                    </td>
                  </tr>
                  <tr>
                    <td className="py-2 pr-3 font-sans text-[#1f2328]">激活规则数 / 实际触发数</td>
                    <td className="px-3 py-2">
                      {fa.active_rule_count} / {fa.triggered_active_rules}
                    </td>
                    <td className="py-2 pl-3">
                      {drf.active_rule_count} / {drf.triggered_rule_count}
                    </td>
                  </tr>
                  <tr>
                    <td className="py-2 pr-3 font-sans text-[#1f2328]">跨文件自动解析基类</td>
                    <td className="px-3 py-2 font-semibold text-[#1a7f37]">
                      {fa.framework_resolution.resolved_in_repo} / {fa.framework_resolution.total_classes} 类
                    </td>
                    <td className="py-2 pl-3">
                      {drf.framework_resolution.resolved_in_repo} / {drf.framework_resolution.total_classes} 类
                    </td>
                  </tr>
                  <tr>
                    <td className="py-2 pr-3 font-sans text-[#1f2328]">静态分析边界占比</td>
                    <td className="px-3 py-2 font-semibold text-[#1a7f37]">
                      {formatPct(fa.unanalyzed.static_boundary_rate)}
                    </td>
                    <td className="py-2 pl-3">{formatPct(drf.unanalyzed.static_boundary_rate)}</td>
                  </tr>
                </tbody>
              </table>
            </div>

            {/* Unanalyzed two-layer visual bars */}
            <div className="flex flex-col justify-between space-y-4 rounded-lg border border-[#d8dee4] bg-[#fbfcfe] p-4">
              <div>
                <h3 className="text-sm font-semibold text-[#14243a]">无法分析（Unanalyzed）原因构成</h3>
                <p className="mt-1 mb-0 text-xs text-[#59636e]">
                  区分「本次 PR 未涉及对象」与「静态分析能力边界」，不把无关文件混成盲区。
                </p>
              </div>
              <div className="space-y-4">
                <UnanalyzedStackedBar
                  label="FastAPI 3 仓（240 PR）"
                  cneRate={fa.unanalyzed.context_not_established_rate}
                  staticRate={fa.unanalyzed.static_boundary_rate}
                  cneCount={fa.unanalyzed.context_not_established}
                  mfc={fa.unanalyzed.missing_framework_context}
                  pcu={fa.unanalyzed.path_classification_unavailable}
                  usd={fa.unanalyzed.unsupported_structure_details}
                />
                <UnanalyzedStackedBar
                  label="DRF 3 仓（240 PR）"
                  cneRate={drf.unanalyzed.context_not_established_rate}
                  staticRate={drf.unanalyzed.static_boundary_rate}
                  cneCount={drf.unanalyzed.context_not_established}
                  mfc={drf.unanalyzed.missing_framework_context}
                  pcu={drf.unanalyzed.path_classification_unavailable}
                  usd={drf.unanalyzed.unsupported_structure_details}
                />
              </div>
            </div>
          </div>

          {/* General layer reuse table (collapsed by default) */}
          <div className="border-t border-[#eaeef2] p-3">
            <DisclosureSection
              compact
              title="通用规则包（python + workflow）双框架命中明细"
              summary={`${fa.general_layer_comparison.length} 条通用规则在 DRF vs FastAPI 240 PR 的命中率对比`}
            >
              <div className="overflow-x-auto">
                <table className="w-full min-w-[620px] text-left text-[12.5px]">
                  <thead className="border-b border-[#dbe4ee] text-[#526478]">
                    <tr>
                      <th className="py-2 pr-3 font-semibold">规则</th>
                      <th className="px-3 py-2 font-semibold">规则包</th>
                      <th className="px-3 py-2 font-semibold">FastAPI 240 PR</th>
                      <th className="py-2 pl-3 font-semibold">DRF 240 PR</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-[#eaeef2]">
                    {fa.general_layer_comparison.map((row) => {
                      const meta = catalogMap.get(row.rule_id);
                      return (
                        <tr key={row.rule_id} className="hover:bg-[#f6f8fa]">
                          <td className="py-2 pr-3">
                            <button
                              type="button"
                              onClick={() => onOpenRule(row.rule_id)}
                              className="text-left font-medium text-[#0969da] hover:underline"
                            >
                              {meta?.name ?? row.rule_id}
                            </button>
                            <div className="font-mono text-[11px] text-[#59636e]">{row.rule_id}</div>
                          </td>
                          <td className="px-3 py-2">
                            <PackPill pack={row.pack} label={packDisplayName(row.pack, packMap)} alwaysOn />
                          </td>
                          <td className="px-3 py-2 font-mono">
                            {row.fastapi_hit_prs} PR ({formatPct(row.fastapi_hit_rate)} / {row.fastapi_findings})
                          </td>
                          <td className="py-2 pl-3 font-mono text-[#526478]">
                            {row.drf_hit_prs} PR ({formatPct(row.drf_hit_rate)} / {row.drf_findings})
                          </td>
                        </tr>
                      );
                    })}
                  </tbody>
                </table>
              </div>
            </DisclosureSection>
          </div>
        </div>
      )}

      {showPresets && (
        <div className="grid gap-4 xl:grid-cols-12">
          <div className="space-y-3 xl:col-span-7">
            <div className="overflow-hidden rounded-xl border border-[#d0d7de] bg-white">
              <div className="border-b border-[#d0d7de] bg-[#f6f8fa] px-5 py-3">
                <h3 className="flex items-center gap-2 text-[15.5px] font-semibold text-[#14243a]">
                  <Sliders size={16} className="text-[#0969da]" />
                  四套审查预设在 FastAPI 240 PR 上的区分度
                </h3>
              </div>
              <div className="overflow-x-auto p-4">
                <table className="w-full min-w-[520px] text-left text-[12.5px]">
                  <thead className="border-b border-[#dbe4ee] text-[#526478]">
                    <tr>
                      <th className="py-2 pr-3 font-semibold">预设</th>
                      <th className="px-2 py-2 font-semibold">启用规则</th>
                      <th className="px-2 py-2 font-semibold">阈值</th>
                      <th className="px-2 py-2 font-semibold">低 / 中 / 高</th>
                      <th className="px-2 py-2 font-semibold">中高风险</th>
                      <th className="py-2 pl-2 font-semibold">均值 / P90 / 最大</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-[#eaeef2] font-mono">
                    {presets.map((p) => (
                      <tr key={p.preset}>
                        <td className="py-2 pr-3 font-sans">
                          <div className="font-medium text-[#14243a]">{PRESET_NAMES[p.preset] ?? p.preset}</div>
                          <div className="font-mono text-[11px] text-[#59636e]">{p.preset}</div>
                        </td>
                        <td className="px-2 py-2">{p.enabled_rule_count}</td>
                        <td className="px-2 py-2">
                          {p.thresholds.medium}/{p.thresholds.high}
                        </td>
                        <td className="px-2 py-2">
                          {p.low}/{p.medium}/{p.high}
                        </td>
                        <td className="px-2 py-2 font-semibold text-[#0969da]">{formatPct(p.med_high_rate)}</td>
                        <td className="py-2 pl-2">
                          {p.mean} / {p.p90} / {p.max}
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </div>

            <DisclosureSection
              compact
              title={`两两策略配对差异明细（${pairwise.length} 组）`}
              summary="查看任意两套预设间的分级差异率与最大分差"
            >
              <div className="grid gap-2 sm:grid-cols-2 lg:grid-cols-3">
                {pairwise.map((pw) => (
                  <div
                    key={`${pw.left}-${pw.right}`}
                    className="rounded-lg border border-[#d8dee4] bg-[#fbfcfe] px-3 py-2 text-[11.5px]"
                  >
                    <div className="font-mono text-[#526478]">
                      {pw.left} vs {pw.right}
                    </div>
                    <div className="mt-1 flex items-baseline justify-between">
                      <span className="text-[#1f2328]">分级差异</span>
                      <strong className="font-mono text-[13px] text-[#0969da]">
                        {formatPct(pw.level_diff_rate)} ({pw.level_diff_prs})
                      </strong>
                    </div>
                    <div className="text-[11px] text-[#59636e]">
                      分值变化 {formatPct(pw.score_diff_rate)} · 最大分差 {pw.max_abs_delta}
                    </div>
                  </div>
                ))}
              </div>
            </DisclosureSection>
          </div>

          {/* Real Gatekeeper triggers */}
          <div className="overflow-hidden rounded-xl border border-[#d0d7de] bg-white xl:col-span-5">
            <div className="border-b border-[#d0d7de] bg-[#f6f8fa] px-5 py-3">
              <h3 className="flex items-center gap-2 text-[15.5px] font-semibold text-[#14243a]">
                <ShieldAlert size={16} className="text-[#cf222e]" />
                红线（Gatekeeper）真实触发 PR（{fa.gatekeeper_details.length} 笔）
              </h3>
            </div>
            <div className="divide-y divide-[#eaeef2] p-4">
              {fa.gatekeeper_details.map((gk) => (
                <div key={`${gk.repo}-${gk.pr_number}`} className="py-3 first:pt-0 last:pb-0">
                  <div className="flex flex-wrap items-center justify-between gap-2">
                    <a
                      href={`https://github.com/${gk.repo}/pull/${gk.pr_number}`}
                      target="_blank"
                      rel="noreferrer"
                      className="inline-flex items-center gap-1 font-mono text-[13px] font-semibold text-[#0969da] hover:underline"
                    >
                      {gk.repo}#{gk.pr_number}
                      <ExternalLink size={12} />
                    </a>
                    <div className="flex items-center gap-1.5">
                      <span className="font-mono text-xs text-[#526478]">分值 {gk.score}</span>
                      {gk.net_lift ? (
                        <span className="rounded-full bg-[#ffebe9] px-2 py-0.5 text-[11px] font-semibold text-[#cf222e]">
                          抬升：{riskLabel(gk.level_without_gk)} → {riskLabel(gk.level_with_gk)}
                        </span>
                      ) : (
                        <RiskPill level={gk.level_with_gk} />
                      )}
                    </div>
                  </div>
                  <div className="mt-1.5 flex flex-wrap items-center gap-1.5">
                    <span className="rounded bg-[#f6f8fa] px-1.5 py-0.5 text-[11px] text-[#59636e]">
                      {trackLabel(gk.track)}
                    </span>
                    {gk.rule_ids.map((rid) => (
                      <button
                        key={rid}
                        type="button"
                        onClick={() => onOpenRule(rid)}
                        className="rounded border border-[#ff8182]/60 bg-[#ffebe9]/50 px-1.5 py-0.5 font-mono text-[11px] text-[#b4232a] hover:bg-[#ffebe9]"
                      >
                        {rid}
                      </button>
                    ))}
                  </div>
                </div>
              ))}
            </div>
          </div>
        </div>
      )}
    </section>
  );
}
