"use client";

import { useState } from "react";
import { FileCode2, Folder, FolderOpen, Search, X } from "lucide-react";
import type { FileTreeNode } from "@/lib/file-tree";

export type FileFilterMode = "all" | "risky" | "business" | "unviewed";

type Props = {
  treeNodes: FileTreeNode[];
  filteredCount: number;
  totalCount: number;
  riskyCount: number;
  fileSearch: string;
  setFileSearch: (value: string) => void;
  fileFilter: FileFilterMode;
  setFileFilter: (mode: FileFilterMode) => void;
  selectedPath: string;
  viewedFiles: Record<string, boolean>;
  onSelectFile: (path: string) => void;
};

export function FileTreePanel({
  treeNodes,
  filteredCount,
  totalCount,
  riskyCount,
  fileSearch,
  setFileSearch,
  fileFilter,
  setFileFilter,
  selectedPath,
  viewedFiles,
  onSelectFile,
}: Props) {
  const [collapsedDirs, setCollapsedDirs] = useState<Record<string, boolean>>({});

  const renderNodes = (nodes: FileTreeNode[]) =>
    nodes.map((node) => {
      if (node.kind === "dir") {
        const isCollapsed = Boolean(collapsedDirs[node.fullPath]);
        return (
          <div key={node.fullPath}>
            <button
              type="button"
              onClick={() => setCollapsedDirs((prev) => ({ ...prev, [node.fullPath]: !prev[node.fullPath] }))}
              className="flex w-full items-center gap-1.5 rounded px-2 py-1 text-left text-xs font-medium text-[#1f2328] hover:bg-[#eaeef2]"
            >
              {isCollapsed ? (
                <Folder size={14} className="shrink-0 text-[#54aeff]" />
              ) : (
                <FolderOpen size={14} className="shrink-0 text-[#54aeff]" />
              )}
              <span className="truncate">{node.name}</span>
              <span className="ml-auto flex shrink-0 items-center gap-1">
                {node.findingCount > 0 && (
                  <span className="rounded-full bg-[#ffebe9] px-1.5 text-[10px] font-semibold text-[#cf222e]">
                    {node.findingCount}
                  </span>
                )}
                <small className="text-[10px] text-[#59636e]">({node.fileCount})</small>
              </span>
            </button>
            {!isCollapsed && <div className="pl-3">{renderNodes(node.children)}</div>}
          </div>
        );
      }

      const f = node.file;
      const filePath = node.fullPath;
      const isSelected = selectedPath === filePath;
      const isViewed = Boolean(viewedFiles[filePath]);
      return (
        <button
          key={filePath}
          type="button"
          onClick={() => onSelectFile(filePath)}
          title={filePath}
          className={`flex w-full items-center gap-1.5 rounded px-2 py-1 text-left text-xs transition ${
            isSelected
              ? "bg-[#ddf4ff] font-semibold text-[#0969da]"
              : "text-[#1f2328] hover:bg-[#f6f8fa]"
          }`}
        >
          <FileCode2 size={13} className="shrink-0 text-[#59636e]" />
          <span className="min-w-0 flex-1 truncate">{node.name}</span>
          {node.findingCount > 0 && (
            <span
              className="shrink-0 rounded-full bg-[#cf222e] px-1.5 text-[10px] font-semibold text-white"
              title={`${node.findingCount} 条风险证据`}
            >
              {node.findingCount}
            </span>
          )}
          {isViewed ? (
            <span className="shrink-0 font-bold text-[#1a7f37]" title="已审阅">
              ✓
            </span>
          ) : (
            <span className="shrink-0 font-mono text-[10px] text-[#59636e]">
              <span className="text-[#1a7f37]">+{f.additions}</span>{" "}
              <span className="text-[#cf222e]">−{f.deletions}</span>
            </span>
          )}
        </button>
      );
    });

  return (
    <aside className="flex max-h-[280px] w-full shrink-0 flex-col overflow-hidden rounded-lg border border-[#d0d7de] bg-white lg:h-full lg:max-h-none lg:w-[272px]">
      <div className="flex items-center justify-between border-b border-[#d0d7de] bg-[#f6f8fa] px-3 py-2.5">
        <strong className="text-xs font-semibold text-[#1f2328]">变更文件树</strong>
        <small className="text-[11px] text-[#59636e]">
          {filteredCount} / {totalCount}
        </small>
      </div>

      <div className="space-y-2 border-b border-[#d0d7de] p-2.5">
        <div className="flex items-center gap-1.5 rounded-md border border-[#d0d7de] bg-white px-2 py-1">
          <Search size={13} className="text-[#59636e]" />
          <input
            value={fileSearch}
            onChange={(e) => setFileSearch(e.target.value)}
            placeholder="按路径过滤..."
            className="w-full text-xs text-[#1f2328] focus:outline-none"
          />
          {fileSearch && (
            <button type="button" onClick={() => setFileSearch("")} className="text-[#59636e]">
              <X size={12} />
            </button>
          )}
        </div>

        <div className="flex flex-wrap gap-1">
          {(
            [
              { id: "all", label: "全部" },
              { id: "risky", label: `有风险 (${riskyCount})` },
              { id: "business", label: "业务" },
              { id: "unviewed", label: "未审阅" },
            ] as const
          ).map((chip) => (
            <button
              key={chip.id}
              type="button"
              onClick={() => setFileFilter(chip.id)}
              className={`rounded-full border px-2 py-0.5 text-[11px] font-medium transition ${
                fileFilter === chip.id
                  ? "border-[#0969da] bg-[#ddf4ff] text-[#0969da]"
                  : "border-[#d0d7de] bg-[#f6f8fa] text-[#59636e] hover:text-[#1f2328]"
              }`}
            >
              {chip.label}
            </button>
          ))}
        </div>
      </div>

      <div className="flex-1 overflow-y-auto p-1.5">
        {treeNodes.length > 0 ? (
          renderNodes(treeNodes)
        ) : (
          <div className="p-6 text-center text-xs text-[#59636e]">无匹配变更文件</div>
        )}
      </div>
    </aside>
  );
}
