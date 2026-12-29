"use client";

import { useState } from "react";
import {
  ArrowRight,
  BookOpen,
  CheckCircle2,
  ExternalLink,
  FlaskConical,
  GitBranch,
  Info,
  Layers,
  Lock,
  ShieldCheck,
  Sliders,
  Table2,
  TrendingDown,
} from "lucide-react";
import { EVALUATION_SUMMARY, formatPct } from "@/lib/evaluation-summary";
import { emptyFilters } from "@/lib/rule-browser";
import type { WorkbenchState } from "@/hooks/useWorkbench";
import { DisclosureSection } from "@/components/shared/DisclosureSection";
import { CrossParadigmPanel } from "./CrossParadigmPanel";
import { RuleValidationMatrix } from "./RuleValidationMatrix";

type Props = {
  wb: WorkbenchState;
};

type EvalTabId = "overview" | "matrix" | "presets" | "dogfooding";

const ROLE_LABELS: Record<string, { text: string; cls: string }> = {
  convergence: { text: "首轮调优样本仓", cls: "bg-[#ddf4ff] text-[#0969da]" },
  heldout_blind: { text: "独立未见验证仓", cls: "bg-[#dafbe1] text-[#1a7f37]" },
  drf_baseline: { text: "DRF 对照基线", cls: "bg-[#eaeef2] text-[#526478]" },
};

export function EvaluationPage({ wb }: Props) {
  const [activeTab, setActiveTab] = useState<EvalTabId>("overview");

  const s = EVALUATION_SUMMARY;
  const gb = s.golden_benchmark;
  const drf = s.drf_baseline;
  const blind = s.fastapi_heldout_blind;
  const fa = s.fastapi_3repo_final;
  const ei = s.dogfooding_isolated;
  const maxStageFindings = Math.max(...s.convergence.stages.map((st) => st.total_findings), 1);
  const validatedTotal = s.per_rule.filter((r) => r.lifecycle === "validated").length;

  const openRuleInKb = (ruleId: string) => {
    wb.browseRules(ruleId, emptyFilters);
  };

  const tabs: { id: EvalTabId; step: string; label: string; hint: string; icon: typeof FlaskConical }[] = [
    {
      id: "overview",
      step: "01",
      label: "核心结论与对照",
      hint: "收敛趋势 · 独立仓 · 双栈对比",
      icon: TrendingDown,
    },
    {
      id: "matrix",
      step: "02",
      label: `规则检验矩阵 (${s.per_rule.length})`,
      hint: `${validatedTotal} 已验证 · 按包/来源筛选`,
      icon: Table2,
    },
    {
      id: "presets",
      step: "03",
      label: "策略区分度与红线",
      hint: `4 套预设 · ${fa.gatekeeper_details.length} 笔真实红线`,
      icon: Sliders,
    },
    {
      id: "dogfooding",
      step: "04",
      label: "实际项目案例",
      hint: `${ei.repo} · ${ei.commits_analyzed} 提交`,
      icon: GitBranch,
    },
  ];

  return (
    <main className="mx-auto w-full max-w-[1440px] space-y-5 px-4 py-5 sm:px-7">
      {/* Compact Page Header */}
      <header className="flex flex-wrap items-start justify-between gap-4 border-b border-[#d8dee4] pb-4">
        <div className="max-w-[780px]">
          <div className="mb-1.5 inline-flex items-center gap-1.5 rounded-full border border-[#b6d8fc] bg-[#eef6ff] px-2.5 py-0.5 text-xs font-semibold text-[#0969da]">
            <FlaskConical size={13} /> 规则评测与实证验证
          </div>
          <h1 className="text-2xl font-bold tracking-tight text-[#14243a]">规则评测与验证</h1>
          <p className="mt-1 text-sm text-[#526478]">
            先看顶部 4 项核心结论，再按下方四个专题切换查看详细对比、规则矩阵与项目案例。
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-2">
          <button
            type="button"
            onClick={() => wb.openView("kb")}
            className="inline-flex items-center gap-1.5 rounded-md border border-[#d0d7de] bg-white px-3 py-1.5 text-xs font-semibold text-[#14243a] hover:bg-[#f6f8fa]"
          >
            <BookOpen size={14} /> 浏览规则知识库
          </button>
          <button
            type="button"
            onClick={() => wb.openView("scoring")}
            className="inline-flex items-center gap-1.5 rounded-md bg-[#0969da] px-3 py-1.5 text-xs font-semibold text-white hover:bg-[#075ebf]"
          >
            了解评分模型 <ArrowRight size={13} />
          </button>
        </div>
      </header>

      {/* Layer 1: 4 Scannable Executive KPI Tiles */}
      <section aria-label="核心评测指标" className="grid gap-3 sm:grid-cols-2 xl:grid-cols-4">
        <div className="rounded-xl border border-[#d0d7de] bg-white px-4 py-3.5">
          <div className="text-xs font-semibold text-[#0969da]">L1 · 基准测试集</div>
          <div className="mt-1 flex items-baseline gap-2">
            <span className="font-mono text-2xl font-bold text-[#14243a]">
              {gb.passed_cases}/{gb.total_cases}
            </span>
            <span className="rounded bg-[#dafbe1] px-1.5 py-0.5 font-mono text-[11px] font-semibold text-[#1a7f37]">
              {formatPct(gb.pass_rate, 0)}
            </span>
          </div>
          <p className="mt-1 mb-0 text-xs text-[#59636e]">
            {gb.rules_covered} 条活跃规则正/反/边界全覆盖
          </p>
        </div>

        <div className="rounded-xl border border-[#d0d7de] bg-white px-4 py-3.5">
          <div className="text-xs font-semibold text-[#526478]">L2–L3 · 公开开源 PR</div>
          <div className="mt-1 flex items-baseline gap-2">
            <span className="font-mono text-2xl font-bold text-[#14243a]">
              {drf.total_prs + fa.total_prs} PR
            </span>
            <span className="font-mono text-xs text-[#1a7f37]">含 {blind.total_prs} 独立仓</span>
          </div>
          <p className="mt-1 mb-0 text-xs text-[#59636e]">
            DRF 3 仓 ({drf.total_prs}) + FastAPI 3 仓 ({fa.total_prs})
          </p>
        </div>

        <div className="rounded-xl border border-[#b6d8fc] bg-[#f8fbff] px-4 py-3.5">
          <div className="text-xs font-semibold text-[#0969da]">跨框架栈隔离</div>
          <div className="mt-1 flex items-baseline gap-2">
            <span className="font-mono text-2xl font-bold text-[#1a7f37]">
              {blind.django_drf_leaks} 误启用
            </span>
            <span className="font-mono text-xs text-[#59636e]">核心引擎 {s.core_engine_diff_lines} 改动</span>
          </div>
          <p className="mt-1 mb-0 text-xs text-[#59636e]">
            FastAPI 仓自动识别 100%，Django/DRF 零泄漏
          </p>
        </div>

        <div className="rounded-xl border border-[#d0d7de] bg-white px-4 py-3.5">
          <div className="text-xs font-semibold text-[#526478]">真实仓验证规则</div>
          <div className="mt-1 flex items-baseline gap-2">
            <span className="font-mono text-2xl font-bold text-[#14243a]">
              {validatedTotal}/{s.per_rule.length}
            </span>
            <span className="font-mono text-xs text-[#59636e]">覆盖 8 个规则包</span>
          </div>
          <p className="mt-1 mb-0 text-xs text-[#59636e]">
            DRF 与 FastAPI 双栈并行验证，低频规则基准全过
          </p>
        </div>
      </section>

      {/* Layer 2: Guided 4-Tab Bar */}
      <nav
        aria-label="评测专题导航"
        role="tablist"
        className="grid gap-2 rounded-xl border border-[#d0d7de] bg-[#f6f8fa] p-1.5 sm:grid-cols-2 lg:grid-cols-4"
      >
        {tabs.map((tab) => {
          const Icon = tab.icon;
          const active = activeTab === tab.id;
          return (
            <button
              key={tab.id}
              type="button"
              role="tab"
              aria-selected={active}
              onClick={() => setActiveTab(tab.id)}
              className={`flex items-start gap-2.5 rounded-lg px-3.5 py-2.5 text-left transition ${
                active
                  ? "bg-white text-[#14243a] shadow-xs ring-1 ring-[#0969da]/35"
                  : "text-[#526478] hover:bg-white/60 hover:text-[#14243a]"
              }`}
            >
              <span
                className={`mt-0.5 inline-flex h-5 w-5 shrink-0 items-center justify-center rounded-md font-mono text-[11px] font-bold ${
                  active ? "bg-[#0969da] text-white" : "bg-[#eaeef2] text-[#526478]"
                }`}
              >
                {tab.step}
              </span>
              <span className="min-w-0 flex-1">
                <span className="flex items-center gap-1.5 text-[13px] font-semibold">
                  <Icon size={14} className={active ? "text-[#0969da]" : "text-[#59636e]"} />
                  <span className="truncate">{tab.label}</span>
                </span>
                <span className="mt-0.5 block truncate text-[11.5px] text-[#59636e]">
                  {tab.hint}
                </span>
              </span>
            </button>
          );
        })}
      </nav>

      {/* TAB 01: Core Conclusions & Cross-Paradigm Overview */}
      {activeTab === "overview" && (
        <div className="space-y-4">
          {/* Core Block A: Convergence + Held-out Blind Test */}
          <section className="overflow-hidden rounded-xl border border-[#d0d7de] bg-white">
            <div className="flex flex-wrap items-center justify-between gap-2 border-b border-[#d0d7de] bg-[#f6f8fa] px-5 py-3">
              <div>
                <h2 className="flex items-center gap-2 text-[15.5px] font-semibold text-[#14243a]">
                  <TrendingDown size={17} className="text-[#1a7f37]" />
                  误报收敛趋势与未见仓独立测试
                </h2>
                <p className="mt-0.5 text-xs text-[#59636e]">
                  通过 {s.convergence.total_universal_fixes} 项通用规则边界优化降低误报，并在未见仓 {blind.repo}（{blind.total_prs} PR）上验证泛化性。
                </p>
              </div>
              <button
                type="button"
                onClick={() => setActiveTab("matrix")}
                className="inline-flex items-center gap-1 text-xs font-semibold text-[#0969da] hover:underline"
              >
                查看逐条规则检验 <ArrowRight size={13} />
              </button>
            </div>

            <div className="grid gap-5 p-5 lg:grid-cols-12">
              {/* 4-stage visual progression (compact) */}
              <div className="space-y-2.5 lg:col-span-7">
                {s.convergence.stages.map((st) => {
                  const widthPct = Math.max(8, Math.round((st.total_findings / maxStageFindings) * 100));
                  const isRound1 = st.stage_id === "task063_round1";
                  const isBlind = st.stage_id === "task064_mealie_blind";
                  return (
                    <div
                      key={st.stage_id}
                      className="rounded-lg border border-[#eaeef2] bg-[#fbfcfe] px-3.5 py-2.5"
                    >
                      <div className="flex flex-wrap items-baseline justify-between gap-2">
                        <div className="min-w-0">
                          <strong className="text-[13px] font-semibold text-[#14243a]">{st.label}</strong>
                          <span className="ml-2 font-mono text-[11px] text-[#59636e]">{st.scope}</span>
                        </div>
                        <div className="flex flex-wrap items-center gap-2 font-mono text-[11.5px]">
                          <span>
                            告警 <strong>{st.total_findings}</strong>
                          </span>
                          <span className="text-[#8c959f]">·</span>
                          <span>
                            静态边界 <strong>{formatPct(st.static_boundary_rate)}</strong>
                          </span>
                        </div>
                      </div>
                      <div className="mt-1.5 h-2 w-full overflow-hidden rounded-full bg-[#eaeef2]">
                        <div
                          className={`h-full rounded-full ${
                            isRound1 ? "bg-[#cf222e]/75" : isBlind ? "bg-[#1a7f37]" : "bg-[#0969da]"
                          }`}
                          style={{ width: `${widthPct}%` }}
                        />
                      </div>
                    </div>
                  );
                })}
              </div>

              {/* Compact held-out blind test card */}
              <div className="flex flex-col justify-between rounded-lg border border-[#aceebb] bg-[#f2fbf5] p-4 lg:col-span-5">
                <div>
                  <div className="text-xs font-semibold text-[#1a7f37]">
                    未见仓库独立测试（{blind.repo} · {blind.total_prs} PR，未改规则）
                  </div>
                  <dl className="mt-3 grid grid-cols-2 gap-3 text-xs">
                    <div>
                      <dt className="text-[#526478]">依赖栈自动识别</dt>
                      <dd className="mt-0.5 font-mono text-base font-bold text-[#14243a]">
                        {blind.zero_config_matched}/{blind.total_prs} (100%)
                      </dd>
                    </div>
                    <div>
                      <dt className="text-[#526478]">Django/DRF 误启用</dt>
                      <dd className="mt-0.5 font-mono text-base font-bold text-[#1a7f37]">
                        {blind.django_drf_leaks}
                      </dd>
                    </div>
                    <div>
                      <dt className="text-[#526478]">风险分均值 / 中高风险</dt>
                      <dd className="mt-0.5 font-mono text-sm font-semibold text-[#14243a]">
                        {blind.score_summary.mean} / {formatPct(blind.score_summary.med_high_rate)}
                      </dd>
                    </div>
                    <div>
                      <dt className="text-[#526478]">FastAPI 栈规则触发</dt>
                      <dd className="mt-0.5 font-mono text-sm font-semibold text-[#14243a]">
                        {blind.v22_new_triggered} / 21 条
                      </dd>
                    </div>
                  </dl>
                </div>
                <p className="mt-3 mb-0 border-t border-[#aceebb]/70 pt-2.5 text-xs leading-relaxed text-[#355c42]">
                  直接运行新仓库，风险分均值（{blind.score_summary.mean}）与 DRF 基线（{drf.score_summary.mean}）接近，证明前序优化具备跨仓通用性。
                </p>
              </div>
            </div>
          </section>

          {/* Core Block B: FastAPI vs DRF Macro Comparison */}
          <CrossParadigmPanel
            section="macro"
            summary={s}
            catalogMap={wb.catalogMap}
            packMap={wb.packMap}
            onOpenRule={openRuleInKb}
          />

          {/* Layer 3: Collapsed Deep Audit Details */}
          <div className="space-y-3">
            <DisclosureSection
              title="分仓统计详表与 17 项边界优化清单"
              icon={<Layers size={15} className="text-[#0969da]" />}
              summary={`dispatch / polar / mealie 分仓指标 · ${s.convergence.total_universal_fixes} 项通用修复`}
            >
              <div className="space-y-5">
                <div className="space-y-2">
                  <h3 className="text-sm font-semibold text-[#14243a]">
                    FastAPI 3 个开源仓库分仓统计（n = 240）
                  </h3>
                  <p className="text-xs leading-relaxed text-[#526478]">
                    每仓按 75% 随机抽样 + 25% 定向抽样（筛选路由、模型、迁移或鉴权相关 PR）构建。
                    <code className="mx-1 font-mono text-[11px]">mealie</code>定向组中高风险占比（10.0%）略低于随机组（12.2%），因定向样本多为纯新增表/列迁移，未触发破坏性删除告警。
                  </p>
                  <div className="overflow-x-auto">
                    <table className="w-full min-w-[760px] text-left text-[12.5px]">
                      <thead className="border-b border-[#dbe4ee] text-[#526478]">
                        <tr>
                          <th className="py-2 pr-3 font-semibold">开源仓库</th>
                          <th className="px-3 py-2 font-semibold">样本用途</th>
                          <th className="px-3 py-2 font-semibold">识别依赖清单</th>
                          <th className="px-3 py-2 font-semibold">PR 数（随机 / 定向）</th>
                          <th className="px-3 py-2 font-semibold">均值 / P50 / P90 / 最大</th>
                          <th className="px-3 py-2 font-semibold">随机 → 定向中高风险</th>
                          <th className="py-2 pl-3 font-semibold">红线（净抬升）</th>
                        </tr>
                      </thead>
                      <tbody className="divide-y divide-[#eaeef2]">
                        {fa.repos.map((repo) => {
                          const badge = ROLE_LABELS[repo.role] ?? ROLE_LABELS.convergence;
                          return (
                            <tr key={repo.repo} className="hover:bg-[#f6f8fa]">
                              <td className="py-2 pr-3 font-mono font-semibold text-[#14243a]">{repo.repo}</td>
                              <td className="px-3 py-2">
                                <span className={`rounded-full px-2 py-0.5 text-[11px] font-semibold ${badge.cls}`}>
                                  {badge.text}
                                </span>
                              </td>
                              <td className="px-3 py-2 font-mono text-[11.5px] text-[#526478]">
                                {repo.manifest_files.join(", ")}
                              </td>
                              <td className="px-3 py-2 font-mono">
                                {repo.total_prs} ({repo.random_prs} / {repo.targeted_prs})
                              </td>
                              <td className="px-3 py-2 font-mono">
                                {repo.mean} / {repo.p50} / {repo.p90} / {repo.max}
                              </td>
                              <td className="px-3 py-2 font-mono">
                                {formatPct(repo.random_med_high_rate)} → {formatPct(repo.targeted_med_high_rate)}
                                {repo.lift != null && <span className="ml-1 text-[#59636e]">({repo.lift}×)</span>}
                              </td>
                              <td className="py-2 pl-3 font-mono">
                                {repo.gatekeeper_triggered} ({repo.gatekeeper_net_lift})
                              </td>
                            </tr>
                          );
                        })}
                      </tbody>
                    </table>
                  </div>
                </div>

                <div className="grid gap-4 border-t border-[#eaeef2] pt-4 lg:grid-cols-2">
                  <div>
                    <h4 className="text-xs font-semibold text-[#14243a]">
                      {s.convergence.total_universal_fixes} 项通用优化概览（核心引擎 6 个文件 0 改动）
                    </h4>
                    <ul className="mt-2 space-y-1.5 text-xs leading-relaxed text-[#45576b]">
                      {s.convergence.highlights.map((item) => (
                        <li key={item} className="flex items-start gap-1.5">
                          <span className="mt-1.5 h-1.5 w-1.5 shrink-0 rounded-full bg-[#0969da]" />
                          <span>{item}</span>
                        </li>
                      ))}
                    </ul>
                  </div>

                  <div>
                    <h4 className="text-xs font-semibold text-[#14243a]">各阶段变化说明</h4>
                    <ul className="mt-2 space-y-2 text-xs leading-relaxed text-[#526478]">
                      {s.convergence.stages.map((st) => (
                        <li key={st.stage_id} className="rounded border border-[#eaeef2] bg-[#fbfcfe] px-3 py-2">
                          <strong className="text-[#14243a]">{st.label}：</strong>
                          {st.note}
                        </li>
                      ))}
                    </ul>
                  </div>
                </div>
              </div>
            </DisclosureSection>

            <DisclosureSection
              title="验证原则与实验范围局限"
              icon={<Info size={15} className="text-[#526478]" />}
              summary="固定默认权重不拟合样本 · 未做全量双盲标注 · 静态分析边界声明"
            >
              <div className="space-y-4">
                <div className="grid gap-3 md:grid-cols-3 text-xs leading-relaxed text-[#526478]">
                  <div className="rounded-lg border border-[#eaeef2] bg-[#fbfcfe] p-3.5">
                    <div className="flex items-center gap-1.5 font-semibold text-[#14243a]">
                      <ShieldCheck size={14} className="text-[#1a7f37]" /> 跨框架隔离与状态守恒
                    </div>
                    <p className="mt-1 mb-0">
                      240 笔 FastAPI PR 与 30 笔 EiheiZone 提交中，Django/DRF 规则误启用次数为 0；每笔 PR 均完整统计 57 条规则状态并披露未覆盖依赖。
                    </p>
                  </div>
                  <div className="rounded-lg border border-[#eaeef2] bg-[#fbfcfe] p-3.5">
                    <div className="flex items-center gap-1.5 font-semibold text-[#14243a]">
                      <CheckCircle2 size={14} className="text-[#0969da]" /> 固定默认权重，不针对样本调参
                    </div>
                    <p className="mt-1 mb-0">
                      Django/DRF 与 FastAPI 全栈规则统一沿用严重度默认权重、k=12 饱和曲线与 30/65 阈值，仅通过规则包 AST 优化收敛误报，核心引擎保持 0 行改动。
                    </p>
                  </div>
                  <div className="rounded-lg border border-[#eaeef2] bg-[#fbfcfe] p-3.5">
                    <div className="flex items-center gap-1.5 font-semibold text-[#14243a]">
                      <FlaskConical size={14} className="text-[#8250df]" /> 分阶段独立口径
                    </div>
                    <p className="mt-1 mb-0">
                      mealie 120 PR 独立测试单独归档，不覆盖基线；低频规则的历史提交定向检索（25 笔确认命中）与随机抽样命中率分开统计。
                    </p>
                  </div>
                </div>

                <div className="grid gap-3 border-t border-[#eaeef2] pt-4 md:grid-cols-3 text-xs leading-relaxed text-[#526478]">
                  <div className="rounded-lg border border-[#eaeef2] bg-white p-3.5">
                    <div className="font-semibold text-[#14243a]">1. 评测方式与标注边界</div>
                    <p className="mt-1 mb-0">
                      480 笔公开 PR 以基准测试集、跨仓统计、未见仓测试与红线/历史提交人工核验为主，未对全部告警开展多人双盲标注，因此不汇报全量精确率与召回率。
                    </p>
                  </div>
                  <div className="rounded-lg border border-[#eaeef2] bg-white p-3.5">
                    <div className="font-semibold text-[#14243a]">2. 低频安全规则的样本稀疏性</div>
                    <p className="mt-1 mb-0">
                      部分高危安全反模式在成熟开源仓中罕见而未触发，当前以基准测试全过且 0 误报作为阶段验收标准。
                    </p>
                  </div>
                  <div className="rounded-lg border border-[#eaeef2] bg-white p-3.5">
                    <div className="font-semibold text-[#14243a]">3. 静态分析能力边界</div>
                    <p className="mt-1 mb-0">
                      系统基于 Git Diff 与 Python AST 只读静态分析，对动态反射或运行时装配保守记为「无法分析」，不构成全局安全证明。
                    </p>
                  </div>
                </div>
              </div>
            </DisclosureSection>
          </div>
        </div>
      )}

      {/* TAB 02: 57-Rule Validation Matrix */}
      {activeTab === "matrix" && (
        <RuleValidationMatrix rows={s.per_rule} packMap={wb.packMap} onOpenRule={openRuleInKb} />
      )}

      {/* TAB 03: 4-Preset Distinction & Gatekeeper Real PRs */}
      {activeTab === "presets" && (
        <CrossParadigmPanel
          section="presets"
          summary={s}
          catalogMap={wb.catalogMap}
          packMap={wb.packMap}
          onOpenRule={openRuleInKb}
        />
      )}

      {/* TAB 04: Isolated EiheiZone Dogfooding Case Study */}
      {activeTab === "dogfooding" && (
        <section className="space-y-4">
          <div className="overflow-hidden rounded-xl border border-[#d4a72c]/70 bg-white">
            <div className="flex flex-wrap items-center justify-between gap-2 border-b border-[#d4a72c]/50 bg-[#fffdf2] px-5 py-3.5">
              <div>
                <h2 className="flex items-center gap-2 text-[16px] font-semibold text-[#14243a]">
                  <GitBranch size={17} className="text-[#9a6700]" />
                  实际项目仓库验证（{ei.repo}）
                </h2>
                <p className="mt-0.5 text-xs text-[#6e5210]">
                  真实 FastAPI 多模块仓库只读试跑，与公开 240 PR 评测分开统计，不含本机路径与私有凭据。
                </p>
              </div>
              <span className="inline-flex items-center gap-1 rounded-full border border-[#d4a72c] bg-[#fff8c5] px-2.5 py-1 text-xs font-semibold text-[#804d00]">
                <Lock size={12} /> 独立统计 · n = {ei.commits_analyzed} 提交
              </span>
            </div>

            <div className="space-y-5 p-5">
              <dl className="grid gap-3 sm:grid-cols-2 lg:grid-cols-4 text-xs">
                <div className="rounded-lg border border-[#eaeef2] bg-[#fbfcfe] p-3">
                  <dt className="text-[#59636e]">子目录依赖清单识别</dt>
                  <dd className="mt-1 font-mono text-sm font-bold text-[#14243a]">
                    {ei.zero_config_matched}/{ei.commits_analyzed} ({ei.manifest_path})
                  </dd>
                </div>
                <div className="rounded-lg border border-[#eaeef2] bg-[#fbfcfe] p-3">
                  <dt className="text-[#59636e]">Django/DRF 误启用 / 缺上下文</dt>
                  <dd className="mt-1 font-mono text-sm font-bold text-[#1a7f37]">
                    {ei.django_drf_leaks} / {ei.missing_framework_context}
                  </dd>
                </div>
                <div className="rounded-lg border border-[#eaeef2] bg-[#fbfcfe] p-3">
                  <dt className="text-[#59636e]">解析缓存复用（4 套预设）</dt>
                  <dd className="mt-1 font-mono text-sm font-bold text-[#0969da]">
                    {ei.cache_tier1_hits} / {ei.cache_tier1_total}
                  </dd>
                </div>
                <div className="rounded-lg border border-[#eaeef2] bg-[#fbfcfe] p-3">
                  <dt className="text-[#59636e]">覆盖工程写法</dt>
                  <dd className="mt-1 font-mono text-xs font-semibold text-[#14243a]">
                    {ei.patterns_verified.sync_routes} 同步路由 · {ei.patterns_verified.generic_response_models} 泛型模型 ·{" "}
                    {ei.patterns_verified.alembic_revisions} 迁移
                  </dd>
                </div>
              </dl>

              <div className="space-y-2.5">
                <h3 className="text-sm font-semibold text-[#14243a]">典型提交分析结果</h3>
                <div className="grid gap-3 md:grid-cols-2">
                  {ei.highlights.map((item) => (
                    <div key={item.commit} className="rounded-lg border border-[#d8dee4] bg-[#fbfcfe] p-3.5">
                      <div className="flex flex-wrap items-center justify-between gap-2">
                        <div className="flex items-center gap-2">
                          <a
                            href={`https://github.com/${ei.repo}/commit/${item.commit}`}
                            target="_blank"
                            rel="noreferrer"
                            title={`在 GitHub 查看 ${ei.repo}@${item.commit}`}
                            className="inline-flex items-center gap-1 rounded bg-[#eaeef2] px-1.5 py-0.5 font-mono text-xs font-semibold text-[#0969da] hover:bg-[#ddf4ff] hover:underline"
                          >
                            {item.commit}
                            <ExternalLink size={11} />
                          </a>
                          <strong className="text-[13px] font-semibold text-[#14243a]">{item.title}</strong>
                        </div>
                        <span className="text-[11px] font-medium text-[#0969da]">{item.scores}</span>
                      </div>
                      <p className="mt-1.5 mb-0 text-xs leading-relaxed text-[#45576b]">{item.takeaway}</p>
                    </div>
                  ))}
                </div>
              </div>
            </div>
          </div>

          <DisclosureSection
            title="未覆盖第三方依赖与静态分析边界"
            icon={<Info size={15} className="text-[#526478]" />}
            summary={`${ei.unsupported_deps.length} 项未覆盖依赖 · ${ei.known_boundaries.length} 条静态边界说明`}
          >
            <div className="grid gap-4 md:grid-cols-2">
              <div>
                <div className="text-xs font-semibold text-[#14243a]">未覆盖的第三方依赖</div>
                <div className="mt-2 flex flex-wrap gap-1.5">
                  {ei.unsupported_deps.map((dep) => (
                    <span
                      key={dep}
                      className="rounded-md border border-[#d0d7de] bg-[#f6f8fa] px-2 py-0.5 font-mono text-[11.5px] text-[#526478]"
                    >
                      {dep}
                    </span>
                  ))}
                </div>
              </div>

              <div>
                <div className="text-xs font-semibold text-[#14243a]">当前静态分析边界（不做单项目特化）</div>
                <ul className="mt-2 space-y-1 text-xs leading-relaxed text-[#526478]">
                  {ei.known_boundaries.map((b) => (
                    <li key={b}>· {b}</li>
                  ))}
                </ul>
              </div>
            </div>
          </DisclosureSection>
        </section>
      )}
    </main>
  );
}
