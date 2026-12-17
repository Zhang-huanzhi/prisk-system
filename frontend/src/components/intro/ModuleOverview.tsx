"use client";

import { useState } from "react";
import { ArrowRight, ChevronDown, Library } from "lucide-react";
import { DOMAIN_LABELS, DOMAIN_ORDER } from "@/lib/formatters";
import type { PresetItem, RuleCatalogItem, TopView } from "@/types/audit";
import { DomainIcon, SeverityPill } from "@/components/shared/Badges";

type Props = {
  variant: "kb" | "scoring";
  catalog: RuleCatalogItem[];
  presets: PresetItem[];
  initializing: boolean;
  onSelectView: (view: TopView) => void;
};

function RuleIndex({ catalog }: { catalog: RuleCatalogItem[] }) {
  const [domain, setDomain] = useState<string>("all");
  const rules = catalog.filter(r => domain === "all" || r.domain === domain);
  return (
    <div className="grid items-start gap-6 lg:grid-cols-[230px_1fr]">
      <nav aria-label="风险领域" className="grid grid-cols-2 gap-1 sm:grid-cols-3 lg:grid-cols-1">
        {["all", ...DOMAIN_ORDER].map(key => (
          <button key={key} type="button" aria-pressed={domain === key} onClick={() => setDomain(key)}
            className={`flex items-center gap-2 rounded-lg px-3 py-3 text-left text-[14px] font-medium ${domain === key ?
              "bg-[#ddf4ff] text-[#075ebf]" : "text-[#44566a] hover:bg-[#eaeef2]"}`}>
            {key === "all" ? <Library size={15} /> : <DomainIcon domain={key} />}{DOMAIN_LABELS[key] ?? "全部规则"}
            <span className="ml-auto font-mono">{catalog.filter(r => key === "all" || r.domain === key).length}</span>
          </button>
        ))}
      </nav>
      <div className="divide-y divide-[#e4eaf0] rounded-xl border border-[#d0d7de] bg-white">
        {rules.map(rule => (
          <details key={rule.rule_id} className="group">
            <summary className="flex cursor-pointer list-none items-center gap-3 px-5 py-4 hover:bg-[#f7faff]">
              <SeverityPill severity={rule.severity} />
              <strong className="text-[15px]">{rule.name}</strong>
              {rule.gatekeeper && <span className="shrink-0 text-[12px] font-semibold text-[#b4232a]">红线</span>}
              <ChevronDown size={16} className="ml-auto shrink-0 group-open:rotate-180" />
            </summary>
            <div className="space-y-2 px-5 pb-5 leading-relaxed text-[#45576b]">
              <p>{rule.definition?.trigger || rule.rationale?.observed_problem || rule.definition?.finding}</p>
              <p><strong>复核建议　</strong>{rule.suggested_action}</p>
              <p className="text-[13px] break-all">{rule.domain_label} · 默认权重 {rule.default_weight} · {rule.rule_id}</p>
            </div>
          </details>
        ))}
        {!rules.length && <p className="p-5">暂无可展示的规则。</p>}
      </div>
    </div>
  );
}

function StrategyComparison({ presets }: { presets: PresetItem[] }) {
  return (
    <div className="overflow-hidden rounded-xl border border-[#d0d7de] bg-white">
      <div className="grid gap-6 bg-[#101b2b] p-6 text-white md:grid-cols-2">
        <div>
          <h2 className="text-[17px] font-semibold">从命中规则到复核分数</h2>
          <p className="mt-3 font-mono text-[17px] text-[#9dd7ff]">S = round(100 × (1 − e<sup>−W / 12</sup>))</p>
          <p className="mt-2 leading-relaxed text-[#cfdaea]">W 是命中规则的权重之和。同一规则命中多次只计一次。常数 12 控制得分趋近 100 的速度。</p>
        </div>
        <div>
          <h2 className="text-[17px] font-semibold">从分数到复核顺序</h2>
          <p className="mt-3 leading-relaxed text-[#cfdaea]">达到下表相应阈值时，等级从常规提升至建议复核或优先复核。触发红线（Gatekeeper）会直接进入优先复核，分数保持不变。</p>
        </div>
      </div>
      {presets.length ? <div className="overflow-x-auto">
        <table className="w-full min-w-[650px] text-left text-[14px]">
          <thead className="bg-[#f6f8fa] text-[#526478]">
            <tr>{["审查策略", "启用规则", "建议复核", "优先复核"].map(label =>
              <th key={label} className="px-5 py-3 whitespace-nowrap">{label}</th>)}</tr>
          </thead>
          <tbody>
            {presets.map(preset => (
              <tr key={preset.preset} className="border-t border-[#dbe4ee]">
                <th className="px-5 py-4 font-semibold">{preset.name}
                  <p className="mt-1 max-w-[570px] text-[13px] leading-relaxed font-normal text-[#526478]">{preset.description}</p>
                </th>
                <td className="px-5 font-mono">{preset.enabled_rules.length}</td>
                <td className="px-5 font-mono">{preset.thresholds.medium}</td>
                <td className="px-5 font-mono font-bold">{preset.thresholds.high}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div> : <p className="p-5">暂无可对比的策略。</p>}
    </div>
  );
}

export function ModuleOverview({ variant, catalog, presets, initializing, onSelectView }: Props) {
  const kb = variant === "kb";
  return (
    <main className="mx-auto w-full max-w-[1160px] px-5 py-9 text-[#14243a] sm:px-8">
      <div className="mb-7 flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-[26px] font-bold">{kb ? "规则知识库" : "评分模型与策略"}</h1>
          <p className="mt-2 text-[15px] text-[#526478]">{kb ?
            "选择风险领域，展开规则查看判定依据与复核建议。标记为红线的规则可触发优先复核。" :
            "不同场景采用不同的规则范围和复核阈值。可在工作台的评分策略中切换并重算。"}</p>
        </div>
        <button type="button" onClick={() => onSelectView(kb ? "scoring" : "workbench")}
          className="inline-flex items-center gap-2 font-semibold text-[#0969da] hover:underline">
          {kb ? "了解评分策略" : "进入审查工作台"} <ArrowRight size={16} />
        </button>
      </div>
      {initializing ? <p role="status">正在加载…</p> : kb ? <RuleIndex catalog={catalog} /> : <StrategyComparison presets={presets} />}
    </main>
  );
}
