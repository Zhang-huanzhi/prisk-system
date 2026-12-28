"use client";

import {
  ArrowRight,
  BookOpen,
  CheckCircle2,
  ExternalLink,
  FlaskConical,
  GitBranch,
  Info,
  Lock,
  ShieldCheck,
  TrendingDown,
} from "lucide-react";
import { EVALUATION_SUMMARY, formatPct } from "@/lib/evaluation-summary";
import { emptyFilters } from "@/lib/rule-browser";
import type { WorkbenchState } from "@/hooks/useWorkbench";
import { CrossParadigmPanel } from "./CrossParadigmPanel";
import { RuleValidationMatrix } from "./RuleValidationMatrix";

type Props = {
  wb: WorkbenchState;
};

const ROLE_LABELS: Record<string, { text: string; cls: string }> = {
  convergence: { text: "首轮调优样本仓", cls: "bg-[#ddf4ff] text-[#0969da]" },
  heldout_blind: { text: "独立未见验证仓", cls: "bg-[#dafbe1] text-[#1a7f37]" },
  drf_baseline: { text: "DRF 对照基线", cls: "bg-[#eaeef2] text-[#526478]" },
};

export function EvaluationPage({ wb }: Props) {
  const s = EVALUATION_SUMMARY;
  const gb = s.golden_benchmark;
  const drf = s.drf_baseline;
  const blind = s.fastapi_heldout_blind;
  const fa = s.fastapi_3repo_final;
  const ei = s.dogfooding_isolated;
  const maxStageFindings = Math.max(...s.convergence.stages.map((st) => st.total_findings), 1);

  const openRuleInKb = (ruleId: string) => {
    wb.browseRules(ruleId, emptyFilters);
  };

  return (
    <main className="mx-auto w-full max-w-[1440px] space-y-6 px-4 py-5 sm:px-7">
      {/* Page Header */}
      <header className="flex flex-wrap items-start justify-between gap-4 border-b border-[#d8dee4] pb-5">
        <div className="max-w-[820px]">
          <div className="mb-1.5 inline-flex items-center gap-1.5 rounded-full border border-[#b6d8fc] bg-[#eef6ff] px-2.5 py-0.5 text-xs font-semibold text-[#0969da]">
            <FlaskConical size={13} /> 数据汇总自基准测试集与开源仓库评测报告
          </div>
          <h1 className="text-2xl font-bold tracking-tight text-[#14243a]">规则评测与验证</h1>
          <p className="mt-1.5 text-sm leading-relaxed text-[#526478]">
            展示 Prisk 规则知识库的验证方案与统计结果，包含{" "}
            <strong className="text-[#14243a]">{gb.rules_covered} 条规则 / {gb.total_cases} 条基准测试用例</strong>、
            <strong className="text-[#14243a]">DRF 3 个开源仓库 {drf.total_prs} 笔 PR</strong>、
            <strong className="text-[#14243a]">FastAPI 3 个开源仓库 {fa.total_prs} 笔 PR</strong>（含{" "}
            <strong className="text-[#1a7f37]">{blind.repo} {blind.total_prs} 笔未改动规则的独立测试</strong>），以及独立统计的{" "}
            <strong className="text-[#14243a]">{ei.repo} {ei.commits_analyzed} 笔提交验证</strong>。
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

      {/* Quick Anchor Bar */}
      <nav aria-label="评测验证页内导航" className="flex flex-wrap items-center gap-2 text-xs">
        {[
          ["#eval-protocol", "01 验证体系与原则"],
          ["#eval-convergence", "02 误报收敛与独立仓测试"],
          ["#eval-cross-paradigm", "03 多框架对照与场景预设"],
          ["#eval-rule-matrix", `04 ${s.per_rule.length} 条规则检验矩阵`],
          ["#eval-dogfooding", "05 实际项目验证（EiheiZone）"],
          ["#eval-limitations", "06 实验范围与已知局限"],
        ].map(([href, label]) => (
          <a
            key={href}
            href={href}
            className="rounded-full border border-[#d0d7de] bg-white px-3 py-1 font-medium text-[#45576b] hover:border-[#0969da] hover:text-[#0969da]"
          >
            {label}
          </a>
        ))}
      </nav>

      {/* Section 1: Methodology & 4-Layer Evidence Architecture */}
      <section id="eval-protocol" className="space-y-4">
        <div className="grid gap-3 sm:grid-cols-2 xl:grid-cols-4">
          <div className="rounded-xl border border-[#d0d7de] bg-white p-4">
            <div className="text-xs font-semibold text-[#0969da]">L1 · 规则基准测试集</div>
            <div className="mt-1.5 flex items-baseline gap-2">
              <span className="font-mono text-2xl font-bold text-[#14243a]">
                {gb.passed_cases} / {gb.total_cases}
              </span>
              <span className="rounded bg-[#dafbe1] px-1.5 py-0.5 font-mono text-[11px] font-semibold text-[#1a7f37]">
                {formatPct(gb.pass_rate, 0)}
              </span>
            </div>
            <p className="mt-1.5 text-xs leading-relaxed text-[#526478]">
              覆盖全部 {gb.rules_covered} 条活跃规则的正例、反例与静态边界用例，用于持续回归验证。
            </p>
          </div>

          <div className="rounded-xl border border-[#d0d7de] bg-white p-4">
            <div className="text-xs font-semibold text-[#526478]">L2 · DRF 开源仓基线</div>
            <div className="mt-1.5 flex items-baseline gap-2">
              <span className="font-mono text-2xl font-bold text-[#14243a]">{drf.total_prs} PR</span>
              <span className="font-mono text-xs text-[#59636e]">3 仓（{drf.random_prs} 随机 / {drf.targeted_prs} 定向）</span>
            </div>
            <p className="mt-1.5 text-xs leading-relaxed text-[#526478]">
              基于 NetBox、InvenTree、DefectDojo 的 v2.0 评测基线；36 条规则中 23 条在样本中触发，4 套预设结果保持一致。
            </p>
          </div>

          <div className="rounded-xl border border-[#b6d8fc] bg-[#f8fbff] p-4">
            <div className="text-xs font-semibold text-[#0969da]">L3 · FastAPI 开源仓评测</div>
            <div className="mt-1.5 flex items-baseline gap-2">
              <span className="font-mono text-2xl font-bold text-[#14243a]">{fa.total_prs} PR</span>
              <span className="font-mono text-xs text-[#1a7f37]">含 {blind.total_prs} PR 独立仓测试</span>
            </div>
            <p className="mt-1.5 text-xs leading-relaxed text-[#526478]">
              包含 dispatch (60)、polar (60) 与未见验证仓 mealie (120)；21 条新增规则中{" "}
              <strong className="text-[#14243a]">{fa.v22_new_validated_count} 条</strong>已在真实仓库中验证。
            </p>
          </div>

          <div className="rounded-xl border border-[#d4a72c]/70 bg-[#fffdf2] p-4">
            <div className="flex items-center justify-between gap-1 text-xs font-semibold text-[#804d00]">
              <span>L4 · 单项目实际仓库验证</span>
              <span className="inline-flex items-center gap-0.5 rounded bg-[#fff8c5] px-1.5 py-0.5 text-[10.5px]">
                <Lock size={10} /> 独立统计
              </span>
            </div>
            <div className="mt-1.5 flex items-baseline gap-2">
              <span className="font-mono text-2xl font-bold text-[#14243a]">{ei.commits_analyzed} 提交</span>
              <span className="font-mono text-xs text-[#59636e]">{ei.repo}</span>
            </div>
            <p className="mt-1.5 text-xs leading-relaxed text-[#526478]">
              多模块仓库子目录依赖自动识别（{ei.zero_config_matched}/{ei.commits_analyzed} 全部识别），结果不计入公开 240 PR 统计。
            </p>
          </div>
        </div>

        {/* Core evaluation principles */}
        <div className="grid gap-3 rounded-xl border border-[#d0d7de] bg-white p-4 md:grid-cols-3">
          <div className="space-y-1">
            <div className="flex items-center gap-1.5 text-xs font-semibold text-[#14243a]">
              <ShieldCheck size={14} className="text-[#1a7f37]" /> 跨框架隔离与状态统计一致
            </div>
            <p className="text-xs leading-relaxed text-[#526478]">
              240 笔 FastAPI PR 与 30 笔 EiheiZone 提交中，Django/DRF 规则误启用次数为{" "}
              <strong className="font-mono text-[#14243a]">0</strong>；每笔 PR 均完整统计 57 条规则状态，并列出未覆盖的第三方依赖。
            </p>
          </div>
          <div className="space-y-1">
            <div className="flex items-center gap-1.5 text-xs font-semibold text-[#14243a]">
              <CheckCircle2 size={14} className="text-[#0969da]" /> 固定默认权重，不针对样本调参
            </div>
            <p className="text-xs leading-relaxed text-[#526478]">
              21 条新增规则统一沿用严重度默认权重、k=12 指数饱和曲线与 30/65 分级阈值，仅通过改进规则包 AST 解析降低误报，核心引擎 6 个文件保持{" "}
              <strong className="font-mono text-[#14243a]">{s.core_engine_diff_lines} 行改动</strong>。
            </p>
          </div>
          <div className="space-y-1">
            <div className="flex items-center gap-1.5 text-xs font-semibold text-[#14243a]">
              <FlaskConical size={14} className="text-[#8250df]" /> 先独立测试、后优化的分阶段口径
            </div>
            <p className="text-xs leading-relaxed text-[#526478]">
              mealie 120 PR 未改动规则的独立测试结果单独归档，不覆盖历史基线；低频规则的主干历史定向检索（25 笔确认命中）与随机抽样命中率分开统计。
            </p>
          </div>
        </div>
      </section>

      {/* Section 2: Convergence & Held-Out Blind Test */}
      <section id="eval-convergence" className="overflow-hidden rounded-xl border border-[#d0d7de] bg-white">
        <div className="border-b border-[#d0d7de] bg-[#f6f8fa] px-5 py-3.5">
          <h2 className="flex items-center gap-2 text-[17px] font-semibold text-[#14243a]">
            <TrendingDown size={18} className="text-[#1a7f37]" />
            误报收敛过程、独立仓测试与分仓表现（共 {s.convergence.total_universal_fixes} 项通用优化）
          </h2>
          <p className="mt-0.5 text-xs text-[#526478]">
            记录从首轮直跑、两轮通用规则边界优化到第三仓独立测试的完整数据变化。
          </p>
        </div>

        <div className="grid gap-5 p-5 lg:grid-cols-12">
          {/* 4-stage visual progression */}
          <div className="space-y-3 lg:col-span-7">
            {s.convergence.stages.map((st) => {
              const widthPct = Math.max(8, Math.round((st.total_findings / maxStageFindings) * 100));
              const isRound1 = st.stage_id === "task063_round1";
              const isBlind = st.stage_id === "task064_mealie_blind";
              return (
                <div
                  key={st.stage_id}
                  className="rounded-lg border border-[#d8dee4] bg-[#fbfcfe] p-3.5"
                >
                  <div className="flex flex-wrap items-baseline justify-between gap-2">
                    <div>
                      <strong className="text-[13.5px] font-semibold text-[#14243a]">{st.label}</strong>
                      <span className="ml-2 font-mono text-[11.5px] text-[#59636e]">{st.scope}</span>
                    </div>
                    <div className="flex flex-wrap items-center gap-2 font-mono text-xs">
                      <span className="rounded bg-white px-2 py-0.5 border border-[#d8dee4]">
                        告警数 <strong>{st.total_findings}</strong>
                      </span>
                      <span className="rounded bg-white px-2 py-0.5 border border-[#d8dee4]">
                        缺框架上下文 <strong>{st.missing_framework_context}</strong>
                      </span>
                      <span className="rounded bg-white px-2 py-0.5 border border-[#d8dee4] text-[#526478]">
                        静态边界占比 {formatPct(st.static_boundary_rate)}
                      </span>
                    </div>
                  </div>
                  <div className="mt-2 h-2.5 w-full overflow-hidden rounded-full bg-[#eaeef2]">
                    <div
                      className={`h-full rounded-full ${
                        isRound1 ? "bg-[#cf222e]/75" : isBlind ? "bg-[#1a7f37]" : "bg-[#0969da]"
                      }`}
                      style={{ width: `${widthPct}%` }}
                    />
                  </div>
                  <p className="mt-2 text-xs leading-relaxed text-[#526478]">{st.note}</p>
                </div>
              );
            })}
          </div>

          {/* Convergence highlights + Blind test callout */}
          <div className="flex flex-col justify-between space-y-4 lg:col-span-5">
            <div className="rounded-lg border border-[#aceebb] bg-[#f2fbf5] p-4">
              <div className="text-xs font-semibold text-[#1a7f37]">未见仓库独立测试结果（mealie 120 PR，未改动规则）</div>
              <dl className="mt-2.5 grid grid-cols-2 gap-3 text-xs">
                <div>
                  <dt className="text-[#526478]">依赖栈自动识别</dt>
                  <dd className="mt-0.5 font-mono text-base font-bold text-[#14243a]">
                    {blind.zero_config_matched} / {blind.total_prs} (100%)
                  </dd>
                </div>
                <div>
                  <dt className="text-[#526478]">Django/DRF 误启用</dt>
                  <dd className="mt-0.5 font-mono text-base font-bold text-[#1a7f37]">{blind.django_drf_leaks}</dd>
                </div>
                <div>
                  <dt className="text-[#526478]">风险分均值 / 中高风险</dt>
                  <dd className="mt-0.5 font-mono text-sm font-semibold text-[#14243a]">
                    {blind.score_summary.mean} / {formatPct(blind.score_summary.med_high_rate)}
                  </dd>
                </div>
                <div>
                  <dt className="text-[#526478]">新增规则触发数</dt>
                  <dd className="mt-0.5 font-mono text-sm font-semibold text-[#14243a]">
                    {blind.v22_new_triggered} / 21（含 4 笔路由移除）
                  </dd>
                </div>
              </dl>
              <p className="mt-2.5 text-[11.5px] leading-relaxed text-[#355c42]">
                未改动前序规则代码直接运行新仓库，风险分均值（{blind.score_summary.mean}）与 DRF 基线（{drf.score_summary.mean}）接近，表明前 12 项边界优化具有跨仓库通用性。
              </p>
            </div>

            <div className="rounded-lg border border-[#d8dee4] bg-[#fbfcfe] p-4">
              <h3 className="text-xs font-semibold text-[#14243a]">17 项通用优化概览（核心引擎 6 个文件 0 改动）</h3>
              <ul className="mt-2 space-y-1.5 text-xs leading-relaxed text-[#45576b]">
                {s.convergence.highlights.map((item) => (
                  <li key={item} className="flex items-start gap-1.5">
                    <span className="mt-1.5 h-1.5 w-1.5 shrink-0 rounded-full bg-[#0969da]" />
                    <span>{item}</span>
                  </li>
                ))}
              </ul>
            </div>
          </div>
        </div>

        {/* 3-Repo breakdown table */}
        <div className="border-t border-[#d8dee4] px-5 py-4">
          <div className="mb-2.5 space-y-1">
            <h3 className="text-sm font-semibold text-[#14243a]">FastAPI 3 个开源仓库分仓统计（n = 240）</h3>
            <p className="text-xs leading-relaxed text-[#526478]">
              每仓按 75% 随机抽样 + 25% 定向抽样（筛选含路由、模型、迁移或鉴权相关改动的 PR）构建：随机组衡量日常 PR 的低噪水平，定向组观察高风险路径的区分度。
              <code className="mx-1 font-mono text-[11px]">mealie</code>定向组中高风险占比（10.0%）略低于随机组（12.2%），主要因为该仓定向样本多为纯新增表或新增字段迁移，未触发破坏性删除告警，说明规则不会仅凭文件名或关键词误报。
            </p>
          </div>
          <div className="overflow-x-auto">
            <table className="w-full min-w-[780px] text-left text-[12.5px]">
              <thead className="border-b border-[#dbe4ee] text-[#526478]">
                <tr>
                  <th className="py-2 pr-3 font-semibold">开源仓库</th>
                  <th className="px-3 py-2 font-semibold">样本用途</th>
                  <th className="px-3 py-2 font-semibold">识别依赖清单</th>
                  <th className="px-3 py-2 font-semibold">PR 数（随机 / 定向）</th>
                  <th className="px-3 py-2 font-semibold">均值 / 中位数 / P90 / 最大值</th>
                  <th className="px-3 py-2 font-semibold">随机 vs 定向中高风险占比</th>
                  <th className="py-2 pl-3 font-semibold">红线触发（净提升等级）</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-[#eaeef2]">
                {fa.repos.map((repo) => {
                  const badge = ROLE_LABELS[repo.role] ?? ROLE_LABELS.convergence;
                  return (
                    <tr key={repo.repo} className="hover:bg-[#f6f8fa]">
                      <td className="py-2.5 pr-3 font-mono font-semibold text-[#14243a]">{repo.repo}</td>
                      <td className="px-3 py-2.5">
                        <span className={`rounded-full px-2 py-0.5 text-[11px] font-semibold ${badge.cls}`}>
                          {badge.text}
                        </span>
                      </td>
                      <td className="px-3 py-2.5 font-mono text-[11.5px] text-[#526478]">
                        {repo.manifest_files.join(", ")}
                      </td>
                      <td className="px-3 py-2.5 font-mono">
                        {repo.total_prs} ({repo.random_prs} / {repo.targeted_prs})
                      </td>
                      <td className="px-3 py-2.5 font-mono">
                        {repo.mean} / {repo.p50} / {repo.p90} / {repo.max}
                      </td>
                      <td className="px-3 py-2.5 font-mono">
                        {formatPct(repo.random_med_high_rate)} → {formatPct(repo.targeted_med_high_rate)}
                        {repo.lift != null && <span className="ml-1 text-[#59636e]">({repo.lift}×)</span>}
                      </td>
                      <td className="py-2.5 pl-3 font-mono">
                        {repo.gatekeeper_triggered} ({repo.gatekeeper_net_lift})
                      </td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
        </div>
      </section>

      {/* Section 3: Cross-Paradigm & 4 Presets */}
      <CrossParadigmPanel
        summary={s}
        catalogMap={wb.catalogMap}
        packMap={wb.packMap}
        onOpenRule={openRuleInKb}
      />

      {/* Section 4: 57-Rule Validation Matrix */}
      <RuleValidationMatrix rows={s.per_rule} packMap={wb.packMap} onOpenRule={openRuleInKb} />

      {/* Section 5: Isolated EiheiZone Dogfooding Case Study */}
      <section
        id="eval-dogfooding"
        className="overflow-hidden rounded-xl border border-[#d4a72c]/70 bg-white"
      >
        <div className="flex flex-wrap items-center justify-between gap-2 border-b border-[#d4a72c]/50 bg-[#fffdf2] px-5 py-3.5">
          <div>
            <h2 className="flex items-center gap-2 text-[17px] font-semibold text-[#14243a]">
              <GitBranch size={17} className="text-[#9a6700]" />
              实际项目仓库验证（{ei.repo}）
            </h2>
            <p className="mt-0.5 text-xs text-[#6e5210]">
              对真实 FastAPI 多模块仓库执行只读分析以检验工程可用性；结果与公开 240 PR 评测分开统计，不含本机路径与私有凭据。
            </p>
          </div>
          <span className="inline-flex items-center gap-1 rounded-full border border-[#d4a72c] bg-[#fff8c5] px-2.5 py-1 text-xs font-semibold text-[#804d00]">
            <Lock size={12} /> 独立统计 · n = {ei.commits_analyzed} 提交
          </span>
        </div>

        <div className="grid gap-5 p-5 lg:grid-cols-12">
          <div className="space-y-4 lg:col-span-5">
            <dl className="grid grid-cols-2 gap-3 rounded-lg border border-[#eaeef2] bg-[#fbfcfe] p-3.5 text-xs">
              <div>
                <dt className="text-[#59636e]">子目录依赖清单识别</dt>
                <dd className="mt-0.5 font-mono font-bold text-[#14243a]">
                  {ei.zero_config_matched} / {ei.commits_analyzed} ({ei.manifest_path})
                </dd>
              </div>
              <div>
                <dt className="text-[#59636e]">Django/DRF 误启用 / 缺上下文</dt>
                <dd className="mt-0.5 font-mono font-bold text-[#1a7f37]">
                  {ei.django_drf_leaks} / {ei.missing_framework_context}
                </dd>
              </div>
              <div>
                <dt className="text-[#59636e]">解析缓存复用（4 套预设）</dt>
                <dd className="mt-0.5 font-mono font-bold text-[#0969da]">
                  {ei.cache_tier1_hits} / {ei.cache_tier1_total}
                </dd>
              </div>
              <div>
                <dt className="text-[#59636e]">覆盖的工程写法</dt>
                <dd className="mt-0.5 font-mono font-semibold text-[#14243a]">
                  {ei.patterns_verified.sync_routes} 同步路由 · {ei.patterns_verified.generic_response_models} 泛型模型 ·{" "}
                  {ei.patterns_verified.alembic_revisions} 迁移
                </dd>
              </div>
            </dl>

            <div>
              <div className="text-xs font-semibold text-[#14243a]">未覆盖的第三方依赖</div>
              <div className="mt-1.5 flex flex-wrap gap-1.5">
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

            <div className="rounded-lg border border-[#eaeef2] bg-[#f6f8fa] p-3.5">
              <div className="text-xs font-semibold text-[#14243a]">当前静态分析边界（不做单项目特化）</div>
              <ul className="mt-1.5 space-y-1 text-xs leading-relaxed text-[#526478]">
                {ei.known_boundaries.map((b) => (
                  <li key={b}>· {b}</li>
                ))}
              </ul>
            </div>
          </div>

          <div className="space-y-3 lg:col-span-7">
            <div className="text-sm font-semibold text-[#14243a]">典型提交分析结果</div>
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
                    <strong className="text-[13.5px] font-semibold text-[#14243a]">{item.title}</strong>
                  </div>
                  <span className="text-[11.5px] font-medium text-[#0969da]">{item.scores}</span>
                </div>
                <p className="mt-1.5 text-xs leading-relaxed text-[#45576b]">{item.takeaway}</p>
              </div>
            ))}
          </div>
        </div>
      </section>

      {/* Section 6: Scope & Known Limitations */}
      <section id="eval-limitations" className="rounded-xl border border-[#d0d7de] bg-white p-5">
        <h2 className="flex items-center gap-2 text-[15.5px] font-semibold text-[#14243a]">
          <Info size={16} className="text-[#526478]" />
          实验范围与已知局限
        </h2>
        <div className="mt-3 grid gap-3 md:grid-cols-3 text-xs leading-relaxed text-[#526478]">
          <div className="rounded-lg border border-[#eaeef2] bg-[#fbfcfe] p-3.5">
            <div className="font-semibold text-[#14243a]">1. 评测方式与标注边界</div>
            <p className="mt-1">
              480 笔公开 PR 验证以规则基准集、跨仓分布统计、独立未见仓测试以及红线与历史提交人工核验为主，未对全部告警开展多人双盲人工标注，因此不汇报全量精确率与召回率数值。
            </p>
          </div>
          <div className="rounded-lg border border-[#eaeef2] bg-[#fbfcfe] p-3.5">
            <div className="font-semibold text-[#14243a]">2. 低频安全规则的样本稀疏性</div>
            <p className="mt-1">
              部分高危安全反模式（如 CORS 通配叠加凭据、敏感字段直接暴露、安全配置降级）在成熟开源项目中较为罕见，在公开样本中未触发，当前以基准测试全部通过且 0 误报作为阶段验收标准。
            </p>
          </div>
          <div className="rounded-lg border border-[#eaeef2] bg-[#fbfcfe] p-3.5">
            <div className="font-semibold text-[#14243a]">3. 静态分析能力边界</div>
            <p className="mt-1">
              系统基于 Git Diff 与 Python AST 进行只读静态分析，对动态反射、运行时装配或非字面量参数等情形按三态原则保守记为「无法分析」，分析结果用于辅助人工代码审查排序，不构成全局安全证明。
            </p>
          </div>
        </div>
      </section>
    </main>
  );
}
