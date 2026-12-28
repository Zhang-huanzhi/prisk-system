"use client";

import { CheckCircle2, FileCode2, GitFork, Info } from "lucide-react";
import type { FrameworkResolutionSummary } from "@/types/audit";

type Props = {
  resolution: FrameworkResolutionSummary;
  embedded?: boolean;
};

function configSourceBadge(resolution: FrameworkResolutionSummary): {
  label: string;
  tone: "zero" | "configured";
} {
  const src = resolution.config_source || "none";
  const count = resolution.configured_mapping_count ?? 0;
  const suffix = count > 0 ? ` · ${count} 条映射` : "";

  if (src === "none") {
    return { label: "零配置自动模式", tone: "zero" };
  }
  if (src.startsWith("workspace:")) {
    return { label: `已加载工作区 ${src.slice("workspace:".length)}${suffix}`, tone: "configured" };
  }
  if (src.startsWith("commit:")) {
    return { label: `已加载提交快照 ${src.slice("commit:".length)}${suffix}`, tone: "configured" };
  }
  if (src.startsWith("cli:")) {
    return { label: `已加载 ${src.slice("cli:".length)}${suffix}`, tone: "configured" };
  }
  return { label: `${src}${suffix}`, tone: "configured" };
}

export function FrameworkResolutionCard({ resolution, embedded = false }: Props) {
  const badge = configSourceBadge(resolution);
  const examples = resolution.auto_resolved_examples ?? [];
  const unresolvedBases = resolution.unresolved_bases ?? [];

  const totalClasses = resolution.total_classes ?? 0;
  const nativeCount = resolution.native_resolved ?? 0;
  const autoCount = resolution.auto_resolved ?? 0;
  const configuredCount = resolution.project_configured ?? 0;
  const nonFrameworkCount = resolution.non_framework ?? 0;
  const unresolvedCount = resolution.unresolved ?? 0;

  return (
    <section
      className={
        embedded
          ? "overflow-hidden rounded-md border border-[#d8dee4] bg-white"
          : "overflow-hidden rounded-lg border border-[#d0d7de] bg-white"
      }
    >
      <div className="flex flex-wrap items-center justify-between gap-2 border-b border-[#d0d7de] bg-[#f6f8fa] px-4 py-2.5">
        <div className="flex items-center gap-2">
          <GitFork size={15} className="shrink-0 text-[#0969da]" />
          <div>
            <h3 className="text-xs font-semibold text-[#1f2328]">
              框架基类静态解析（Django / DRF / Pydantic / SQLAlchemy）
            </h3>
            <p className="text-[11px] text-[#59636e]">
              基于仓内静态继承链与内置框架基类列表自动识别自定义基类，不做类名后缀猜测
            </p>
          </div>
        </div>
        <span
          className={`inline-flex items-center gap-1.5 rounded-full border px-2.5 py-0.5 text-xs font-medium ${
            badge.tone === "configured"
              ? "border-[#4ac26b] bg-[#dafbe1]/70 text-[#1a7f37]"
              : "border-[#54aeff]/60 bg-[#ddf4ff] text-[#0969da]"
          }`}
        >
          {badge.tone === "configured" ? <CheckCircle2 size={12} /> : <FileCode2 size={12} />}
          {badge.label}
        </span>
      </div>

      <div className="space-y-3 p-4">
        <div className="grid grid-cols-2 gap-2.5 sm:grid-cols-4">
          <div className="rounded-md border border-[#d8dee4] bg-[#f6f8fa] px-3 py-2">
            <span className="text-[11px] text-[#59636e]">原生框架基类</span>
            <strong className="mt-0.5 block font-mono text-lg font-bold text-[#1f2328]">{nativeCount}</strong>
          </div>
          <div className="rounded-md border border-[#d8dee4] bg-[#f6f8fa] px-3 py-2">
            <span className="text-[11px] text-[#59636e]">仓内自动追踪</span>
            <strong className="mt-0.5 block font-mono text-lg font-bold text-[#0969da]">{autoCount}</strong>
          </div>
          <div className="rounded-md border border-[#d8dee4] bg-[#f6f8fa] px-3 py-2">
            <span className="text-[11px] text-[#59636e]">项目配置映射</span>
            <strong className="mt-0.5 block font-mono text-lg font-bold text-[#1a7f37]">{configuredCount}</strong>
          </div>
          <div className="rounded-md border border-[#d8dee4] bg-[#f6f8fa] px-3 py-2">
            <span className="text-[11px] text-[#59636e]">未解析（保守跳过）</span>
            <strong
              className={`mt-0.5 block font-mono text-lg font-bold ${
                unresolvedCount > 0 ? "text-[#9a6700]" : "text-[#1f2328]"
              }`}
            >
              {unresolvedCount}
            </strong>
          </div>
        </div>

        <div className="flex flex-wrap items-center justify-between gap-2 text-xs text-[#59636e]">
          <span>
            本次变更共检查 <strong className="text-[#1f2328]">{totalClasses}</strong> 个含基类的 Python 类
            {nonFrameworkCount > 0 ? `（其中 ${nonFrameworkCount} 个已静态确认为非框架类）` : ""}
          </span>
        </div>

        {examples.length > 0 && (
          <div className="rounded-md border border-[#d8dee4] bg-[#f6f8fa]/70 p-3">
            <span className="mb-1.5 block text-xs font-medium text-[#1f2328]">
              已解析自定义基类示例（{examples.length}）
            </span>
            <ul className="space-y-1 text-xs">
              {examples.slice(0, 6).map((item, idx) => {
                const chainText =
                  item.chain && item.chain.length > 0
                    ? item.chain.join(" → ")
                    : `${item.base} → ${item.native_base}`;
                return (
                  <li key={`${item.class_name}-${item.base}-${idx}`} className="flex flex-wrap items-center gap-1.5">
                    <code className="font-mono font-semibold text-[#1f2328]">{item.class_name}</code>
                    <span className="text-[#59636e]">:</span>
                    <code className="rounded bg-white px-1.5 py-0.5 font-mono text-[11px] text-[#0969da] ring-1 ring-[#d8dee4]">
                      {chainText}
                    </code>
                    <span
                      className={`rounded-full px-1.5 py-0.5 text-[10px] font-medium ${
                        item.source === "project_configured"
                          ? "bg-[#dafbe1] text-[#1a7f37]"
                          : "bg-[#ddf4ff] text-[#0969da]"
                      }`}
                    >
                      {item.source === "project_configured" ? "项目配置" : "自动追踪"}
                    </span>
                  </li>
                );
              })}
            </ul>
          </div>
        )}

        {unresolvedBases.length > 0 && (
          <div className="flex items-start gap-2 rounded-md border border-[#d4a72c]/70 bg-[#fff8c5]/60 p-3 text-xs text-[#6a4c00]">
            <Info size={14} className="mt-0.5 shrink-0" />
            <div className="space-y-1">
              <div>
                以下基类无法在当前仓库内静态追踪到原生框架基类，相关规则将保持{" "}
                <code className="font-mono">Unanalyzed</code>：
              </div>
              <div className="flex flex-wrap gap-1.5">
                {unresolvedBases.slice(0, 10).map((name) => (
                  <code
                    key={name}
                    className="rounded border border-[#d4a72c]/50 bg-white/80 px-1.5 py-0.5 font-mono text-[11px]"
                  >
                    {name}
                  </code>
                ))}
              </div>
              <div className="text-[11px] opacity-90">
                若上述基类来自第三方依赖包，可在仓库根目录可选添加{" "}
                <code className="font-mono">.prisk.toml</code> 并声明{" "}
                <code className="font-mono">[framework.base_mappings]</code>。
              </div>
            </div>
          </div>
        )}
      </div>
    </section>
  );
}
