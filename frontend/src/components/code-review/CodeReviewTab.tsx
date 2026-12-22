"use client";

import { useMemo, useRef, useState } from "react";
import { ChevronLeft, ChevronRight, MessageSquareCode, ShieldAlert } from "lucide-react";
import { buildFileTree } from "@/lib/file-tree";
import { ruleLabel } from "@/lib/formatters";
import type { Evidence, EvidenceJumpItem, Report, RuleCatalogItem } from "@/types/audit";
import { DiffFileCard, type MatchedEvidencePair } from "./DiffFileCard";
import { FileTreePanel, type FileFilterMode } from "./FileTreePanel";

type Props = {
  report: Report;
  catalogMap: Map<string, RuleCatalogItem>;
  selectedPath: string;
  setSelectedPath: (path: string) => void;
  focusLines: number[];
  locateNonce?: number;
  jumpableEvidence: EvidenceJumpItem[];
  activeEvidenceIdx: number;
  onStepEvidence: (dir: -1 | 1) => void;
  onOpenRuleCard: (ruleId: string, evidence?: Evidence) => void;
};

export function CodeReviewTab({
  report,
  catalogMap,
  selectedPath,
  setSelectedPath,
  focusLines,
  locateNonce = 0,
  jumpableEvidence,
  activeEvidenceIdx,
  onStepEvidence,
  onOpenRuleCard,
}: Props) {
  const [fileSearch, setFileSearch] = useState("");
  const [fileFilter, setFileFilter] = useState<FileFilterMode>("all");
  const [viewMode, setViewMode] = useState<"stream" | "single">("stream");
  const [showInlineComments, setShowInlineComments] = useState(true);
  const [collapsedFiles, setCollapsedFiles] = useState<Record<string, boolean>>({});
  const [viewedFiles, setViewedFiles] = useState<Record<string, boolean>>({});
  const [handledLocateNonce, setHandledLocateNonce] = useState(locateNonce);
  const scrollContainerRef = useRef<HTMLDivElement | null>(null);

  // Map every file path to its matched (finding, evidence) pairs
  const findingsByFile = useMemo(() => {
    const map = new Map<string, MatchedEvidencePair[]>();
    for (const finding of report.findings) {
      for (const ev of finding.evidence ?? []) {
        const matched = report.files.find(
          (f) => f.path === ev.path || f.new_path === ev.path || f.old_path === ev.path,
        );
        const matchedPath = matched?.path ?? matched?.new_path ?? matched?.old_path;
        if (!matchedPath) continue;
        const list = map.get(matchedPath) ?? [];
        list.push({ finding, evidence: ev });
        map.set(matchedPath, list);
      }
    }
    return map;
  }, [report]);

  const findingCountMap = useMemo(() => {
    const m = new Map<string, number>();
    for (const [k, v] of findingsByFile.entries()) m.set(k, v.length);
    return m;
  }, [findingsByFile]);

  const riskyFileCount = useMemo(
    () =>
      report.files.filter((f) => {
        const path = f.path ?? f.new_path ?? f.old_path ?? "";
        return (findingCountMap.get(path) ?? 0) > 0;
      }).length,
    [report.files, findingCountMap],
  );

  const filteredFiles = useMemo(
    () =>
      report.files.filter((f) => {
        const path = f.path ?? f.new_path ?? f.old_path ?? "";
        if (fileSearch && !path.toLowerCase().includes(fileSearch.toLowerCase())) return false;
        if (fileFilter === "risky") return (findingCountMap.get(path) ?? 0) > 0;
        if (fileFilter === "business") return f.role === "business";
        if (fileFilter === "unviewed") return !viewedFiles[path];
        return true;
      }),
    [report.files, fileSearch, fileFilter, findingCountMap, viewedFiles],
  );

  // Auto-uncollapse and clear blocking filters when a cross-tab/sidebar evidence jump fires
  if (locateNonce !== handledLocateNonce) {
    setHandledLocateNonce(locateNonce);
    if (selectedPath) {
      if (collapsedFiles[selectedPath]) {
        setCollapsedFiles((prev) => ({ ...prev, [selectedPath]: false }));
      }
      const targetVisible = filteredFiles.some(
        (f) => (f.path ?? f.new_path ?? f.old_path ?? "") === selectedPath,
      );
      if (!targetVisible) {
        if (fileSearch) setFileSearch("");
        if (fileFilter !== "all") setFileFilter("all");
      }
    }
  }

  const treeNodes = useMemo(
    () => buildFileTree(filteredFiles, findingCountMap),
    [filteredFiles, findingCountMap],
  );

  const viewedCount = Object.values(viewedFiles).filter(Boolean).length;
  const totalCount = report.files.length;
  const currentJump = jumpableEvidence[activeEvidenceIdx];

  const toggleViewed = (path: string) => {
    setViewedFiles((prev) => {
      const next = !prev[path];
      if (next) setCollapsedFiles((c) => ({ ...c, [path]: true }));
      return { ...prev, [path]: next };
    });
  };

  const selectAndScroll = (path: string) => {
    setSelectedPath(path);
    setCollapsedFiles((prev) => ({ ...prev, [path]: false }));
    if (viewMode === "stream") {
      window.setTimeout(() => {
        const target = document.getElementById(`diff-file-${encodeURIComponent(path)}`);
        const container = scrollContainerRef.current;
        if (target && container) {
          const nextTop =
            container.scrollTop +
            (target.getBoundingClientRect().top - container.getBoundingClientRect().top) -
            4;
          container.scrollTo({ top: Math.max(0, nextTop), behavior: "smooth" });
        } else {
          target?.scrollIntoView({ behavior: "smooth", block: "start" });
        }
      }, 30);
    }
  };

  const filesToRender =
    viewMode === "single"
      ? report.files.filter((f) => (f.path ?? f.new_path ?? f.old_path) === selectedPath)
      : filteredFiles;

  return (
    <div className="flex flex-col gap-4 lg:h-[calc(100vh-216px)] lg:min-h-[500px] lg:flex-row lg:items-stretch">
      <FileTreePanel
        treeNodes={treeNodes}
        filteredCount={filteredFiles.length}
        totalCount={totalCount}
        riskyCount={riskyFileCount}
        fileSearch={fileSearch}
        setFileSearch={setFileSearch}
        fileFilter={fileFilter}
        setFileFilter={setFileFilter}
        selectedPath={selectedPath}
        viewedFiles={viewedFiles}
        onSelectFile={selectAndScroll}
      />

      <section
        className="flex min-h-0 min-w-0 flex-1 flex-col gap-3"
        aria-label="代码差异与行内风险审查"
      >
        {/* Top Review Toolbar + Finding Stepper (pinned above independent code scroll area) */}
        <div className="flex shrink-0 flex-wrap items-center justify-between gap-2 rounded-lg border border-[#d0d7de] bg-white px-3.5 py-2.5 text-xs">
          {/* Finding Stepper (1 / N) */}
          {jumpableEvidence.length > 0 ? (
            <div className="flex flex-wrap items-center gap-2">
              <span className="inline-flex items-center gap-1 font-semibold text-[#cf222e]">
                <ShieldAlert size={14} />
                线索步进 {activeEvidenceIdx + 1} / {jumpableEvidence.length}
              </span>
              <div className="inline-flex overflow-hidden rounded-md border border-[#d0d7de]">
                <button
                  type="button"
                  onClick={() => onStepEvidence(-1)}
                  className="bg-[#f6f8fa] px-2 py-1 text-[#1f2328] hover:bg-[#eaeef2]"
                  title="上一条风险证据"
                >
                  <ChevronLeft size={13} />
                </button>
                <button
                  type="button"
                  onClick={() => onStepEvidence(1)}
                  className="border-l border-[#d0d7de] bg-[#f6f8fa] px-2 py-1 text-[#1f2328] hover:bg-[#eaeef2]"
                  title="下一条风险证据"
                >
                  <ChevronRight size={13} />
                </button>
              </div>
              {currentJump && (
                <span className="max-w-[260px] truncate text-[#59636e]">
                  {ruleLabel(currentJump.ruleId, catalogMap)} ·{" "}
                  <code className="font-mono">{(currentJump.evidence.path ?? "").split("/").pop()}</code>
                </span>
              )}
            </div>
          ) : (
            <div className="flex items-center gap-2 text-[#59636e]">
              <span>
                已审阅 {viewedCount} / {totalCount}
              </span>
              <div className="h-1.5 w-24 overflow-hidden rounded-full bg-[#d0d7de]">
                <div
                  className="h-full bg-[#1a7f37] transition-all"
                  style={{ width: `${(viewedCount / Math.max(1, totalCount)) * 100}%` }}
                />
              </div>
            </div>
          )}

          {/* View Controls */}
          <div className="flex flex-wrap items-center gap-1.5">
            {jumpableEvidence.length > 0 && (
              <span className="mr-1 text-[11px] text-[#59636e]">
                已审阅 {viewedCount}/{totalCount}
              </span>
            )}
            <button
              type="button"
              onClick={() => setShowInlineComments((v) => !v)}
              className={`inline-flex items-center gap-1 rounded-md border px-2 py-1 text-xs font-medium ${
                showInlineComments
                  ? "border-[#0969da] bg-[#ddf4ff] text-[#0969da]"
                  : "border-[#d0d7de] bg-[#f6f8fa] text-[#59636e]"
              }`}
              title="在 Diff 命中行下方直接展开或隐藏风险批注卡片"
            >
              <MessageSquareCode size={13} /> 行内批注
            </button>
            <button
              type="button"
              onClick={() => setCollapsedFiles({})}
              className="primer-btn px-2 py-1 text-xs"
            >
              全部展开
            </button>
            <button
              type="button"
              onClick={() => {
                const all: Record<string, boolean> = {};
                for (const f of report.files) {
                  const path = f.path ?? f.new_path ?? f.old_path;
                  if (path) all[path] = true;
                }
                setCollapsedFiles(all);
              }}
              className="primer-btn px-2 py-1 text-xs"
            >
              全部折叠
            </button>
            <div className="inline-flex overflow-hidden rounded-md border border-[#d0d7de]">
              <button
                type="button"
                onClick={() => setViewMode("stream")}
                className={`px-2 py-1 text-xs font-medium ${
                  viewMode === "stream" ? "bg-[#1f2328] text-white" : "bg-[#f6f8fa] text-[#59636e]"
                }`}
              >
                连续流
              </button>
              <button
                type="button"
                onClick={() => setViewMode("single")}
                className={`border-l border-[#d0d7de] px-2 py-1 text-xs font-medium ${
                  viewMode === "single" ? "bg-[#1f2328] text-white" : "bg-[#f6f8fa] text-[#59636e]"
                }`}
              >
                单文件
              </button>
            </div>
          </div>
        </div>

        {/* Independent Scrollable Code Diff Pane */}
        <div
          ref={scrollContainerRef}
          data-code-scroll-container="true"
          className="min-h-0 max-h-[70vh] flex-1 space-y-3 overflow-y-auto overscroll-contain pr-1 lg:max-h-none"
        >
          {filesToRender.length > 0 ? (
            filesToRender.map((file, idx) => {
              const filePath = file.path ?? file.new_path ?? file.old_path ?? `file-${idx}`;
              return (
                <DiffFileCard
                  key={filePath}
                  file={file}
                  fileFindings={findingsByFile.get(filePath) ?? []}
                  catalogMap={catalogMap}
                  collapsed={Boolean(collapsedFiles[filePath])}
                  viewed={Boolean(viewedFiles[filePath])}
                  focusLines={focusLines}
                  isSelectedFile={selectedPath === filePath}
                  showInlineComments={showInlineComments}
                  onToggleCollapse={() =>
                    setCollapsedFiles((prev) => ({ ...prev, [filePath]: !prev[filePath] }))
                  }
                  onToggleViewed={() => toggleViewed(filePath)}
                  onOpenRuleCard={onOpenRuleCard}
                />
              );
            })
          ) : (
            <div className="rounded-lg border border-[#d0d7de] bg-white p-10 text-center text-xs text-[#59636e]">
              没有符合当前过滤条件的变更文件。
            </div>
          )}
        </div>
      </section>
    </div>
  );
}
