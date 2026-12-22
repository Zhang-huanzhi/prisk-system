"use client";

import { useCallback, useMemo, useState } from "react";
import { flattenJumpableEvidence } from "@/lib/formatters";
import type { Evidence, Report, TabId } from "@/types/audit";

function pickDefaultFile(report: Report): string {
  const withFinding = report.findings[0]?.evidence?.[0]?.path;
  if (withFinding && report.files.some((f) => f.path === withFinding)) return withFinding;
  const firstBiz = report.files.find((f) => f.role === "business" && (f.hunks?.length ?? 0) > 0);
  const firstHunk = report.files.find((f) => (f.hunks?.length ?? 0) > 0);
  return (firstBiz ?? firstHunk ?? report.files[0])?.path ?? "";
}

type Options = {
  report: Report | null;
  onOpenCodeTab: (tab: TabId) => void;
  onCloseRuleDrawer: () => void;
  showNotice: (message: string) => void;
};

export function useEvidenceNavigation({ report, onOpenCodeTab, onCloseRuleDrawer, showNotice }: Options) {
  const [selectedPath, setSelectedPath] = useState("");
  const [focusLines, setFocusLines] = useState<number[]>([]);
  const [activeEvidenceIdx, setActiveEvidenceIdx] = useState<number>(0);
  const [locateNonce, setLocateNonce] = useState<number>(0);

  const jumpableEvidence = useMemo(
    () => (report ? flattenJumpableEvidence(report) : []),
    [report],
  );

  const resetForReport = useCallback((nextReport: Report) => {
    setSelectedPath(pickDefaultFile(nextReport));
    setFocusLines([]);
    setActiveEvidenceIdx(0);
  }, []);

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
        const entries = source === report ? jumpableEvidence : flattenJumpableEvidence(source);
        const matchedIdx = entries.findIndex(
          (item) =>
            item.evidence.path === targetPath &&
            item.evidence.node_id === evidence.node_id &&
            JSON.stringify(item.evidence.lines) === JSON.stringify(evidence.lines),
        );
        if (matchedIdx >= 0) setActiveEvidenceIdx(matchedIdx);
      }

      const scrollToTarget = (attempt = 0) => {
        const targetLine = (evidence.lines ?? [])[0];
        const card = document.getElementById(`diff-file-${encodeURIComponent(targetPath)}`);
        if (!card && attempt < 2) {
          window.setTimeout(() => scrollToTarget(attempt + 1), 60);
          return;
        }
        if (targetLine != null && card) {
          const row = card.querySelector(`[data-diff-new-line="${targetLine}"]`)
            ?? card.querySelector(`[data-diff-old-line="${targetLine}"]`);
          if (row) {
            row.scrollIntoView({ behavior: "smooth", block: "center" });
            return;
          }
        }
        if (!card) {
          showNotice("文件当前不可见，已尝试重置筛选；如仍不可见请检查文件列表。");
          return;
        }
        if (targetLine != null) {
          showNotice(`差异片段未包含第 ${targetLine} 行（可能已截断），已定位至对应文件顶部。`);
        } else {
          showNotice("该证据为文件级线索，已定位至对应文件顶部。");
        }
        card.scrollIntoView({ behavior: "smooth", block: "start" });
      };

      window.requestAnimationFrame(() => {
        window.requestAnimationFrame(() => scrollToTarget(0));
      });
    },
    [report, jumpableEvidence, onCloseRuleDrawer, showNotice],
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
