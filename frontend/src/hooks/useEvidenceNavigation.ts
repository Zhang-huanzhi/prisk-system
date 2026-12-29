"use client";

import { useCallback, useMemo, useRef, useState } from "react";
import { flattenJumpableEvidence } from "@/lib/formatters";
import type { Evidence, Report, RuleCatalogItem, TabId } from "@/types/audit";

function pickDefaultFile(report: Report, catalogMap?: Map<string, RuleCatalogItem>): string {
  const prioritized = flattenJumpableEvidence(report, catalogMap)[0]?.evidence?.path;
  if (prioritized && report.files.some((f) => f.path === prioritized)) return prioritized;
  const firstBiz = report.files.find((f) => f.role === "business" && (f.hunks?.length ?? 0) > 0);
  const firstHunk = report.files.find((f) => (f.hunks?.length ?? 0) > 0);
  return (firstBiz ?? firstHunk ?? report.files[0])?.path ?? "";
}

type Options = {
  report: Report | null;
  catalogMap?: Map<string, RuleCatalogItem>;
  onOpenCodeTab: (tab: TabId) => void;
  onCloseRuleDrawer: () => void;
  showNotice: (message: string) => void;
};

export function useEvidenceNavigation({
  report,
  catalogMap,
  onOpenCodeTab,
  onCloseRuleDrawer,
  showNotice,
}: Options) {
  const [selectedPath, setSelectedPath] = useState("");
  const [focusLines, setFocusLines] = useState<number[]>([]);
  const [activeEvidenceIdx, setActiveEvidenceIdx] = useState<number>(0);
  const [locateNonce, setLocateNonce] = useState<number>(0);
  const locateSeqRef = useRef<number>(0);

  const jumpableEvidence = useMemo(
    () => (report ? flattenJumpableEvidence(report, catalogMap) : []),
    [report, catalogMap],
  );

  const resetForReport = useCallback(
    (nextReport: Report) => {
      setSelectedPath(pickDefaultFile(nextReport, catalogMap));
      setFocusLines([]);
      setActiveEvidenceIdx(0);
    },
    [catalogMap],
  );

  const clearSelectionState = useCallback(() => {
    setFocusLines([]);
    setActiveEvidenceIdx(0);
  }, []);

  const focusEvidence = useCallback(
    (source: Report, evidence: Evidence, jumpIndex?: number) => {
      const evPath = evidence.path ?? "";
      const file = source.files.find(
        (item) =>
          item.path === evPath ||
          item.old_path === evPath ||
          item.new_path === evPath,
      );
      if (!file?.path) {
        onCloseRuleDrawer();
        showNotice("当前差异中找不到对应文件。");
        return;
      }
      const targetPath = file.path;
      setSelectedPath(targetPath);
      setFocusLines(evidence.lines ?? []);
      setLocateNonce((n) => n + 1);
      onCloseRuleDrawer();

      if (typeof jumpIndex === "number") {
        setActiveEvidenceIdx(jumpIndex);
      } else {
        const entries =
          source === report ? jumpableEvidence : flattenJumpableEvidence(source, catalogMap);
        const matchedIdx = entries.findIndex(
          (item) =>
            item.evidence.path === targetPath &&
            item.evidence.node_id === evidence.node_id &&
            JSON.stringify(item.evidence.lines) === JSON.stringify(evidence.lines),
        );
        if (matchedIdx >= 0) setActiveEvidenceIdx(matchedIdx);
      }

      const seq = ++locateSeqRef.current;
      const scrollWithinCodePane = (target: Element, block: "center" | "start") => {
        const container = target.closest<HTMLElement>("[data-code-scroll-container='true']");
        if (!container) {
          target.scrollIntoView({ behavior: "smooth", block });
          return;
        }
        const targetRect = target.getBoundingClientRect();
        const containerRect = container.getBoundingClientRect();
        const relativeTop = container.scrollTop + (targetRect.top - containerRect.top);
        const nextTop =
          block === "center"
            ? relativeTop - container.clientHeight / 2 + targetRect.height / 2
            : relativeTop - 4;
        container.scrollTo({ top: Math.max(0, nextTop), behavior: "smooth" });
      };

      const targetLine = (evidence.lines ?? [])[0];
      const tryLocate = (attempt: number) => {
        if (seq !== locateSeqRef.current) return;
        const card = document.getElementById(`diff-file-${encodeURIComponent(targetPath)}`);
        if (!card) {
          if (attempt < 2) {
            window.setTimeout(() => tryLocate(attempt + 1), 60);
            return;
          }
          showNotice("文件当前不可见，请检查文件筛选条件。");
          return;
        }

        if (targetLine != null) {
          const row =
            card.querySelector(`[data-diff-new-line="${targetLine}"]`) ??
            card.querySelector(`[data-diff-old-line="${targetLine}"]`);
          if (row) {
            scrollWithinCodePane(row, "center");
            return;
          }
          if (attempt < 2) {
            window.setTimeout(() => tryLocate(attempt + 1), 60);
            return;
          }
          scrollWithinCodePane(card, "start");
          showNotice(`差异片段未包含第 ${targetLine} 行（可能已截断），已定位至对应文件顶部。`);
          return;
        }

        scrollWithinCodePane(card, "start");
        showNotice("该证据为文件级线索，已定位至对应文件顶部。");
      };

      window.requestAnimationFrame(() => {
        window.requestAnimationFrame(() => tryLocate(0));
      });
    },
    [report, catalogMap, jumpableEvidence, onCloseRuleDrawer, showNotice],
  );

  const locateEvidence = useCallback(
    (evidence: Evidence, jumpIndex?: number) => {
      if (!report) return;
      onOpenCodeTab("code");
      focusEvidence(report, evidence, jumpIndex);
    },
    [report, onOpenCodeTab, focusEvidence],
  );

  const stepEvidence = useCallback(
    (direction: -1 | 1) => {
      if (!jumpableEvidence.length) return;
      const nextIdx = (activeEvidenceIdx + direction + jumpableEvidence.length) % jumpableEvidence.length;
      const target = jumpableEvidence[nextIdx];
      if (target) locateEvidence(target.evidence, nextIdx);
    },
    [jumpableEvidence, activeEvidenceIdx, locateEvidence],
  );

  return {
    selectedPath,
    setSelectedPath,
    focusLines,
    setFocusLines,
    locateNonce,
    jumpableEvidence,
    activeEvidenceIdx,
    resetForReport,
    clearSelectionState,
    focusEvidence,
    locateEvidence,
    stepEvidence,
  };
}
