"use client";

import { useEffect, useMemo, useState } from "react";
import { ArrowRight, BookOpen, FileSearch, FolderGit2, Gauge, GitCompareArrows, GitPullRequest, ShieldCheck } from "lucide-react";
import { fetchSampleReport } from "@/lib/api";
import { groupFindingsByRuleAndFile } from "@/lib/evidence-groups";
import { riskLabel, ruleLabel, shortSha } from "@/lib/formatters";
import type { WorkbenchState } from "@/hooks/useWorkbench";
import type { Evidence, SampleReport } from "@/types/audit";
import { ReportPreview, reportLabel } from "./ReportPreview";

const steps = [
  { label: "提取变更", icon: GitCompareArrows, title: "哪些文件发生了变化？",
    detail: "本地审查通过 Git 三点比较，从共同祖先到目标分支提取变更。内置案例直接读取已保存的 PR 差异。", action: "进入审查工作台" },
  { label: "匹配规则", icon: BookOpen, title: "哪些改动需要复核？",
    detail: "系统解析 Python 抽象语法树（AST），按项目依赖自动激活适用规则包，结合框架基类、类型注解与迁移结构逐条判断。同一规则可以对应多处代码。", action: "浏览规则知识库" },
  { label: "计算优先级", icon: Gauge, title: "为什么得到这个分数？",
    detail: "每条命中规则只累计一次权重，分数随总权重增加逐渐趋近 100。命中红线（Gatekeeper）时，即使分数偏低也会优先复核。", action: "了解评分策略" },
  { label: "复核证据", icon: FileSearch, title: "下一步检查什么？",
    detail: "对照原始代码和复核建议，确认风险是否成立。可在工作台导出 Markdown 或 JSON 报告，保留本次判断依据。", action: "打开审查报告" },
];

type Props = Pick<WorkbenchState, "catalogMap" | "presets" | "dataset" | "datasetPreset" | "initializing" |
  "unavailable" | "busy" | "report" | "openView" | "openPreview" | "locateEvidence"> & {
  onLocal: () => void;
};

export function IntroPage({ catalogMap, presets, dataset, datasetPreset, initializing, unavailable,
  busy, report, openView, openPreview, locateEvidence, onLocal }: Props) {
  const [step, setStep] = useState(0);
  const [preview, setPreview] = useState<SampleReport | null>(null);
  const [failed, setFailed] = useState(false);
  const sample = dataset?.prs.find(p => p.status === "ok" && p.pr_number === dataset.default_pr_number)
    ?? dataset?.prs.find(p => p.status === "ok");
  const pr = sample?.pr_number;

  // Inspecting the example must not initialize the workbench or reset an edited policy.
  useEffect(() => {
    if (report || busy || !pr || failed || preview) return;
    let cancelled = false;
    fetchSampleReport(pr, datasetPreset).then(
      data => { if (!cancelled) setPreview(data); },
      () => { if (!cancelled) setFailed(true); },
    );
    return () => { cancelled = true; };
  }, [pr, datasetPreset, report, busy, failed, preview]);

  const current = busy ? null : report ?? preview;
  const groups = useMemo(() => current ? groupFindingsByRuleAndFile(current, catalogMap) : [], [current, catalogMap]);
  const priority = groups.find(g => g.firstEvidence?.lines?.length) ?? groups[0];
  const name = priority ? ruleLabel(priority.ruleId, catalogMap) : "";
  const stats = [
    ["活跃规则", unavailable.includes("规则目录") ? null : catalogMap.size],
    ["风险领域", unavailable.includes("规则目录") ? null : new Set([...catalogMap.values()].map(r => r.domain)).size],
    ["审查策略", unavailable.includes("评分策略") ? null : presets.length],
    ["开源 PR 案例", dataset?.counts.analyzable],
  ];
  const selected = steps[step];

  function open(evidence?: Evidence) {
    if (report) {
      if (evidence) locateEvidence(evidence);
      else openView("workbench");
    } else if (preview) {
      void openPreview(preview, evidence);
    }
  }

  return (
    <main className="flex-1 bg-white text-[#14243a]">
      <section className="relative isolate border-b border-[#dbe4ee] bg-linear-to-r from-white to-[#eef6ff]">
        <div aria-hidden className="absolute inset-y-0 right-0 -z-10 w-3/5 opacity-50 [background-image:radial-gradient(#aac2dc_1px,transparent_1px)] [background-size:18px_18px] [mask-image:linear-gradient(to_right,transparent,black)]" />
        <div className="mx-auto grid max-w-[1160px] items-center gap-8 px-5 py-10 sm:px-8 lg:grid-cols-[1fr_1.02fr] lg:gap-14 lg:py-14">
          <div>
            <div className="mb-4 flex items-center gap-2 text-[13px] font-semibold text-[#0960bd]">
              <ShieldCheck size={17} /> Python · Django / DRF · FastAPI 全栈
            </div>
            <h1 className="text-[clamp(30px,3.15vw,44px)] leading-[1.28] font-bold tracking-tight">
              合并前，先看<br />最值得复核的代码
            </h1>
            <p className="mt-4 max-w-[460px] text-[16px] leading-[1.85] text-[#45576b]">
              从分支差异中识别权限降级、破坏性迁移和接口变更。按风险排出审查顺序，直接定位到相关代码行。
            </p>
            <div className="mt-7 flex flex-wrap items-center gap-3 text-[14px] font-semibold">
              <button type="button" disabled={!current} onClick={() => open()}
                className="inline-flex items-center gap-2 rounded-lg bg-[#1a7f37] px-5 py-3 text-white shadow-xs hover:bg-[#166b30]">
                <GitPullRequest size={17} />{report ? "继续审查" : "体验真实案例"} <ArrowRight size={16} />
              </button>
              <button type="button" disabled={busy || initializing} onClick={onLocal}
                className="inline-flex items-center gap-2 rounded-lg border border-[#c5d0dc] bg-white px-5 py-3 shadow-xs hover:bg-[#f6f8fa]">
                <FolderGit2 size={17} /> 审查本地仓库
              </button>
            </div>
          </div>

          {current ? <ReportPreview report={current} group={priority} ruleName={name} onOpen={open} /> : (
            <div role="status" className="grid min-h-[300px] place-content-center rounded-2xl bg-[#101b2b] text-center text-[#d9e5f5]">
              {failed ? <>案例预览加载失败<button className="mt-3 underline" onClick={() => setFailed(false)}>重新加载</button></> :
                initializing || busy || pr ? "正在读取审查报告…" : "暂无可预览的案例"}
            </div>
          )}
        </div>
      </section>

      <div className="mx-auto max-w-[1160px] px-5 sm:px-8">
        <dl className="grid grid-cols-2 gap-y-4 divide-x divide-[#dde5ed] border-b border-[#dde5ed] py-6 sm:grid-cols-4">
          {stats.map(([label, count]) => (
            <div key={label} className="flex flex-wrap items-baseline justify-center gap-x-3">
              <dt className="text-[14px] text-[#516276]">{label}</dt>
              <dd className="order-first text-[26px] leading-tight font-bold tabular-nums">{initializing ? "…" : count ?? "—"}</dd>
            </div>
          ))}
        </dl>
        <div className="flex flex-wrap items-center justify-between gap-2 border-b border-[#dde5ed] py-3 text-[13px] text-[#526478]">
          <span>全部 57 条活跃规则均通过 183 条基准测试用例，并在 6 个开源仓库共 480 笔 PR（DRF 240 + FastAPI 240）上完成验证。</span>
          <button
            type="button"
            onClick={() => openView("evaluation")}
            className="inline-flex items-center gap-1 font-semibold text-[#0969da] hover:underline"
          >
            查看验证方案与评测结果 <ArrowRight size={14} />
          </button>
        </div>
        <section className="py-10">
          <div className="mb-5 flex flex-wrap items-center justify-between gap-2">
            <h2 className="text-[23px] font-bold tracking-tight">从代码变更到复核建议</h2>
            {current && <span className="truncate text-[13px] text-[#526478]">{report ? "当前审查" : "示例"} · {reportLabel(current)}</span>}
          </div>
          <div className="grid grid-cols-2 gap-1 sm:grid-cols-4" role="group" aria-label="审查步骤">
            {steps.map(({ label, icon: Icon }, i) => (
              <button type="button" key={label} aria-pressed={i === step} aria-controls="step-detail" onClick={() => setStep(i)}
                className={`flex items-center justify-center gap-2 rounded-t-lg border-b-2 py-4 text-[15px] font-semibold transition-colors ${i === step ?
                  "border-[#0969da] bg-[#edf6ff] text-[#075ebf]" : "border-[#dbe4ee] text-[#485b70] hover:bg-[#f6f8fa]"}`}>
                <span className="mr-1 hidden font-mono text-[12px] opacity-75 sm:inline">0{i + 1}</span>
                <Icon size={17} /> {label}
              </button>
            ))}
          </div>
          <div id="step-detail" aria-live="polite" className="grid items-center gap-6 border-b border-[#dbe4ee] py-7 lg:grid-cols-2 lg:gap-14">
            <div>
              <h3 className="text-[18px] font-semibold">{selected.title}</h3>
              <p className="mt-2 text-[15px] leading-[1.8] text-[#526478]">{selected.detail}</p>
              {(current || step === 1 || step === 2) && (
                <button type="button" className="mt-4 inline-flex items-center gap-1.5 font-semibold text-[#0969da] hover:underline"
                  onClick={() => step === 1 ? openView("kb") : step === 2 ? openView("scoring") : open()}>
                  {selected.action}<ArrowRight size={15} />
                </button>
              )}
            </div>
            {current && (
              <div className="min-w-0 space-y-3 rounded-xl bg-[#f4f7fa] p-5 text-[14px] leading-relaxed">
                {step === 0 && <>
                  <div className="flex flex-wrap items-center gap-3 font-mono">
                    <GitCompareArrows size={17} />{shortSha(current.base_sha)} → {shortSha(current.head_sha)}
                    <span className="text-[#1a7f37]">+{current.summary.additions}</span>
                    <span className="text-[#cf222e]">−{current.summary.deletions}</span>
                  </div>
                  <p>共变更 <b>{current.summary.files_changed}</b> 个文件，其中业务文件 <b>{current.summary.business_files}</b> 个，测试文件 <b>{current.summary.test_files}</b> 个。</p>
                  {priority?.firstEvidence?.path && <code className="block text-[13px] break-all text-[#53657a]">{priority.firstEvidence.path}</code>}
                </>}
                {step === 1 && <>
                  {priority && <><strong>{name} · {priority.totalEvidence} 处证据</strong><p>{priority.message}</p></>}
                  {current.rule_outcomes?.length ? <div className="flex flex-wrap gap-x-4">
                    {(["Hit", "NotFound", "Unanalyzed"] as const).map((state, i) =>
                      <span key={state}>{["命中", "未发现", "无法分析"][i]} <b>{current.rule_outcomes?.filter(r => r.state === state).length}</b></span>)}
                  </div> : <span>本次报告未记录完整的规则判定。</span>}
                </>}
                {step === 2 && <>
                  <strong>{current.score_basis.matched_rule_ids.length} 条规则 · 累计权重 {current.score_basis.earned_points} → {current.score} 分</strong>
                  <p>优先复核阈值 {current.score_basis.configuration.thresholds.high} 分，本次为「{riskLabel(current.risk_level)}」。</p>
                  {current.score_basis.gatekeeper_lift && <p className="text-[#b4232a]">{current.score >= current.score_basis.configuration.thresholds.high ?
                    "已达到优先复核阈值，同时命中红线。" : "分数未达阈值，红线规则将等级提升至优先复核。"}</p>}
                </>}
                {step === 3 && <>
                  <strong>{name || "核对本次未覆盖的变更"}</strong>
                  <p>{priority?.suggestedAction || "请结合业务上下文进行人工复核。"}</p>
                  {priority?.files.flatMap(f => f.entries).filter(e => e.firstLine != null).slice(0, 3).map(entry => (
                    <button key={`${entry.findingIndex}-${entry.evidenceIndex}`} type="button" onClick={() => open(entry.evidence)}
                      className="flex w-full items-center gap-2 text-left font-mono text-[13px] text-[#0969da] hover:underline">
                      <span className="truncate">{entry.resolvedPath.split("/").pop()}</span>
                      <span className="shrink-0">L{entry.firstLine}</span><ArrowRight size={14} />
                    </button>
                  ))}
                </>}
              </div>
            )}
          </div>
          <p className="mt-5 text-[13px] leading-relaxed text-[#526478]">本地分析只读，不切换分支。规则按三态原则区分命中（Hit）、未发现（NotFound）和无法分析（Unanalyzed，含本次未涉及检查对象与静态分析边界），均不作为全局安全证明。</p>
        </section>
      </div>
    </main>
  );
}
