"use client";

import { useState } from "react";
import { ChevronDown, ChevronRight, Cpu, Fingerprint, Layers, Package, ShieldAlert } from "lucide-react";
import { packSourceLabel, rerunTierLabel, resolveReportPackInfo } from "@/lib/formatters";
import type { Report } from "@/types/audit";
import { TermHint } from "@/components/shared/TermHint";
import { FrameworkResolutionCard } from "./FrameworkResolutionCard";

type Props = {
  report: Report;
  baselineScore: number | null;
};

export function TechnicalDiagnosticsPanel({ report, baselineScore }: Props) {
  const [expanded, setExpanded] = useState(false);

  const meta = report.snapshot_meta;
  const snap = report.config_snapshot;
  const packInfo = resolveReportPackInfo(report);
  const resolution = report.summary.framework_resolution;
  const tierText = rerunTierLabel(meta);
  const shortDigest = snap?.config_digest ? `#${snap.config_digest.slice(0, 8)}` : "—";
  const deepDepth =
    snap?.rule_thresholds?.["code.deep_control_flow"]?.max_depth ??
    report.score_basis.configuration.rule_thresholds?.["code.deep_control_flow"]?.max_depth ??
    4;
  const secretLen =
    snap?.rule_thresholds?.["code.hardcoded_secret"]?.min_length ??
    report.score_basis.configuration.rule_thresholds?.["code.hardcoded_secret"]?.min_length ??
    8;

  const fwSummaryText = resolution
    ? `框架基类 ${resolution.total_classes ?? 0} 类（原生 ${resolution.native_resolved ?? 0} · 自动追踪 ${resolution.auto_resolved ?? 0} · 未解析 ${resolution.unresolved ?? 0}）`
    : "无基类解析记录";

  return (
    <section className="overflow-hidden rounded-lg border border-[#d0d7de] bg-white">
      <button
        type="button"
        onClick={() => setExpanded((v) => !v)}
        aria-expanded={expanded}
        className="flex w-full flex-wrap items-center justify-between gap-2 bg-[#f6f8fa] px-4 py-3 text-left transition hover:bg-[#eef2f6]"
      >
        <div className="flex min-w-0 items-center gap-2">
          {expanded ? (
            <ChevronDown size={15} className="shrink-0 text-[#59636e]" />
          ) : (
            <ChevronRight size={15} className="shrink-0 text-[#59636e]" />
          )}
          <Cpu size={15} className="shrink-0 text-[#59636e]" />
          <span className="text-sm font-semibold text-[#1f2328]">分析技术诊断</span>
          <span className="rounded-full border border-[#d0d7de] bg-white px-2 py-0.5 text-[11px] font-medium text-[#59636e]">
            {expanded ? "点击收起" : "默认折叠 · 按需展开"}
          </span>
        </div>

        <div className="flex flex-wrap items-center gap-x-2.5 gap-y-1 text-xs text-[#59636e]">
          <span className="font-mono text-[11px]">{tierText}</span>
          <span>·</span>
          <span className="font-mono text-[11px]">快照 {shortDigest}</span>
          {resolution && (
            <>
              <span className="hidden sm:inline">·</span>
              <span className="hidden text-[11px] sm:inline">{fwSummaryText}</span>
            </>
          )}
        </div>
      </button>

      {expanded && (
        <div className="space-y-4 border-t border-[#d0d7de] bg-[#fbfcfe] p-4 text-xs">
          {/* Execution Tier & Config Snapshot Grid */}
          <div className="grid gap-3 md:grid-cols-2">
            <div className="rounded-md border border-[#d8dee4] bg-white p-3.5">
              <div className="flex items-center gap-1.5 font-semibold text-[#1f2328]">
                <Layers size={14} className="text-[#0969da]" />
                <span>缓存重跑层级与执行复用</span>
                <TermHint termKey="rerun_tier" />
              </div>
              <div className="mt-2 font-mono text-[13px] font-semibold text-[#14243a]">
                {tierText}
              </div>
              {meta ? (
                <div className="mt-2 flex flex-wrap gap-1.5 text-[11px]">
                  <span
                    className={`rounded-full border px-2 py-0.5 ${
                      meta.diff_reused
                        ? "border-[#4ac26b] bg-[#dafbe1]/60 text-[#1a7f37]"
                        : "border-[#d0d7de] bg-[#f6f8fa] text-[#59636e]"
                    }`}
                  >
                    Diff {meta.diff_reused ? "复用缓存" : "重新提取"}
                  </span>
                  <span
                    className={`rounded-full border px-2 py-0.5 ${
                      meta.ast_reused
                        ? "border-[#4ac26b] bg-[#dafbe1]/60 text-[#1a7f37]"
                        : "border-[#d0d7de] bg-[#f6f8fa] text-[#59636e]"
                    }`}
                  >
                    AST {meta.ast_reused ? "复用缓存" : "重新解析"}
                  </span>
                  <span
                    className={`rounded-full border px-2 py-0.5 ${
                      meta.rules_reused
                        ? "border-[#4ac26b] bg-[#dafbe1]/60 text-[#1a7f37]"
                        : "border-[#d0d7de] bg-[#f6f8fa] text-[#59636e]"
                    }`}
                  >
                    规则结果 {meta.rules_reused ? "复用" : "重新评估"}
                  </span>
                </div>
              ) : (
                <p className="mt-1.5 text-[#59636e]">未记录缓存复用元数据。</p>
              )}
              {meta?.cache_key && (
                <div className="mt-2 truncate font-mono text-[11px] text-[#59636e]" title={meta.cache_key}>
                  缓存键：{meta.cache_key}
                </div>
              )}
            </div>

            <div className="rounded-md border border-[#d8dee4] bg-white p-3.5">
              <div className="flex items-center justify-between gap-1.5 font-semibold text-[#1f2328]">
                <span className="inline-flex items-center gap-1.5">
                  <Fingerprint size={14} className="text-[#0969da]" />
                  <span>策略配置快照指纹</span>
                </span>
                {snap?.schema_version && (
                  <code className="rounded bg-[#f6f8fa] px-1.5 py-0.5 font-mono text-[10.5px] font-normal text-[#59636e]">
                    {snap.schema_version}
                  </code>
                )}
              </div>
              <div className="mt-2 flex flex-wrap items-center gap-2">
                <code className="rounded bg-[#f6f8fa] px-2 py-0.5 font-mono text-xs font-semibold text-[#14243a]">
                  {snap?.config_digest ? `#${snap.config_digest.slice(0, 12)}` : "—"}
                </code>
                <span className="text-[#59636e]">
                  {snap?.preset_name ?? "均衡全量基线"}
                  {snap?.customized ? "（已定制）" : ""}
                </span>
                {snap?.legacy_v2_digest && (
                  <span
                    className="rounded bg-[#edf6ff] px-1.5 py-0.5 font-mono text-[10.5px] text-[#075ebf]"
                    title="v2.1.0 36 规则基线投影指纹"
                  >
                    v2 投影 #{snap.legacy_v2_digest.slice(0, 8)}
                  </span>
                )}
              </div>
              <div className="mt-2 grid grid-cols-2 gap-x-3 gap-y-1 text-[11px] text-[#59636e]">
                <span>
                  分级阈值：{report.score_basis.configuration.thresholds.medium} /{" "}
                  {report.score_basis.configuration.thresholds.high}
                </span>
                <span>
                  初始基线分：{baselineScore ?? report.score} / 100
                </span>
                <span>
                  嵌套深度阈值：&gt; {deepDepth}
                </span>
                <span>
                  硬编码凭据最小长度：≥ {secretLen}
                </span>
              </div>
            </div>
          </div>

          {/* Stack Detection & Pack Resolution Telemetry */}
          {packInfo.activePacks.length > 0 && (
            <div className="rounded-md border border-[#d8dee4] bg-white p-3.5">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <div className="flex items-center gap-1.5 font-semibold text-[#1f2328]">
                  <Package size={14} className="text-[#0969da]" />
                  <span>技术栈探测与规则包解析遥测</span>
                </div>
                <span className="rounded-full border border-[#d0d7de] bg-[#f6f8fa] px-2 py-0.5 text-[11px] text-[#45576b]">
                  来源：{packSourceLabel(packInfo.source)}
                </span>
              </div>
              <div className="mt-2 grid gap-2 text-[11px] text-[#59636e] sm:grid-cols-2">
                <div>
                  <strong className="text-[#1f2328]">激活规则包：</strong>
                  <span className="font-mono">{packInfo.activePacks.join(", ")}</span>
                </div>
                <div>
                  <strong className="text-[#1f2328]">未激活规则包：</strong>
                  <span className="font-mono">
                    {packInfo.skippedPacks.length > 0 ? packInfo.skippedPacks.join(", ") : "无"}
                  </span>
                </div>
                {packInfo.manifestFiles.length > 0 && (
                  <div>
                    <strong className="text-[#1f2328]">依赖清单文件：</strong>
                    <span className="font-mono">{packInfo.manifestFiles.join(", ")}</span>
                  </div>
                )}
                {packInfo.detectedPackages.length > 0 && (
                  <div>
                    <strong className="text-[#1f2328]">识别运行时依赖：</strong>
                    <span>
                      {packInfo.detectedPackages.length} 项（未覆盖 {packInfo.detectedUnsupportedDeps.length} 项）
                    </span>
                  </div>
                )}
              </div>
              {packInfo.detectedUnsupportedDeps.length > 0 && (
                <div className="mt-2 border-t border-[#eaeef2] pt-2 text-[11px] text-[#6a4c00]">
                  <strong className="text-[#1f2328]">未覆盖运行时依赖明细：</strong>
                  <span className="font-mono">{packInfo.detectedUnsupportedDeps.join(", ")}</span>
                </div>
              )}
            </div>
          )}

          {/* Embedded Zero-Config DRF Base Resolution Card */}
          {resolution && <FrameworkResolutionCard resolution={resolution} embedded />}

          {/* Static Analysis Limitations */}
          {report.limitations && report.limitations.length > 0 && (
            <div className="rounded-md border border-[#d8dee4] bg-white p-3.5">
              <div className="mb-1.5 flex items-center gap-1.5 font-semibold text-[#1f2328]">
                <ShieldAlert size={14} className="text-[#9a6700]" />
                <span>静态分析能力边界声明</span>
              </div>
              <ul className="list-disc space-y-1 pl-4 text-[11.5px] leading-relaxed text-[#59636e]">
                {report.limitations.map((line, idx) => (
                  <li key={idx}>{line}</li>
                ))}
              </ul>
            </div>
          )}
        </div>
      )}
    </section>
  );
}
