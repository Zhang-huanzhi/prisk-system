"use client";

import { useMemo, useState } from "react";
import { ArrowUpRight, ChevronDown, ChevronRight, FileCode2, X } from "lucide-react";
import { groupEvidenceForRule } from "@/lib/evidence-groups";
import { catalogState, DOMAIN_LABELS, evidenceDetail, ruleDomain } from "@/lib/formatters";
import type { AuditConfig, Evidence, Report, RuleCatalogItem } from "@/types/audit";
import { GatekeeperPill, OutcomePill, SeverityPill } from "@/components/shared/Badges";

type Props = {
  ruleId: string | null;
  ruleMeta?: RuleCatalogItem;
  report: Report | null;
  config: AuditConfig | null;
  onClose: () => void;
  onLocate: (evidence: Evidence) => void;
};

export function RuleDetailDrawer({
  ruleId,
  ruleMeta,
  report,
  config,
  onClose,
  onLocate,
}: Props) {
  const [expandedFiles, setExpandedFiles] = useState<Record<string, boolean>>({});

  const fileGroups = useMemo(
    () => (report && ruleId ? groupEvidenceForRule(report, ruleId) : []),
    [report, ruleId],
  );

  if (!ruleId) return null;

  const domain = ruleMeta?.domain ?? ruleDomain(ruleId);
  const st = report ? catalogState(report, ruleId) : null;
  const matchedFindings = report?.findings.filter((f) => f.rule_id === ruleId) ?? [];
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
    <div
      className="fixed inset-0 z-50 flex justify-end bg-[#1f2328]/40 backdrop-blur-[1px]"
      role="presentation"
      onMouseDown={(e) => {
        if (e.target === e.currentTarget) onClose();
      }}
    >
      <section
        className="flex h-full w-full max-w-[480px] flex-col border-l border-[#d0d7de] bg-white shadow-2xl"
        role="dialog"
        aria-modal="true"
        aria-labelledby="rule-detail-title"
      >
        <header className="flex items-start justify-between gap-3 border-b border-[#d0d7de] bg-[#f6f8fa] px-5 py-4">
          <div className="min-w-0">
            <div className="flex flex-wrap items-center gap-1.5">
              <span className="rounded-full border border-[#54aeff] bg-[#ddf4ff] px-2 py-0.5 text-[11px] font-semibold text-[#0969da]">
                {ruleMeta?.domain_label ?? DOMAIN_LABELS[domain] ?? domain}
              </span>
              {ruleMeta && <SeverityPill severity={ruleMeta.severity} />}
              {ruleMeta?.gatekeeper && <GatekeeperPill compact />}
              {ruleMeta?.lifecycle && (
                <span className="rounded border border-[#d0d7de] bg-white px-1.5 py-0.5 font-mono text-[10px] text-[#59636e]">
                  {ruleMeta.lifecycle}
                </span>
              )}
            </div>
            <h2 id="rule-detail-title" className="mt-2 text-base font-semibold text-[#1f2328]">
              {ruleMeta?.name ?? ruleId}
            </h2>
            <code className="font-mono text-xs text-[#59636e]">{ruleId}</code>
          </div>
          <button type="button" onClick={onClose} className="primer-icon-btn" title="关闭">
            <X size={16} />
          </button>
        </header>

        <div className="flex-1 space-y-4 overflow-y-auto p-5 text-[13px] text-[#1f2328]">
          {st && (
            <div className="flex items-center justify-between rounded-md border border-[#d0d7de] bg-[#f6f8fa] px-3.5 py-2.5">
              <strong className="text-xs">本次分析终态</strong>
              <OutcomePill stateKey={st.stateKey} label={st.label} />
            </div>
          )}

          {st?.note && (
            <div className="rounded-md border border-[#d4a72c] bg-[#fff8c5] px-3.5 py-2.5 text-xs text-[#6a4c00]">
              <strong>无法分析原因：</strong>
              {st.note}
            </div>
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
                  const open = isFileOpen(fg.path, fg.entries.length);
                  return (
                    <div
                      key={fg.path}
                      className="overflow-hidden rounded border border-[#d0d7de] bg-white text-xs"
                    >
                      <button
                        type="button"
                        onClick={() => toggleFile(fg.path, fg.entries.length)}
                        className="flex w-full items-center justify-between gap-2 bg-[#f6f8fa] px-2.5 py-1.5 text-left hover:bg-[#eaeef2]/70"
                      >
                        <div className="flex min-w-0 flex-1 items-center gap-1.5">
                          {open ? <ChevronDown size={13} /> : <ChevronRight size={13} />}
                          <FileCode2 size={13} className="shrink-0 text-[#0969da]" />
                          <strong className="truncate font-mono text-[11px]">{fg.path}</strong>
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
                                  onClick={() => onLocate(ev)}
                                  className="primer-btn px-2 py-1 text-xs"
                                >
                                  定位 <ArrowUpRight size={12} />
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

          {ruleMeta?.gatekeeper && ruleMeta.gatekeeper_condition && (
            <div className="rounded-md border border-[#ff8182] bg-white p-3 text-xs">
              <span className="block font-semibold text-[#cf222e]">一票抬升触发条件</span>
              <p className="mt-1 mb-0 text-[#1f2328]">{ruleMeta.gatekeeper_condition}</p>
            </div>
          )}

          <div className="space-y-3">
            <div>
              <span className="block text-xs font-semibold text-[#59636e]">触发特征 (Trigger)</span>
              <p className="mt-1 mb-0 leading-relaxed">{ruleMeta?.trigger ?? "局部 AST / Diff 闭集结构特征"}</p>
            </div>
            <div>
              <span className="block text-xs font-semibold text-[#59636e]">适用范围 (Scope)</span>
              <p className="mt-1 mb-0 leading-relaxed">{ruleMeta?.applicable_scope ?? "—"}</p>
            </div>
            <div>
              <span className="block text-xs font-semibold text-[#59636e]">复核建议 (Action)</span>
              <p className="mt-1 mb-0 leading-relaxed">{ruleMeta?.suggested_action ?? "—"}</p>
            </div>
            <div>
              <span className="block text-xs font-semibold text-[#59636e]">已知边界与限制 (Limitations)</span>
              <p className="mt-1 mb-0 leading-relaxed text-[#59636e]">{ruleMeta?.limitations ?? "—"}</p>
            </div>
            <div className="rounded-md border border-[#d0d7de] bg-[#f6f8fa] p-3 text-xs">
              <span className="text-[#59636e]">当前权重：</span>
              <strong className="font-mono text-[#1f2328]">
                {config?.rule_weights[ruleId] ?? ruleMeta?.default_weight ?? 0}
              </strong>
              <span className="ml-3 text-[#59636e]">基线默认权重：</span>
              <strong className="font-mono text-[#1f2328]">{ruleMeta?.default_weight ?? 0}</strong>
            </div>
          </div>
        </div>
      </section>
    </div>
  );
}
