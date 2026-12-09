"use client";

import {
  ArrowLeftRight,
  ChevronLeft,
  ChevronRight,
  Code2,
  Download,
  FileText,
  FolderGit2,
  GitBranch,
  ListFilter,
  LoaderCircle,
  PanelLeftClose,
  PanelLeftOpen,
  RefreshCw,
  RotateCcw,
} from "lucide-react";
import type { AnalysisMode, Project, Report, SampleDataset } from "@/types/audit";

type Props = {
  mode: AnalysisMode;
  project: Project | null;
  baseRef: string;
  headRef: string;
  report: Report | null;
  dataset: SampleDataset | null;
  activePr: number | null;
  busy: boolean;
  projectBusy: boolean;
  exporting: boolean;
  sidebarCollapsed: boolean;
  onToggleSidebar: () => void;
  onOpenProjectModal: () => void;
  onOpenSampleDrawer: () => void;
  onSwitchToSample: () => void;
  onSwitchBranches: (nextBase: string, nextHead: string) => void;
  onSwapBranches: () => void;
  onRefreshBranches: () => void;
  onForceRefresh: () => void;
  onStepSample: (dir: -1 | 1) => void;
  onExport: (format: "md" | "json") => void;
};

export function TopContextBar({
  mode,
  project,
  baseRef,
  headRef,
  report,
  dataset,
  activePr,
  busy,
  projectBusy,
  exporting,
  sidebarCollapsed,
  onToggleSidebar,
  onOpenProjectModal,
  onOpenSampleDrawer,
  onSwitchToSample,
  onSwitchBranches,
  onSwapBranches,
  onRefreshBranches,
  onForceRefresh,
  onStepSample,
  onExport,
}: Props) {
  const branches = project?.branches ?? [];
  const sampleCount = dataset?.counts.analyzable ?? 0;

  return (
    <header className="sticky top-0 z-30 flex h-13 items-center justify-between gap-3 border-b border-[#d0d7de] bg-[#f6f8fa] px-3.5 text-[13px] text-[#1f2328]">
      {/* Left: Sidebar toggle + Brand + Mode switch */}
      <div className="flex min-w-0 items-center gap-2.5">
        <button
          type="button"
          onClick={onToggleSidebar}
          className="primer-icon-btn"
          title={sidebarCollapsed ? "展开审查导航栏" : "收起审查导航栏"}
        >
          {sidebarCollapsed ? <PanelLeftOpen size={15} /> : <PanelLeftClose size={15} />}
        </button>

        <div className="flex items-center gap-1.5 select-none">
          <span className="flex h-6 w-6 items-center justify-center rounded-md bg-[#1f2328] text-white">
            <Code2 size={14} />
          </span>
          <strong className="text-[15px] font-bold tracking-tight text-[#1f2328]">
            prisk<span className="text-[#0969da]">.</span>
          </strong>
          <span className="rounded bg-[#ddf4ff] px-1.5 py-0.5 font-mono text-[10px] font-semibold text-[#0969da]">
            v2.0
          </span>
        </div>

        <span className="h-4 w-px bg-[#d0d7de]" />

        {/* Mode Segmented Control */}
        <div className="inline-flex rounded-md border border-[#d0d7de] bg-white p-0.5">
          <button
            type="button"
            onClick={() => (project ? onOpenProjectModal() : onOpenProjectModal())}
            className={`inline-flex items-center gap-1.5 rounded px-2.5 py-1 text-xs font-medium transition ${
              mode === "project"
                ? "bg-[#1f2328] text-white shadow-xs"
                : "text-[#59636e] hover:bg-[#f6f8fa] hover:text-[#1f2328]"
            }`}
          >
            <FolderGit2 size={13} /> 本地仓库
          </button>
          <button
            type="button"
            onClick={mode === "sample" ? onOpenSampleDrawer : onSwitchToSample}
            className={`inline-flex items-center gap-1.5 rounded px-2.5 py-1 text-xs font-medium transition ${
              mode === "sample"
                ? "bg-[#1f2328] text-white shadow-xs"
                : "text-[#59636e] hover:bg-[#f6f8fa] hover:text-[#1f2328]"
            }`}
          >
            <ListFilter size={13} /> NetBox 样本 ({sampleCount})
          </button>
        </div>
      </div>

      {/* Center: In-place Context Controls (switch branches or step PRs without leaving workspace) */}
      <div className="flex min-w-0 flex-1 items-center justify-center gap-1.5">
        {mode === "project" && project ? (
          <div className="flex max-w-full items-center gap-1.5 rounded-md border border-[#d0d7de] bg-white px-2 py-1">
            <button
              type="button"
              onClick={onOpenProjectModal}
              className="flex max-w-[140px] items-center gap-1.5 truncate rounded px-1.5 py-0.5 text-xs font-semibold text-[#1f2328] hover:bg-[#f6f8fa]"
              title={`切换本地仓库：${project.path}`}
            >
              <GitBranch size={13} className="shrink-0 text-[#0969da]" />
              <span className="truncate">{project.name}</span>
            </button>
            <span className="text-[#8c959f]">/</span>
            <select
              aria-label="基准分支 base"
              value={baseRef}
              disabled={busy}
              onChange={(e) => onSwitchBranches(e.target.value, headRef)}
              className="max-w-[165px] truncate rounded border border-[#d0d7de] bg-[#f6f8fa] px-2 py-0.5 font-mono text-xs text-[#1f2328] focus:border-[#0969da] focus:outline-none"
            >
              {branches.map((b) => (
                <option key={b.ref} value={b.ref}>
                  base: {b.ref} ({b.short_sha})
                </option>
              ))}
            </select>
            <button
              type="button"
              onClick={onSwapBranches}
              disabled={busy || !baseRef || !headRef || baseRef === headRef}
              className="rounded p-1 text-[#59636e] hover:bg-[#f6f8fa] hover:text-[#1f2328] disabled:opacity-40"
              title="互换 base 与 head 分支方向"
            >
              <ArrowLeftRight size={13} />
            </button>
            <select
              aria-label="目标分支 head"
              value={headRef}
              disabled={busy}
              onChange={(e) => onSwitchBranches(baseRef, e.target.value)}
              className="max-w-[165px] truncate rounded border border-[#d0d7de] bg-[#f6f8fa] px-2 py-0.5 font-mono text-xs text-[#1f2328] focus:border-[#0969da] focus:outline-none"
            >
              {branches.map((b) => (
                <option key={b.ref} value={b.ref}>
                  head: {b.ref} ({b.short_sha})
                </option>
              ))}
            </select>
            <button
              type="button"
              onClick={onRefreshBranches}
              disabled={projectBusy}
              className="rounded p-1 text-[#59636e] hover:bg-[#f6f8fa] hover:text-[#1f2328]"
              title="重新扫描本地仓库分支列表"
            >
              <RefreshCw size={13} className={projectBusy ? "animate-spin" : ""} />
            </button>
          </div>
        ) : mode === "sample" && activePr !== null ? (
          <div className="flex items-center gap-1 rounded-md border border-[#d0d7de] bg-white px-2 py-1">
            <button
              type="button"
              onClick={() => onStepSample(-1)}
              disabled={busy}
              className="rounded p-1 text-[#59636e] hover:bg-[#f6f8fa] hover:text-[#1f2328] disabled:opacity-40"
              title="上一条样本 PR"
            >
              <ChevronLeft size={14} />
            </button>
            <button
              type="button"
              onClick={onOpenSampleDrawer}
              className="flex max-w-[320px] items-center gap-1.5 truncate rounded px-2 py-0.5 text-xs font-medium text-[#1f2328] hover:bg-[#f6f8fa]"
            >
              <span className="font-mono font-semibold text-[#0969da]">#{activePr}</span>
              <span className="truncate text-[#59636e]">{report?.title ?? "加载中..."}</span>
            </button>
            <button
              type="button"
              onClick={() => onStepSample(1)}
              disabled={busy}
              className="rounded p-1 text-[#59636e] hover:bg-[#f6f8fa] hover:text-[#1f2328] disabled:opacity-40"
              title="下一条样本 PR"
            >
              <ChevronRight size={14} />
            </button>
          </div>
        ) : null}
      </div>

      {/* Right: Actions */}
      <div className="flex shrink-0 items-center gap-1.5">
        {mode === "project" && project && (
          <button
            type="button"
            onClick={onForceRefresh}
            disabled={busy}
            className="primer-btn"
            title="丢弃内存缓存并重新执行 Git Diff + AST 全量分析"
          >
            {busy ? <LoaderCircle size={13} className="animate-spin" /> : <RotateCcw size={13} />}
            刷新快照
          </button>
        )}
        <button
          type="button"
          onClick={() => onExport("md")}
          disabled={!report || exporting}
          className="primer-btn"
          title="调用后端统一导出包含 config.snapshot.v2 的 Markdown 审查报告"
        >
          <FileText size={13} /> 导出报告
        </button>
        <button
          type="button"
          onClick={() => onExport("json")}
          disabled={!report || exporting}
          className="primer-icon-btn"
          title="下载 JSON 报告（含完整配置快照与三态记录）"
        >
          <Download size={14} />
        </button>
      </div>
    </header>
  );
}
