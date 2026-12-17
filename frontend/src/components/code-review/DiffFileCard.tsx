"use client";

import { Fragment, useMemo } from "react";
import { AlertCircle, ChevronDown, ChevronRight, ShieldAlert } from "lucide-react";
import {
  groupInlineEvidencePairs,
  summarizeFileFindingsByRule,
  type MatchedEvidencePair,
} from "@/lib/evidence-groups";
import { fileStatusLabel, roleLabel, ruleLabel } from "@/lib/formatters";
import type { Evidence, DiffFile, RuleCatalogItem } from "@/types/audit";
import { InlineFindingCard } from "./InlineFindingCard";

export type { MatchedEvidencePair };

type Props = {
  file: DiffFile;
  fileFindings: MatchedEvidencePair[];
  catalogMap: Map<string, RuleCatalogItem>;
  collapsed: boolean;
  viewed: boolean;
  focusLines: number[];
  isSelectedFile: boolean;
  showInlineComments: boolean;
  onToggleCollapse: () => void;
  onToggleViewed: () => void;
  onOpenRuleCard: (ruleId: string, evidence?: Evidence) => void;
};

export function DiffFileCard({
  file,
  fileFindings,
  catalogMap,
  collapsed,
  viewed,
  focusLines,
  isSelectedFile,
  showInlineComments,
  onToggleCollapse,
  onToggleViewed,
  onOpenRuleCard,
}: Props) {
  const filePath = file.path ?? file.new_path ?? file.old_path ?? "";
  const hunks = file.hunks ?? [];
  const parseStatus = file.parse_status ?? {};
  const parseErrors = file.parse_errors ?? [];

  const summaryChips = useMemo(
    () => summarizeFileFindingsByRule(fileFindings, catalogMap),
    [fileFindings, catalogMap],
  );

  // Attach each evidence item to its first line in the diff; any evidence without lines shows at top of file.
  const lineToFindings = new Map<number, MatchedEvidencePair[]>();
  const fileLevelFindings: MatchedEvidencePair[] = [];

  for (const pair of fileFindings) {
    const firstLine = pair.evidence.lines?.[0];
    if (typeof firstLine === "number") {
      const bucket = lineToFindings.get(firstLine) ?? [];
      bucket.push(pair);
      lineToFindings.set(firstLine, bucket);
    } else {
      fileLevelFindings.push(pair);
    }
  }

  // Track which line keys were rendered inside hunks so unmatched lines still show at file top
  const renderedLineKeys = new Set<number>();
  for (const hunk of hunks) {
    for (const line of hunk.lines ?? []) {
      if (line.new_line != null && lineToFindings.has(line.new_line)) renderedLineKeys.add(line.new_line);
      if (line.old_line != null && lineToFindings.has(line.old_line)) renderedLineKeys.add(line.old_line);
    }
  }
  for (const [lineNum, pairs] of lineToFindings.entries()) {
    if (!renderedLineKeys.has(lineNum)) {
      fileLevelFindings.push(...pairs);
    }
  }

  const fileLevelGroups = groupInlineEvidencePairs(fileLevelFindings);

  return (
    <article
      id={`diff-file-${encodeURIComponent(filePath)}`}
      className="scroll-mt-[100px] overflow-clip rounded-lg border border-[#d0d7de] bg-white"
    >
      {/* Sticky File Header */}
      <header className="sticky top-[92px] z-10 flex flex-wrap items-center justify-between gap-2 border-b border-[#d0d7de] bg-[#f6f8fa] px-3 py-2 text-xs">
        <div className="flex min-w-0 flex-1 items-center gap-2">
          <button
            type="button"
            onClick={onToggleCollapse}
            className="rounded p-0.5 text-[#59636e] hover:bg-[#eaeef2] hover:text-[#1f2328]"
            title={collapsed ? "展开文件" : "折叠文件"}
          >
            {collapsed ? <ChevronRight size={15} /> : <ChevronDown size={15} />}
          </button>

          <div className="min-w-0 truncate font-mono text-[12.5px] text-[#1f2328]" title={filePath}>
            {file.old_path && file.new_path && file.old_path !== file.new_path ? (
              <>
                <span className="text-[#59636e]">{file.old_path}</span> → <strong>{file.new_path}</strong>
              </>
            ) : (
              <strong>{filePath}</strong>
            )}
          </div>

          <span className="rounded border border-[#d0d7de] bg-white px-1.5 py-0.5 text-[10px] font-medium text-[#59636e]">
            {roleLabel(file.role)}
          </span>
          <span className="rounded border border-[#d0d7de] bg-white px-1.5 py-0.5 text-[10px] text-[#59636e]">
            {fileStatusLabel(file.status)}
          </span>
          {parseStatus.head && (
            <span
              className={`rounded border px-1.5 py-0.5 text-[10px] font-medium ${
                parseStatus.head === "ok"
                  ? "border-[#4ac26b] bg-[#dafbe1] text-[#1a7f37]"
                  : "border-[#d4a72c] bg-[#fff8c5] text-[#9a6700]"
              }`}
            >
              AST {parseStatus.head === "ok" ? "正常" : "降级"}
            </span>
          )}
          {fileFindings.length > 0 && (
            <span className="inline-flex items-center gap-1 rounded-full border border-[#ff8182] bg-[#ffebe9] px-2 py-0.5 text-[10px] font-semibold text-[#cf222e]">
              <ShieldAlert size={11} /> {fileFindings.length} 线索
            </span>
          )}
        </div>

        <div className="flex shrink-0 items-center gap-3">
          <span className="font-mono text-xs">
            <span className="font-semibold text-[#1a7f37]">+{file.additions}</span>{" "}
            <span className="font-semibold text-[#cf222e]">−{file.deletions}</span>
          </span>
          <label className="inline-flex cursor-pointer items-center gap-1.5 rounded border border-[#d0d7de] bg-white px-2 py-0.5 text-[11px] font-medium text-[#1f2328] select-none hover:bg-[#f6f8fa]">
            <input type="checkbox" checked={viewed} onChange={onToggleViewed} className="accent-[#1a7f37]" />
            <span>已审阅</span>
          </label>
        </div>
      </header>

      {!collapsed && (
        <div>
          {/* Compact per-file rule summary strip when a file has dense findings */}
          {fileFindings.length >= 3 && summaryChips.length > 0 && (
            <div className="flex flex-wrap items-center gap-1.5 border-b border-[#ffd8d8] bg-[#ffebe9]/45 px-3 py-1.5 text-[11px]">
              <span className="font-semibold text-[#cf222e]">本文件风险分布：</span>
              {summaryChips.map((chip) => (
                <button
                  key={chip.ruleId}
                  type="button"
                  onClick={() => onOpenRuleCard(chip.ruleId)}
                  className="inline-flex items-center gap-1 rounded-full border border-[#ff8182]/70 bg-white px-2 py-0.5 text-[11px] text-[#1f2328] hover:border-[#0969da] hover:text-[#0969da]"
                  title="点击查看规则详情卡片"
                >
                  <span>{ruleLabel(chip.ruleId, catalogMap)}</span>
                  <strong className="font-mono text-[#cf222e]">×{chip.count}</strong>
                </button>
              ))}
            </div>
          )}

          {parseErrors.length > 0 && (
            <div className="flex items-center gap-2 border-b border-[#d4a72c] bg-[#fff8c5] px-3.5 py-2 text-xs text-[#6a4c00]">
              <AlertCircle size={14} className="shrink-0" />
              <span>
                {parseErrors
                  .map(
                    (e) =>
                      `${e.side ?? "版本"}：${e.message ?? "解析异常"}${e.line ? ` (${e.line}:${e.column ?? 0})` : ""}`,
                  )
                  .join("；")}
              </span>
            </div>
          )}

          {showInlineComments && fileLevelGroups.length > 0 && (
            <div className="border-b border-[#d8dee4] bg-[#f6f8fa]/60 py-1">
              {fileLevelGroups.map((group) => (
                <InlineFindingCard
                  key={`fl-${group.ruleId}`}
                  group={group}
                  catalogMap={catalogMap}
                  onOpenRuleCard={onOpenRuleCard}
                />
              ))}
            </div>
          )}

          {file.binary ? (
            <div className="p-6 text-center text-xs text-[#59636e]">二进制文件差异暂不支持文本预览。</div>
          ) : hunks.length === 0 ? (
            <div className="p-6 text-center text-xs text-[#59636e]">此文件无行级文本变动（纯重命名或权限变更）。</div>
          ) : (
            <div className="diff-table">
              {hunks.map((hunk, hIdx) => {
                const shownInThisHunk = new Set<number>();
                return (
                  <div key={`${hunk.old_start}-${hunk.new_start}-${hIdx}`}>
                    <div className="diff-hunk-head">
                      @@ -{hunk.old_start},{hunk.old_count} +{hunk.new_start},{hunk.new_count} @@
                    </div>
                    {(hunk.lines ?? []).map((line, lIdx) => {
                      const highlighted =
                        isSelectedFile &&
                        focusLines.some((num) => line.old_line === num || line.new_line === num);
                      const inlinePairs: MatchedEvidencePair[] = [];
                      if (showInlineComments) {
                        const candidateKey =
                          line.kind === "delete" ? line.old_line : (line.new_line ?? line.old_line);
                        if (
                          candidateKey != null &&
                          lineToFindings.has(candidateKey) &&
                          !shownInThisHunk.has(candidateKey)
                        ) {
                          shownInThisHunk.add(candidateKey);
                          inlinePairs.push(...(lineToFindings.get(candidateKey) ?? []));
                        }
                      }
                      const inlineGroups = groupInlineEvidencePairs(inlinePairs);
                      const prefix = line.kind === "add" ? "+" : line.kind === "delete" ? "−" : " ";

                      return (
                        <Fragment key={`${line.kind}-${line.old_line}-${line.new_line}-${lIdx}`}>
                          <div
                            className={`diff-row diff-${line.kind}${highlighted ? " diff-highlight" : ""}`}
                            data-file-path={filePath}
                            data-diff-old-line={line.old_line ?? undefined}
                            data-diff-new-line={line.new_line ?? undefined}
                          >
                            <span className="diff-ln">{line.old_line ?? ""}</span>
                            <span className="diff-ln">{line.new_line ?? ""}</span>
                            <span className="diff-sign">{prefix}</span>
                            <code className="diff-code">{line.text || " "}</code>
                          </div>
                          {inlineGroups.map((group) => (
                            <InlineFindingCard
                              key={`${group.ruleId}-${lIdx}`}
                              group={group}
                              catalogMap={catalogMap}
                              focused={highlighted}
                              onOpenRuleCard={onOpenRuleCard}
                            />
                          ))}
                        </Fragment>
                      );
                    })}
                  </div>
                );
              })}
            </div>
          )}
        </div>
      )}
    </article>
  );
}
