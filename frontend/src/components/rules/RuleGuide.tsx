import { useState } from "react";
import { ArrowUpRight, Check, Copy, FileCode2, Info } from "lucide-react";
import type { RuleCatalogItem } from "@/types/audit";
import examples from "@/lib/rule-examples.json";
import type { RuleGuide } from "@/lib/rule-guides";

export const stages: Record<string, string> = {
  draft: "草稿", registered: "已登记", implemented: "已实现", validated: "已验证",
};

const stageHelp: Record<string, string> = {
  draft: "检测方案仍在设计中。",
  registered: "已登记规则定义。",
  implemented: "已有检测逻辑，尚未标记为完成实证验证。",
  validated: "这条规则已通过标准样例测试。验证的是规则本身，本次告警仍需人工确认。",
};

export function RuleIdentity({ rule }: { rule: RuleCatalogItem }) {
  const [message, setMessage] = useState("");
  async function copy() {
    try {
      await navigator.clipboard.writeText(rule.rule_id);
      setMessage("已复制");
    } catch {
      setMessage("请选中编号手动复制");
    }
  }
  return <div className="relative mt-1 flex flex-wrap items-center gap-x-3 gap-y-1 text-xs text-[#59636e]">
    <div className="flex min-w-0 items-center gap-1">
      <code className="break-all select-all">{rule.rule_id}</code>
      <button aria-label="复制规则 ID" title="复制规则 ID" onClick={copy} onBlur={() => setMessage("")}
        className="shrink-0 rounded p-1 hover:bg-[#ddf4ff] hover:text-[#0969da]">
        {message === "已复制" ? <Check size={14} /> : <Copy size={14} />}
      </button>
      <span role="status">{message}</span>
    </div>
    <span className="group inline-flex cursor-help items-center gap-1" tabIndex={0} aria-describedby="rule-stage-help">
      {stages[rule.lifecycle] ?? rule.lifecycle} · {rule.version} <Info size={13} />
      <span id="rule-stage-help" role="tooltip" className="invisible absolute top-full left-0 z-10 mt-1 w-56 rounded-md bg-[#24292f] p-3 leading-5 text-white shadow-lg group-hover:visible group-focus:visible">
        {stageHelp[rule.lifecycle]} 当前规则定义版本为 {rule.version}。
      </span>
    </span>
  </div>;
}

type Example = { path: string; lines: string[] };
function Diff({ hit, files, caption }: { hit: boolean; files: Example[]; caption: string }) {
  return <section className="min-w-0 overflow-hidden rounded-lg border border-[#d0d7de]">
    <div className="flex flex-wrap items-center justify-between gap-1 border-b border-[#d8dee4] bg-[#f6f8fa] px-3 py-2">
      <h3 className={`text-[13px] font-semibold ${hit ? "text-[#b4232a]" : "text-[#1a7f37]"}`}>{hit ? "会触发" : "不会触发"}</h3>
      <span className="mr-auto text-[13px] font-medium text-[#37475b]">· {caption}</span>
    </div>
    {files.map(file => <div key={file.path}>
      <p className="flex items-center gap-1 px-3 pt-1.5 text-[11px] leading-4 text-[#59636e]"><FileCode2 size={12} />{file.path}</p>
      <pre className="py-1.5 font-mono text-xs leading-5 whitespace-pre-wrap" aria-label={file.path}>
        {file.lines.map((line, index) => <code key={index} className={`grid grid-cols-[1rem_minmax(0,1fr)] px-2 ${line[0] === "+" ? "bg-[#dafbe1]" : line[0] === "-" ? "bg-[#ffebe9]" : ""}`}>
          <span className="select-none">{line[0]}</span><span className="[overflow-wrap:anywhere]">{line.slice(1)}</span>
        </code>)}
      </pre>
    </div>)}
  </section>;
}

export function Examples({ ruleId, guide }: { ruleId: string; guide: RuleGuide }) {
  const pair = examples[ruleId as keyof typeof examples];
  if (!pair) return null;
  return <section>
    <div className="mb-2 flex flex-wrap items-center justify-between gap-1">
      <h3 className="text-[15px] font-semibold">代码示例</h3>
      <span className="text-xs text-[#59636e]">测试用例节选　<span className="text-[#1a7f37]">+ 新增</span>　<span className="text-[#b4232a]">− 删除</span></span>
    </div>
    <div className="grid gap-3 md:grid-cols-2">
      <Diff hit files={pair.hit} caption={guide.captions[0]} />
      <Diff hit={false} files={pair.miss} caption={guide.captions[1]} />
    </div>
  </section>;
}

export function ReviewSteps({ guide }: { guide: RuleGuide }) {
  return <section className="rounded-lg border border-[#b6d8fc] bg-[#f3f8ff] px-4 py-3">
    <h3 className="mb-1.5 font-semibold text-[#14243a]">收到告警，先查这两项</h3>
    {guide.review.map(step => <label key={step} className="flex cursor-pointer items-start gap-2 py-0.5">
      <input className="peer mt-1.5 size-3.5 shrink-0 accent-[#0969da]" type="checkbox" />
      <span className="peer-checked:text-[#59636e] peer-checked:line-through">{step}</span>
    </label>)}
  </section>;
}

export function Conditions({ guide }: { guide: RuleGuide }) {
  return <section>
    <div className="grid gap-4 md:grid-cols-2">
      {([["什么改动会触发", guide.hit], ["哪些改动不会触发", guide.miss]] as const).map(([title, items]) =>
        <div key={title}>
          <h3 className="mb-1.5 font-semibold text-[#14243a]">{title}</h3>
          <ul className="list-disc space-y-1 pl-5 marker:text-[#63758a]">{items.map(item => <li key={item}>{item}</li>)}</ul>
        </div>)}
    </div>
    <p className="mt-3 flex items-start gap-2 rounded-md bg-[#f6f8fa] px-3 py-2 text-[13px] text-[#526478]">
      <Info size={15} className="mt-1 shrink-0" /><span><strong>还需人工确认　</strong>{guide.limit}</span>
    </p>
  </section>;
}

export function RelatedRules({ rules, onSelect }: { rules: RuleCatalogItem[]; onSelect: (id: string) => void }) {
  if (!rules.length) return null;
  return <nav aria-label="相关规则" className="flex flex-wrap items-center gap-2 text-[13px]">
    <strong>相关规则</strong>
    {rules.map(r => <button key={r.rule_id} onClick={() => onSelect(r.rule_id)} title={r.rule_id}
      className="inline-flex items-center gap-1 rounded-full border border-[#b6d8fc] bg-[#f0f7ff] px-3 py-1 text-[#075ebf] hover:underline">
      {r.name} <ArrowUpRight size={14} />
    </button>)}
  </nav>;
}
