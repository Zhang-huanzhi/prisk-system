"use client";

import { useEffect } from "react";
import { FolderGit2, LoaderCircle, RotateCcw, Search, X } from "lucide-react";
import type { RecentProject } from "@/types/audit";

type Props = {
  open: boolean;
  path: string;
  setPath: (value: string) => void;
  recentProjects: RecentProject[];
  busy: boolean;
  onClose: () => void;
  onLoadAndAnalyze: (path: string) => void;
};

export function ProjectSwitchModal({
  open,
  path,
  setPath,
  recentProjects,
  busy,
  onClose,
  onLoadAndAnalyze,
}: Props) {
  useEffect(() => {
    if (!open) return;
    const onKeyDown = (event: KeyboardEvent) => {
      if (event.key === "Escape") onClose();
    };
    document.addEventListener("keydown", onKeyDown);
    return () => document.removeEventListener("keydown", onKeyDown);
  }, [open, onClose]);

  if (!open) return null;

  return (
    <div
      className="fixed inset-0 z-50 flex items-start justify-center bg-[#1f2328]/45 px-4 pt-20 backdrop-blur-[1px]"
      role="presentation"
      onMouseDown={(e) => {
        if (e.target === e.currentTarget) onClose();
      }}
    >
      <section
        className="w-full max-w-xl overflow-hidden rounded-lg border border-[#d0d7de] bg-white shadow-xl"
        role="dialog"
        aria-modal="true"
        aria-labelledby="project-modal-title"
      >
        <header className="flex items-center justify-between border-b border-[#d0d7de] bg-[#f6f8fa] px-4 py-3">
          <div className="flex items-center gap-2">
            <FolderGit2 size={16} className="text-[#0969da]" />
            <h2 id="project-modal-title" className="text-sm font-semibold text-[#1f2328]">
              打开或切换本地 Git 仓库
            </h2>
          </div>
          <button type="button" onClick={onClose} className="primer-icon-btn" title="关闭">
            <X size={15} />
          </button>
        </header>

        <div className="p-4">
          <form
            onSubmit={(e) => {
              e.preventDefault();
              if (path.trim()) onLoadAndAnalyze(path.trim());
            }}
            className="flex gap-2"
          >
            <input
              autoFocus
              value={path}
              onChange={(e) => setPath(e.target.value)}
              placeholder="输入本地 Git 工作树根目录绝对路径..."
              className="flex-1 rounded-md border border-[#d0d7de] px-3 py-2 font-mono text-[13px] text-[#1f2328] focus:border-[#0969da] focus:outline-none"
            />
            <button type="submit" disabled={busy || !path.trim()} className="primer-btn-primary">
              {busy ? <LoaderCircle size={14} className="animate-spin" /> : <Search size={14} />}
              加载并分析
            </button>
          </form>

          {recentProjects.length > 0 && (
            <div className="mt-4">
              <span className="mb-2 block text-xs font-medium text-[#59636e]">最近打开的仓库</span>
              <div className="space-y-1.5">
                {recentProjects.map((item) => (
                  <button
                    key={item.path}
                    type="button"
                    disabled={busy}
                    onClick={() => {
                      setPath(item.path);
                      onLoadAndAnalyze(item.path);
                    }}
                    className="flex w-full items-center justify-between gap-2 rounded-md border border-[#d0d7de] bg-[#f6f8fa] px-3 py-2 text-left text-xs hover:border-[#0969da] hover:bg-[#ddf4ff]/35"
                  >
                    <div className="flex min-w-0 items-center gap-2">
                      <RotateCcw size={13} className="shrink-0 text-[#59636e]" />
                      <strong className="shrink-0 text-[#1f2328]">{item.name}</strong>
                      <code className="truncate text-[11px] text-[#59636e]">{item.path}</code>
                    </div>
                  </button>
                ))}
              </div>
            </div>
          )}
        </div>
      </section>
    </div>
  );
}
