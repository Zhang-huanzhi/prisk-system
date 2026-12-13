"use client";

import {
  AlertCircle,
  ArrowRight,
  Code2,
  FileText,
  FolderGit2,
  GitPullRequest,
  ListFilter,
  LoaderCircle,
  RotateCcw,
  Search,
} from "lucide-react";
import { shortSha } from "@/lib/formatters";
import type { Project, RecentProject, SampleDataset } from "@/types/audit";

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
};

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
}: Props) {
  const branches = project?.branches ?? [];
  const sampleCount = dataset?.counts.analyzable ?? 36;
  const repoEntries = Object.entries(dataset?.counts.repos ?? {});
  const highCount = dataset?.counts.levels.high ?? 0;
  const medCount = dataset?.counts.levels.medium ?? 0;
  const lowCount = dataset?.counts.levels.low ?? 0;

  return (
    <div className="min-h-screen bg-[#f6f8fa] text-[#1f2328]">
      <header className="flex h-14 items-center justify-between border-b border-[#d0d7de] bg-white px-6">
        <div className="flex items-center gap-2">
          <span className="flex h-7 w-7 items-center justify-center rounded-md bg-[#1f2328] text-white">
            <Code2 size={16} />
          </span>
          <strong className="text-base font-bold tracking-tight">
            prisk<span className="text-[#0969da]">.</span>
          </strong>
          <span className="rounded bg-[#ddf4ff] px-1.5 py-0.5 font-mono text-[11px] font-semibold text-[#0969da]">
            v2.0
          </span>
          <span className="ml-2 text-xs text-[#59636e]">本地 Git 分支结构化变更审计与风险复核工作台</span>
        </div>
        <span className="text-xs text-[#59636e]">
          {dataset?.rules.length ?? 36} 条活跃规则 · 4 套 DRF 场景预设 · FastAPI
        </span>
      </header>

      <main className="mx-auto max-w-5xl px-6 py-10">
        <div className="mb-8">
          <h1 className="text-2xl font-semibold tracking-tight text-[#1f2328]">开始一次代码变更复核</h1>
          <p className="mt-1.5 text-sm text-[#59636e]">
            只读解析本地 Git 三点 Diff 与 Python AST，结合三态规则引擎与 Gatekeeper 一票抬升，输出可复现的配置快照审查报告。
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
                  <h2 className="text-base font-semibold text-[#1f2328]">多仓精选 DRF 体验样本</h2>
                  <p className="text-xs text-[#59636e]">离线内置 {sampleCount} 条跨仓真实 PR，开箱即用</p>
                </div>
              </div>

              <p className="text-[13px] leading-relaxed text-[#59636e]">
                覆盖 NetBox、DefectDojo 与 InvenTree 三个开源 DRF 仓库的迁移、鉴权、Serializer、路由与低危对照 PR，完整预录 {dataset?.rules.length ?? 36} 条活跃规则三态终态与零配置基类解析诊断，支持实时切换 4 套 DRF 场景预设。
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
                <GitPullRequest size={14} /> 立即体验代表性高危 PR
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
      </main>
    </div>
  );
}
