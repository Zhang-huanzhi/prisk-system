"use client";

import { useMemo, useState } from "react";
import {
  AlertCircle,
  ArrowLeft,
  ArrowRight,
  ArrowUpRight,
  BookOpen,
  Compass,
  FileText,
  FolderGit2,
  GitPullRequest,
  ListFilter,
  LoaderCircle,
  RotateCcw,
  Search,
} from "lucide-react";
import {
  samplePrStack,
  sampleStackLabel,
  shortRepoName,
  shortSha,
  type SampleStackKind,
} from "@/lib/formatters";
import { buildTypicalCaseGuides, type TypicalCaseTone } from "@/lib/workbench-insights";
import type { Project, RecentProject, Report, SampleDataset, SamplePRItem } from "@/types/audit";
import { GatekeeperPill, RiskPill } from "@/components/shared/Badges";

type Props = {
  path: string;
  setPath: (value: string) => void;
  project: Project | null;
  baseRef: string;
  setBaseRef: (value: string) => void;
  headRef: string;
  setHeadRef: (value: string) => void;
  recentProjects: RecentProject[];
  dataset: SampleDataset | null;
  activeReport?: Report | null;
  busy: boolean;
  error: string;
  onLoadProject: (path: string) => void;
  onAnalyze: () => void;
  onLaunchSample: () => void;
  onBrowseSamples: () => void;
  onChooseSamplePr: (item: SamplePRItem) => void;
  onResumeReview?: () => void;
  onOpenKb?: () => void;
};

function toneBadgeClass(tone: TypicalCaseTone): string {
  if (tone === "danger") return "border-[#ff8182] bg-[#ffebe9] text-[#cf222e]";
  if (tone === "warning") return "border-[#d4a72c] bg-[#fff8c5] text-[#6a4c00]";
  if (tone === "info") return "border-[#54aeff] bg-[#ddf4ff] text-[#0969da]";
  return "border-[#d0d7de] bg-[#f6f8fa] text-[#526478]";
}

function activeReportSummary(report: Report): string {
  if (report.pr_number != null) {
    const repo = shortRepoName(report.repo);
    return repo ? `${repo} #${report.pr_number}` : `PR #${report.pr_number}`;
  }
  if (report.base_ref && report.head_ref) {
    return `${report.base_ref} → ${report.head_ref}`;
  }
  return report.title || "当前审查";
}

export function WelcomeLauncher({
  path,
  setPath,
  project,
  baseRef,
  setBaseRef,
  headRef,
  setHeadRef,
  recentProjects,
  dataset,
  activeReport,
  busy,
  error,
  onLoadProject,
  onAnalyze,
  onLaunchSample,
  onBrowseSamples,
  onChooseSamplePr,
  onResumeReview,
  onOpenKb,
}: Props) {
  const [guideStack, setGuideStack] = useState<"all" | SampleStackKind>("all");
  const branches = project?.branches ?? [];
  const sampleCount = dataset?.counts.analyzable ?? 48;
  const repoEntries = Object.entries(dataset?.counts.repos ?? {});
  const stackCounts = useMemo(() => {
    let drf = 0;
    let fastapi = 0;
    for (const item of dataset?.prs ?? []) {
      if (item.status !== "ok") continue;
      if (samplePrStack(item) === "fastapi") fastapi += 1;
      else drf += 1;
    }
    return { drf, fastapi };
  }, [dataset]);
  const hasBothStacks = stackCounts.drf > 0 && stackCounts.fastapi > 0;
  const highCount = dataset?.counts.levels.high ?? 0;
  const medCount = dataset?.counts.levels.medium ?? 0;
  const lowCount = dataset?.counts.levels.low ?? 0;
  const totalLevels = Math.max(1, highCount + medCount + lowCount);
  const typicalGuides = useMemo(
    () =>
      buildTypicalCaseGuides(
        dataset,
        dataset?.config_snapshot?.thresholds?.high ?? 65,
        guideStack,
      ),
    [dataset, guideStack],
  );

  return (
    <main className="mx-auto w-full max-w-[1440px] space-y-5 px-4 py-5 sm:px-7">
      {/* Unified Page Header (matches RuleKnowledgeBase, EvaluationPage, ScoringModelPage) */}
      <header className="flex flex-wrap items-start justify-between gap-4 border-b border-[#d8dee4] pb-4">
        <div className="max-w-[760px]">
          <div className="mb-1.5 inline-flex items-center gap-1.5 rounded-full border border-[#b6d8fc] bg-[#eef6ff] px-2.5 py-0.5 text-xs font-semibold text-[#0969da]">
            <GitPullRequest size={13} /> 代码审查工作台 · 只读静态分析
          </div>
          <h1 className="text-2xl font-bold tracking-tight text-[#14243a]">开始一次代码变更审查</h1>
          <p className="mt-1 text-sm text-[#526478]">
            连接本地 Python（Django / DRF / FastAPI）仓库对比任意两个分支，或直接打开离线开源 PR 案例体验完整复核流程。
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-2">
          {activeReport && onResumeReview && (
            <button
              type="button"
              onClick={onResumeReview}
              className="inline-flex items-center gap-1.5 rounded-md bg-[#0969da] px-3.5 py-2 text-xs font-semibold text-white hover:bg-[#075ebf]"
            >
              <ArrowLeft size={14} />
              返回当前审查（{activeReportSummary(activeReport)}）
            </button>
          )}
          {onOpenKb && (
            <button
              type="button"
              onClick={onOpenKb}
              className="inline-flex items-center gap-1.5 rounded-md border border-[#d0d7de] bg-white px-3 py-2 text-xs font-semibold text-[#14243a] hover:bg-[#f6f8fa]"
            >
              <BookOpen size={14} /> 浏览规则知识库
            </button>
          )}
        </div>
      </header>

      {error && (
        <div
          role="alert"
          className="flex items-center gap-2 rounded-lg border border-[#ff8182] bg-[#ffebe9] px-4 py-2.5 text-xs font-medium text-[#cf222e]"
        >
          <AlertCircle size={15} />
          <span>{error}</span>
        </div>
      )}

      {/* Top Two Peer Entry Cards with Matching Primer Headers */}
      <div className="grid gap-5 lg:grid-cols-12">
        {/* Card 01: Local Git Repository */}
        <section className="flex flex-col overflow-hidden rounded-xl border border-[#d0d7de] bg-white lg:col-span-7">
          <div className="flex items-center justify-between gap-2 border-b border-[#d0d7de] bg-[#f6f8fa] px-5 py-3">
            <div className="flex items-center gap-2.5">
              <span className="inline-flex h-5 w-5 shrink-0 items-center justify-center rounded-md bg-[#0969da] font-mono text-[11px] font-bold text-white">
                01
              </span>
              <FolderGit2 size={16} className="text-[#0969da]" />
              <h2 className="text-[15px] font-semibold text-[#14243a]">审查本地 Git 仓库</h2>
            </div>
            <span className="text-xs text-[#59636e]">不切换分支 · 不修改工作区</span>
          </div>

          <div className="flex flex-1 flex-col justify-between gap-4 p-5">
            <form
              onSubmit={(e) => {
                e.preventDefault();
                if (path.trim()) onLoadProject(path.trim());
              }}
              className="space-y-3"
            >
              <div className="flex gap-2">
                <input
                  value={path}
                  onChange={(e) => setPath(e.target.value)}
                  placeholder="例如 D:\work\my-python-backend"
                  aria-label="本地 Git 仓库路径"
                  className="min-w-0 flex-1 rounded-md border border-[#d0d7de] bg-white px-3 py-2 font-mono text-[13px] text-[#1f2328] focus:border-[#0969da] focus:ring-2 focus:ring-[#0969da]/20 focus:outline-none"
                />
                <button
                  type="submit"
                  disabled={busy || !path.trim()}
                  className="primer-btn-primary shrink-0"
                >
                  {busy ? <LoaderCircle size={14} className="animate-spin" /> : <Search size={14} />}
                  加载仓库
                </button>
              </div>

              {recentProjects.length > 0 && (
                <div className="flex flex-wrap items-center gap-1.5 text-xs">
                  <span className="text-[#59636e]">最近打开：</span>
                  {recentProjects.map((recent) => (
                    <button
                      key={recent.path}
                      type="button"
                      onClick={() => {
                        setPath(recent.path);
                        onLoadProject(recent.path);
                      }}
                      className="inline-flex max-w-full items-center gap-1.5 rounded-md border border-[#d0d7de] bg-[#f6f8fa] px-2.5 py-1 text-xs text-[#1f2328] hover:border-[#0969da] hover:bg-[#ddf4ff]/40"
                    >
                      <RotateCcw size={12} className="shrink-0 text-[#59636e]" />
                      <strong className="font-medium">{recent.name}</strong>
                      <code className="max-w-[180px] truncate text-[11px] text-[#59636e]">
                        {recent.path}
                      </code>
                    </button>
                  ))}
                </div>
              )}
            </form>

            {project ? (
              <div className="rounded-lg border border-[#d0d7de] bg-[#fbfcfe] p-4">
                <div className="flex items-center justify-between gap-2">
                  <div className="min-w-0">
                    <strong className="block truncate text-sm font-semibold text-[#14243a]">
                      {project.name}
                    </strong>
                    <small className="block truncate font-mono text-[11px] text-[#59636e]">
                      {project.branches.length} 个分支 · HEAD {shortSha(project.current_head)}
                    </small>
                  </div>
                </div>

                <div className="mt-3 grid grid-cols-1 gap-2.5 sm:grid-cols-[1fr_auto_1fr] sm:items-end">
                  <label className="block text-xs font-medium text-[#59636e]">
                    基准分支 (base)
                    <select
                      value={baseRef}
                      onChange={(e) => setBaseRef(e.target.value)}
                      className="mt-1 w-full rounded-md border border-[#d0d7de] bg-white px-2.5 py-1.5 font-mono text-xs text-[#1f2328]"
                    >
                      {branches.map((b) => (
                        <option key={b.ref} value={b.ref}>
                          {b.ref} ({b.short_sha})
                        </option>
                      ))}
                    </select>
                  </label>
                  <span className="hidden pb-2 text-[#59636e] sm:inline">
                    <ArrowRight size={15} />
                  </span>
                  <label className="block text-xs font-medium text-[#59636e]">
                    目标分支 (head)
                    <select
                      value={headRef}
                      onChange={(e) => setHeadRef(e.target.value)}
                      className="mt-1 w-full rounded-md border border-[#d0d7de] bg-white px-2.5 py-1.5 font-mono text-xs text-[#1f2328]"
                    >
                      {branches.map((b) => (
                        <option key={b.ref} value={b.ref}>
                          {b.ref} ({b.short_sha})
                        </option>
                      ))}
                    </select>
                  </label>
                </div>

                <div className="mt-4 flex items-center justify-between gap-3">
                  <small className="text-[11px] text-[#59636e]">
                    自动根据依赖清单激活 Django / DRF 或 FastAPI 规则包
                  </small>
                  <button
                    type="button"
                    onClick={onAnalyze}
                    disabled={busy || !baseRef || !headRef || baseRef === headRef}
                    className="primer-btn-primary"
                  >
                    {busy ? (
                      <LoaderCircle size={14} className="animate-spin" />
                    ) : (
                      <GitPullRequest size={14} />
                    )}
                    开始审查
                  </button>
                </div>
              </div>
            ) : (
              <ol className="grid gap-2.5 rounded-lg border border-dashed border-[#d0d7de] bg-[#fbfcfe] p-3.5 text-xs text-[#526478] sm:grid-cols-3">
                <li className="flex items-start gap-2">
                  <span className="mt-0.5 inline-flex h-4 w-4 shrink-0 items-center justify-center rounded-full bg-[#eaeef2] font-mono text-[10px] font-bold text-[#14243a]">
                    1
                  </span>
                  <span>输入本地 Git 仓库路径并加载分支</span>
                </li>
                <li className="flex items-start gap-2">
                  <span className="mt-0.5 inline-flex h-4 w-4 shrink-0 items-center justify-center rounded-full bg-[#eaeef2] font-mono text-[10px] font-bold text-[#14243a]">
                    2
                  </span>
                  <span>自动探测 Django / DRF 或 FastAPI 技术栈</span>
                </li>
                <li className="flex items-start gap-2">
                  <span className="mt-0.5 inline-flex h-4 w-4 shrink-0 items-center justify-center rounded-full bg-[#eaeef2] font-mono text-[10px] font-bold text-[#14243a]">
                    3
                  </span>
                  <span>按红线与风险优先级定位代码行</span>
                </li>
              </ol>
            )}
          </div>
        </section>

        {/* Card 02: Built-in Offline Open-Source PR Samples */}
        <section className="flex flex-col overflow-hidden rounded-xl border border-[#d0d7de] bg-white lg:col-span-5">
          <div className="flex items-center justify-between gap-2 border-b border-[#d0d7de] bg-[#f6f8fa] px-5 py-3">
            <div className="flex items-center gap-2.5">
              <span className="inline-flex h-5 w-5 shrink-0 items-center justify-center rounded-md bg-[#1a7f37] font-mono text-[11px] font-bold text-white">
                02
              </span>
              <FileText size={16} className="text-[#1a7f37]" />
              <h2 className="text-[15px] font-semibold text-[#14243a]">离线开源 PR 案例</h2>
            </div>
            <span className="font-mono text-xs text-[#59636e]">{sampleCount} 条开箱即用</span>
          </div>

          <div className="flex flex-1 flex-col justify-between gap-4 p-5">
            <div className="space-y-3.5">
              <p className="m-0 text-xs leading-relaxed text-[#526478]">
                {hasBothStacks
                  ? `内置 Django / DRF（${stackCounts.drf} 条）与 FastAPI（${stackCounts.fastapi} 条）真实开源 PR 快照，免克隆即可体验多栈探测、行级定位与策略实时重算。`
                  : "内置多仓库真实历史 PR 差异快照，无需配置本地仓库即可体验代码行级定位、策略切换与评分实时重算。"}
              </p>

              {repoEntries.length > 0 && (
                <div className="flex flex-wrap items-center gap-1.5 text-[11.5px]">
                  {repoEntries.map(([repoName, count]) => (
                    <span
                      key={repoName}
                      className="rounded-md border border-[#d8dee4] bg-[#f6f8fa] px-2 py-0.5 font-mono text-[#45576b]"
                    >
                      {shortRepoName(repoName)} · {count}
                    </span>
                  ))}
                </div>
              )}

              {dataset && (
                <div className="space-y-1.5 rounded-lg border border-[#eaeef2] bg-[#fbfcfe] p-3">
                  <div className="flex items-center justify-between text-xs">
                    <span className="font-medium text-[#14243a]">内置样本风险分布</span>
                    <span className="font-mono text-[11px] text-[#59636e]">
                      优先 <strong className="text-[#cf222e]">{highCount}</strong> · 建议{" "}
                      <strong className="text-[#9a6700]">{medCount}</strong> · 常规{" "}
                      <strong className="text-[#1a7f37]">{lowCount}</strong>
                    </span>
                  </div>
                  <div className="flex h-2 w-full overflow-hidden rounded-full bg-[#eaeef2]">
                    <div
                      className="h-full bg-[#cf222e]"
                      style={{ width: `${(highCount / totalLevels) * 100}%` }}
                      title={`优先复核 ${highCount}`}
                    />
                    <div
                      className="h-full bg-[#d4a72c]"
                      style={{ width: `${(medCount / totalLevels) * 100}%` }}
                      title={`建议复核 ${medCount}`}
                    />
                    <div
                      className="h-full bg-[#2da44e]"
                      style={{ width: `${(lowCount / totalLevels) * 100}%` }}
                      title={`常规 PR ${lowCount}`}
                    />
                  </div>
                </div>
              )}
            </div>

            <div className="flex flex-wrap items-center gap-2">
              <button
                type="button"
                onClick={onLaunchSample}
                disabled={busy}
                className="primer-btn-primary flex-1 justify-center py-2"
              >
                <GitPullRequest size={14} /> 打开默认示例
              </button>
              <button
                type="button"
                onClick={onBrowseSamples}
                disabled={busy}
                className="primer-btn flex-1 justify-center py-2"
              >
                <ListFilter size={14} /> 浏览全部 {sampleCount} 条
              </button>
            </div>
          </div>
        </section>
      </div>

      {/* Bottom Curated Typical Showcase Cases */}
      {typicalGuides.length > 0 && (
        <section className="overflow-hidden rounded-xl border border-[#d0d7de] bg-white">
          <div className="flex flex-wrap items-center justify-between gap-2 border-b border-[#d0d7de] bg-[#f6f8fa] px-5 py-3">
            <div className="flex flex-wrap items-center gap-2.5">
              <div className="flex items-center gap-2">
                <Compass size={16} className="text-[#0969da]" />
                <h2 className="text-sm font-semibold text-[#14243a]">典型演示案例速览</h2>
              </div>
              {hasBothStacks ? (
                <div className="inline-flex items-center gap-0.5 rounded-md border border-[#d0d7de] bg-white p-0.5 text-[11px]">
                  {(
                    [
                      ["all", "双栈精选"],
                      ["drf", "Django / DRF"],
                      ["fastapi", "FastAPI"],
                    ] as const
                  ).map(([key, label]) => (
                    <button
                      key={key}
                      type="button"
                      onClick={() => setGuideStack(key)}
                      className={`rounded px-2 py-0.5 font-medium transition ${
                        guideStack === key
                          ? "bg-[#ddf4ff] font-semibold text-[#0969da]"
                          : "text-[#59636e] hover:text-[#1f2328]"
                      }`}
                    >
                      {label}
                    </button>
                  ))}
                </div>
              ) : (
                <span className="hidden text-xs text-[#59636e] sm:inline">
                  · 一键对照高危迁移、红线抬升、鉴权降级与常规基线
                </span>
              )}
            </div>
            <button
              type="button"
              onClick={onBrowseSamples}
              disabled={busy}
              className="text-xs font-semibold text-[#0969da] hover:underline"
            >
              查看全部 {sampleCount} 条样本 →
            </button>
          </div>

          <div className="grid gap-3 p-4 sm:grid-cols-2 lg:grid-cols-4">
            {typicalGuides.map((guide) => (
              <button
                key={`${guide.stack}-${guide.id}-${guide.item.pr_number}`}
                type="button"
                disabled={busy}
                onClick={() => onChooseSamplePr(guide.item)}
                className="group flex flex-col justify-between rounded-lg border border-[#d8dee4] bg-[#fbfcfe] p-3.5 text-left transition hover:border-[#0969da] hover:bg-white hover:shadow-xs"
              >
                <div>
                  <div className="flex items-center justify-between gap-2">
                    <span
                      className={`shrink-0 rounded-full border px-2 py-0.5 text-[10.5px] font-semibold whitespace-nowrap ${toneBadgeClass(guide.tone)}`}
                    >
                      {guide.badge}
                    </span>
                    <span className="truncate font-mono text-[11px] font-semibold text-[#59636e]">
                      {guide.repoLabel} #{guide.item.pr_number}
                    </span>
                  </div>
                  <strong className="mt-2.5 block text-[13px] font-semibold text-[#14243a] group-hover:text-[#0969da]">
                    {guide.shortTitle}
                  </strong>
                  <p className="mt-1 line-clamp-2 text-xs leading-relaxed text-[#59636e]">
                    {guide.highlight}
                  </p>
                </div>

                <div className="mt-3 flex items-center justify-between gap-2 border-t border-[#eaeef2] pt-2.5">
                  <div className="flex flex-wrap items-center gap-1.5">
                    <RiskPill level={guide.item.risk_level} score={guide.item.score} />
                    {hasBothStacks && (
                      <span
                        className={`rounded px-1.5 py-0.5 text-[10px] font-semibold ${
                          guide.stack === "fastapi"
                            ? "bg-[#dafbe1] text-[#116329]"
                            : "bg-[#eef6ff] text-[#0969da]"
                        }`}
                      >
                        {sampleStackLabel(guide.stack)}
                      </span>
                    )}
                    {guide.item.gatekeeper_lift && <GatekeeperPill compact />}
                  </div>
                  <ArrowUpRight
                    size={14}
                    className="shrink-0 text-[#8c959f] transition group-hover:text-[#0969da]"
                  />
                </div>
              </button>
            ))}
          </div>
        </section>
      )}
    </main>
  );
}
