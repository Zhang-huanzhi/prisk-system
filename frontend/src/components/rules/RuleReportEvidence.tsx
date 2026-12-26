"use client";

import { useMemo, useState } from "react";
import { ArrowUpRight, ChevronDown, ChevronRight, FileCode2 } from "lucide-react";
import { groupEvidenceForRule } from "@/lib/evidence-groups";
import { catalogState, evidenceDetail } from "@/lib/formatters";
import type { Evidence, Report } from "@/types/audit";
import { OutcomePill } from "@/components/shared/Badges";

export function RuleReportEvidence({ ruleId, rulePack, report, onLocate }: {
  ruleId: string;
  rulePack?: string;
  report: Report;
  onLocate: (evidence: Evidence) => void;
}) {
  const [expandedFiles, setExpandedFiles] = useState<Record<string, boolean>>({});

  const fileGroups = useMemo(
    () => groupEvidenceForRule(report, ruleId),
    [report, ruleId],
  );

  const st = catalogState(report, ruleId, rulePack);
  const matchedFindings = report.findings.filter(f => f.rule_id === ruleId);
  const label = report.pr_number ? `#${report.pr_number}` : `${report.base_ref} → ${report.head_ref}`;
  const totalEvidence = fileGroups.reduce((acc, item) => acc + item.entries.length, 0);

  const isFileOpen = (path: string, entryCount: number) => {
    const key = `${ruleId}::${path}`;
    if (key in expandedFiles) return expandedFiles[key];
    return fileGroups.length <= 2 && entryCount <= 5;
  };

  const toggleFile = (path: string, entryCount: number) => {
    const key = `${ruleId}::${path}`;
    const curr = isFileOpen(path, entryCount);
    setExpandedFiles((prev) => ({ ...prev, [key]: !curr }));
  };

  return (
    <section className="space-y-2 text-[13px]">
      <div className="flex items-center justify-between gap-3 rounded-md border border-[#d0d7de] bg-[#f6f8fa] px-3 py-2.5">
        <strong>当前报告 · {label}</strong>
        <OutcomePill stateKey={st.stateKey} label={st.label} variant={st.unanalyzedKind} />
      </div>
      {st.note && (
        <p
          className={`text-xs ${
            st.stateKey === "excluded_by_stack" ||
            st.stateKey === "disabled" ||
            st.unanalyzedKind === "not_applicable"
              ? "text-[#59636e]"
              : "text-[#804d00]"
          }`}
        >
          {st.note}
        </p>
      )}
      {matchedFindings.length > 0 && (
        <div className="space-y-2.5 rounded-md border border-[#ff8182] bg-[#ffebe9]/70 p-3.5">
          <div className="flex items-center justify-between gap-2">
            <strong className="text-xs font-semibold text-[#cf222e]">
              本次命中证据（{fileGroups.length} 个文件 · {totalEvidence} 处）
            </strong>
            {matchedFindings.length > 1 && (
              <span className="rounded-full bg-white px-2 py-0.5 font-mono text-[10px] font-semibold text-[#cf222e]">
                ×{matchedFindings.length} 条线索
              </span>
            )}
          </div>
          <p className="m-0 text-xs text-[#1f2328]">{matchedFindings[0].message}</p>

          <div className="space-y-2">
            {fileGroups.map((fg) => {
              const canLocate = report.files.some(file => file.path === fg.path);
              const open = isFileOpen(fg.path, fg.entries.length);
              return (
                <div
                  key={fg.path}
                  className="overflow-hidden rounded border border-[#d0d7de] bg-white text-xs"
                >
                  <button
                    type="button"
                    aria-expanded={open}
                    onClick={() => toggleFile(fg.path, fg.entries.length)}
                    className="flex w-full items-center justify-between gap-2 bg-[#f6f8fa] px-2.5 py-1.5 text-left hover:bg-[#eaeef2]/70"
                  >
                    <div className="flex min-w-0 flex-1 items-center gap-1.5">
                      {open ? <ChevronDown size={13} /> : <ChevronRight size={13} />}
                      <FileCode2 size={13} className="shrink-0 text-[#0969da]" />
                      <strong className="break-all font-mono text-[11px]">{fg.path}</strong>
                    </div>
                    <span className="shrink-0 rounded-full bg-white px-1.5 py-0.5 text-[10px] font-semibold text-[#59636e]">
                      {fg.entries.length} 处
                    </span>
                  </button>

                  {open && (
                    <div className="divide-y divide-[#d8dee4] border-t border-[#d8dee4]">
                      {fg.entries.map((entry) => {
                        const ev = entry.evidence;
                        const lines = ev.lines ?? [];
                        return (
                          <div
                            key={`${entry.findingIndex}-${entry.evidenceIndex}-${ev.node_id ?? ""}`}
                            className="flex items-center justify-between gap-2 px-2.5 py-2"
                          >
                            <div className="min-w-0 flex-1">
                              <div className="text-[11px] text-[#59636e]">
                                <code className="font-mono text-[#0969da]">
                                  {lines.length ? lines.map((l) => `L${l}`).join(", ") : "文件级"}
                                </code>
                                {ev.qualified_name ? ` · ${ev.qualified_name}` : ""}
                                {evidenceDetail(ev) ? ` · ${evidenceDetail(ev)}` : ""}
                              </div>
                            </div>
                            <button
                              type="button"
                              disabled={!canLocate}
                              onClick={() => onLocate(ev)}
                              className="primer-btn px-2 py-1 text-xs"
                            >
                              {canLocate ? <>定位 <ArrowUpRight size={12} /></> : "文件不可用"}
                            </button>
                          </div>
                        );
                      })}
                    </div>
                  )}
                </div>
              );
            })}
          </div>
        </div>
      )}
    </section>
  );
}
