"use client";

import { useMemo } from "react";
import {
  AlertCircle,
  ArrowRight,
  ArrowUpRight,
  Compass,
  FileText,
  FolderGit2,
  GitPullRequest,
  ListFilter,
  LoaderCircle,
  RotateCcw,
  Search,
} from "lucide-react";
import { shortSha } from "@/lib/formatters";
import { buildTypicalCaseGuides, type TypicalCaseTone } from "@/lib/workbench-insights";
import type { Project, RecentProject, SampleDataset, SamplePRItem } from "@/types/audit";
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
  busy: boolean;
  error: string;
  onLoadProject: (path: string) => void;
  onAnalyze: () => void;
  onLaunchSample: () => void;
  onBrowseSamples: () => void;
  onChooseSamplePr: (item: SamplePRItem) => void;
};

function toneBadgeClass(tone: TypicalCaseTone): string {
  if (tone === "danger") return "border-[#ff8182] bg-[#ffebe9] text-[#cf222e]";
  if (tone === "warning") return "border-[#d4a72c] bg-[#fff8c5] text-[#6a4c00]";
  if (tone === "info") return "border-[#54aeff] bg-[#ddf4ff] text-[#0969da]";
  return "border-[#d0d7de] bg-[#f6f8fa] text-[#526478]";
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
  busy,
  error,
  onLoadProject,
  onAnalyze,
  onLaunchSample,
  onBrowseSamples,
  onChooseSamplePr,
}: Props) {
  const branches = project?.branches ?? [];
  const sampleCount = dataset?.counts.analyzable ?? "—";
  const repoEntries = Object.entries(dataset?.counts.repos ?? {});
  const highCount = dataset?.counts.levels.high ?? 0;
  const medCount = dataset?.counts.levels.medium ?? 0;
  const lowCount = dataset?.counts.levels.low ?? 0;
  const typicalGuides = useMemo(
    () =>
      buildTypicalCaseGuides(
        dataset,
        dataset?.config_snapshot?.thresholds?.high ?? 65,
      ),
    [dataset],
  );

  return (
    <div className="mx-auto w-full max-w-5xl px-6 py-8">
      <div className="mb-6">
        <h1 className="text-2xl font-semibold tracking-tight text-[#1f2328]">开始一次代码变更审查</h1>
        <p className="mt-1.5 text-sm text-[#59636e]">
          选择两个分支，或直接打开一个开源 PR。审查只读取已提交的代码，不切换分支。
        </p>
      </div>

        {error && (
          <div className="mb-5 flex items-center gap-2 rounded-md border border-[#ff8182] bg-[#ffebe9] px-4 py-2.5 text-sm text-[#cf222e]">
            <AlertCircle size={16} />
            <span>{error}</span>
          </div>
        )}

        <div className="grid gap-5 lg:grid-cols-[1.35fr_1fr]">
          {/* Left Card: Local Git Repository */}
          <section className="rounded-lg border border-[#d0d7de] bg-white p-5 shadow-2xs">
            <div className="mb-4 flex items-center gap-2.5">
              <span className="flex h-9 w-9 items-center justify-center rounded-md bg-[#ddf4ff] text-[#0969da]">
                <FolderGit2 size={18} />
              </span>
              <div>
                <h2 className="text-base font-semibold text-[#1f2328]">审查本地 Git 仓库</h2>
                <p className="text-xs text-[#59636e]">输入本地仓库绝对路径，无需切分支，不影响未提交工作区</p>
              </div>
            </div>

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
                  placeholder="例如 D:\work\my-django-project"
                  className="flex-1 rounded-md border border-[#d0d7de] bg-white px-3 py-2 font-mono text-[13px] text-[#1f2328] focus:border-[#0969da] focus:ring-2 focus:ring-[#0969da]/20 focus:outline-none"
                />
                <button
                  type="submit"
                  disabled={busy || !path.trim()}
                  className="primer-btn-primary"
                >
                  {busy ? <LoaderCircle size={14} className="animate-spin" /> : <Search size={14} />}
                  加载仓库
                </button>
              </div>

              {recentProjects.length > 0 && (
                <div className="pt-1">
                  <span className="mb-1.5 block text-xs font-medium text-[#59636e]">最近打开的项目</span>
                  <div className="flex flex-wrap gap-1.5">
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
                        <code className="max-w-[180px] truncate text-[11px] text-[#59636e]">{recent.path}</code>
                      </button>
                    ))}
                  </div>
                </div>
              )}
            </form>

            {project && (
              <div className="mt-5 rounded-md border border-[#d0d7de] bg-[#f6f8fa] p-4">
                <div className="flex items-center justify-between gap-2">
                  <div className="min-w-0">
                    <strong className="block truncate text-sm font-semibold text-[#1f2328]">{project.name}</strong>
                    <small className="block truncate font-mono text-[11px] text-[#59636e]">
                      {project.branches.length} 分支 · HEAD {shortSha(project.current_head)}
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
                  <small className="text-[11px] text-[#59636e]">进入工作台后可在顶栏随时原地切换分支</small>
                  <button
                    type="button"
                    onClick={onAnalyze}
                    disabled={busy || !baseRef || !headRef || baseRef === headRef}
                    className="primer-btn-primary"
                  >
                    {busy ? <LoaderCircle size={14} className="animate-spin" /> : <GitPullRequest size={14} />}
                    开始审查
                  </button>
                </div>
              </div>
            )}
          </section>

          {/* Right Card: Built-in Multi-Repo Curated DRF Real PR Samples */}
          <section className="flex flex-col justify-between rounded-lg border border-[#d0d7de] bg-white p-5 shadow-2xs">
            <div>
              <div className="mb-4 flex items-center gap-2.5">
                <span className="flex h-9 w-9 items-center justify-center rounded-md bg-[#dafbe1] text-[#1a7f37]">
                  <FileText size={18} />
                </span>
                <div>
                  <h2 className="text-base font-semibold text-[#1f2328]">开源 PR 案例</h2>
                  <p className="text-xs text-[#59636e]">离线内置 {sampleCount} 条跨仓真实 PR，开箱即用</p>
                </div>
              </div>

              <p className="text-[13px] leading-relaxed text-[#59636e]">
                从数据库迁移、鉴权和接口变更等案例入手，对照代码查看命中依据。切换审查策略可以比较同一次变更的得分。
              </p>

              {repoEntries.length > 0 && (
                <div className="mt-3 flex flex-wrap gap-1.5">
                  {repoEntries.map(([repoName, count]) => (
                    <span
                      key={repoName}
                      className="rounded-full border border-[#d0d7de] bg-[#f6f8fa] px-2 py-0.5 font-mono text-[11px] text-[#59636e]"
                    >
                      {repoName.split("/").pop()} · {count}
                    </span>
                  ))}
                </div>
              )}

              {dataset && (
                <div className="mt-4 grid grid-cols-3 gap-2 text-center">
                  <div className="rounded-md border border-[#ff8182]/60 bg-[#ffebe9]/50 p-2.5">
                    <strong className="block text-lg font-bold text-[#cf222e]">{highCount}</strong>
                    <span className="text-[11px] text-[#59636e]">优先复核</span>
                  </div>
                  <div className="rounded-md border border-[#d4a72c]/60 bg-[#fff8c5]/50 p-2.5">
                    <strong className="block text-lg font-bold text-[#9a6700]">{medCount}</strong>
                    <span className="text-[11px] text-[#59636e]">建议复核</span>
                  </div>
                  <div className="rounded-md border border-[#4ac26b]/60 bg-[#dafbe1]/50 p-2.5">
                    <strong className="block text-lg font-bold text-[#1a7f37]">{lowCount}</strong>
                    <span className="text-[11px] text-[#59636e]">常规 PR</span>
                  </div>
                </div>
              )}
            </div>

            <div className="mt-6 flex flex-col gap-2">
              <button
                type="button"
                onClick={onLaunchSample}
                disabled={busy}
                className="primer-btn-primary w-full justify-center py-2"
              >
                <GitPullRequest size={14} /> 打开示例报告
              </button>
              <button
                type="button"
                onClick={onBrowseSamples}
                disabled={busy}
                className="primer-btn w-full justify-center py-2"
              >
                <ListFilter size={14} /> 浏览全部 {sampleCount} 条样本列表
              </button>
            </div>
          </section>
        </div>

        {/* Curated Typical Showcase Cases Guide */}
        {typicalGuides.length > 0 && (
          <section className="mt-6 rounded-lg border border-[#d0d7de] bg-white p-5 shadow-2xs">
            <div className="mb-3.5 flex flex-wrap items-center justify-between gap-2">
              <div className="flex items-center gap-2">
                <Compass size={16} className="text-[#0969da]" />
                <div>
                  <h2 className="text-sm font-semibold text-[#1f2328]">典型演示案例导览</h2>
                  <p className="text-xs text-[#59636e]">
                    精选 4 类跨仓真实 DRF 场景，一键对照高危迁移、红线抬升、鉴权降级与常规未覆盖边界
                  </p>
                </div>
              </div>
              <button
                type="button"
                onClick={onBrowseSamples}
                disabled={busy}
                className="text-xs font-medium text-[#0969da] hover:underline"
              >
                查看全部 {sampleCount} 条样本 →
              </button>
            </div>

            <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
              {typicalGuides.map((guide) => (
                <button
                  key={guide.id}
                  type="button"
                  disabled={busy}
                  onClick={() => onChooseSamplePr(guide.item)}
                  className="group flex flex-col justify-between rounded-lg border border-[#d0d7de] bg-[#fbfcfe] p-3.5 text-left transition hover:border-[#0969da] hover:bg-white hover:shadow-xs"
                >
                  <div>
                    <div className="flex flex-wrap items-center justify-between gap-1.5">
                      <span
                        className={`rounded-full border px-2 py-0.5 text-[10.5px] font-semibold ${toneBadgeClass(guide.tone)}`}
                      >
                        {guide.badge}
                      </span>
                      <span className="font-mono text-[11px] font-semibold text-[#59636e]">
                        {guide.repoLabel} #{guide.item.pr_number}
                      </span>
                    </div>
                    <strong className="mt-2 block text-[13px] font-semibold text-[#1f2328] group-hover:text-[#0969da]">
                      {guide.shortTitle}
                    </strong>
                    <p className="mt-1 text-[11.5px] leading-relaxed text-[#59636e]">
                      {guide.highlight}
                    </p>
                  </div>

                  <div className="mt-3 flex items-center justify-between gap-2 border-t border-[#eaeef2] pt-2.5">
                    <div className="flex flex-wrap items-center gap-1.5">
                      <RiskPill level={guide.item.risk_level} score={guide.item.score} />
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
    </div>
  );
}
