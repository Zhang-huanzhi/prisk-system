"use client";

import { useMemo, useRef, useState } from "react";
import { ArrowRight, Calculator, FolderGit2, GitPullRequest, Sliders, X } from "lucide-react";
import { analyzeBranchApi, fetchSampleReport } from "@/lib/api";
import { resolveReportPackInfo, shortRepoName } from "@/lib/formatters";
import { emptyFilters } from "@/lib/rule-browser";
import {
  buildReportBreakdown,
  buildSandboxBreakdown,
  pickGatekeeperShowcasePrs,
  SATURATION_ANCHOR,
  type SandboxSelection,
} from "@/lib/scoring-model";
import type { WorkbenchState } from "@/hooks/useWorkbench";
import type { AuditConfigRequest, PresetItem, Report, SampleReport } from "@/types/audit";
import { GatekeeperSection } from "./GatekeeperSection";
import { PresetComparePanel } from "./PresetComparePanel";
import { SaturationCurveChart } from "./SaturationCurveChart";
import { ScoreBreakdownCard } from "./ScoreBreakdownCard";
import { ScoringSandbox } from "./ScoringSandbox";

type Props = {
  wb: WorkbenchState;
};

const DEFAULT_SANDBOX_SELECTIONS: SandboxSelection[] = [
  { ruleId: "code.deep_control_flow", occurrences: 32 },
  { ruleId: "data.django_destructive_migration", occurrences: 2 },
  { ruleId: "code.swallowed_exception", occurrences: 1 },
];

function reportTitleTag(report: Report): string {
  if (report.pr_number != null) {
    const repo = shortRepoName(report.repo);
    return repo ? `${repo} #${report.pr_number}` : `PR #${report.pr_number}`;
  }
  if (report.base_ref && report.head_ref) {
    return `${report.base_ref} … ${report.head_ref}`;
  }
  return report.title || "当前审查报告";
}

export function ScoringModelPage({ wb }: Props) {
  const {
    initializing,
    unavailable,
    presets,
    catalog,
    catalogMap,
    dataset,
    report,
    mode,
    project,
    baseRef,
    headRef,
    activePr,
    isDirty,
    busy,
    openView,
    openPreview,
    browseRules,
    locateEvidence,
    selectAndApplyPreset,
  } = wb;

  const [tabMode, setTabMode] = useState<"report" | "sandbox" | null>(null);
  const [showcaseReport, setShowcaseReport] = useState<SampleReport | null>(null);
  const [showcaseLoadingPr, setShowcaseLoadingPr] = useState<number | null>(null);
  const [showcaseError, setShowcaseError] = useState("");

  const [previewState, setPreviewState] = useState<{
    baselineKey: string;
    preset: PresetItem;
    report: Report;
  } | null>(null);
  const [previewLoading, setPreviewLoading] = useState<{
    baselineKey: string;
    presetId: string;
  } | null>(null);
  const [previewErrorState, setPreviewErrorState] = useState<{
    baselineKey: string;
    message: string;
  } | null>(null);
  const previewReqId = useRef(0);
  const showcaseReqId = useRef(0);

  const [sandboxPresetId, setSandboxPresetId] = useState<string>("balanced");
  const [sandboxSelections, setSandboxSelections] = useState<SandboxSelection[]>(
    DEFAULT_SANDBOX_SELECTIONS,
  );

  const activeBaselineReport: Report | null = showcaseReport ?? report;
  const baselineKey = activeBaselineReport
    ? `${activeBaselineReport.pr_number ?? ""}|${activeBaselineReport.base_sha ?? ""}|${activeBaselineReport.head_sha ?? ""}|${activeBaselineReport.config_snapshot?.config_digest ?? ""}`
    : "none";

  const previewPreset =
    previewState?.baselineKey === baselineKey ? previewState.preset : null;
  const previewReport =
    previewState?.baselineKey === baselineKey ? previewState.report : null;
  const previewLoadingId =
    previewLoading?.baselineKey === baselineKey ? previewLoading.presetId : null;
  const previewError =
    previewErrorState?.baselineKey === baselineKey ? previewErrorState.message : "";

  const effectiveMode: "report" | "sandbox" =
    activeBaselineReport ? (tabMode ?? "report") : "sandbox";

  const balancedPreset = useMemo(
    () => presets.find((p) => p.preset === "balanced") ?? presets[0] ?? null,
    [presets],
  );

  const activeSandboxPreset = useMemo(
    () => presets.find((p) => p.preset === sandboxPresetId) ?? balancedPreset,
    [presets, sandboxPresetId, balancedPreset],
  );

  const gatekeeperRules = useMemo(
    () => catalog.filter((item) => item.gatekeeper),
    [catalog],
  );

  const showcasePrs = useMemo(
    () => pickGatekeeperShowcasePrs(dataset, balancedPreset?.thresholds.high ?? 65),
    [dataset, balancedPreset],
  );

  const activeBreakdown = useMemo(() => {
    if (effectiveMode === "report" && activeBaselineReport) {
      return buildReportBreakdown(activeBaselineReport, catalogMap);
    }
    if (activeSandboxPreset) {
      return buildSandboxBreakdown({
        preset: activeSandboxPreset,
        selections: sandboxSelections,
        catalogMap,
      });
    }
    return null;
  }, [effectiveMode, activeBaselineReport, activeSandboxPreset, sandboxSelections, catalogMap]);

  const previewBreakdown = useMemo(
    () => (effectiveMode === "report" && previewReport ? buildReportBreakdown(previewReport, catalogMap) : null),
    [effectiveMode, previewReport, catalogMap],
  );

  const handlePreviewShowcasePr = async (prNumber: number) => {
    const id = ++showcaseReqId.current;
    setShowcaseLoadingPr(prNumber);
    setShowcaseError("");
    try {
      const data = await fetchSampleReport(prNumber, "balanced");
      if (id !== showcaseReqId.current) return;
      setShowcaseReport(data);
      setTabMode("report");
    } catch (cause) {
      if (id !== showcaseReqId.current) return;
      setShowcaseError(cause instanceof Error ? cause.message : `加载案例 #${prNumber} 失败`);
    } finally {
      if (id === showcaseReqId.current) setShowcaseLoadingPr(null);
    }
  };

  const handlePreviewPreset = async (target: PresetItem) => {
    if (!activeBaselineReport) return;
    const reqKey = baselineKey;
    const id = ++previewReqId.current;
    setPreviewLoading({ baselineKey: reqKey, presetId: target.preset });
    setPreviewErrorState(null);
    try {
      let nextReport: Report;
      if (showcaseReport) {
        nextReport = await fetchSampleReport(showcaseReport.pr_number, target.preset);
      } else if (mode === "sample" && activePr !== null) {
        nextReport = await fetchSampleReport(activePr, target.preset);
      } else if (mode === "project" && project && baseRef && headRef) {
        const packInfo = resolveReportPackInfo(activeBaselineReport);
        const previewConfig: AuditConfigRequest = { preset: target.preset };
        if (packInfo.source === "cli_or_api" && packInfo.activePacks.length > 0) {
          previewConfig.packs = packInfo.activePacks;
        }
        nextReport = await analyzeBranchApi({
          project_id: project.project_id,
          base_ref: baseRef,
          head_ref: headRef,
          config: previewConfig,
          refresh: false,
        });
      } else {
        throw new Error("当前没有可用于策略对照的审查对象。");
      }
      if (id !== previewReqId.current) return;
      setPreviewState({ baselineKey: reqKey, preset: target, report: nextReport });
      setTabMode("report");
    } catch (cause) {
      if (id !== previewReqId.current) return;
      setPreviewErrorState({
        baselineKey: reqKey,
        message: cause instanceof Error ? cause.message : "策略预览失败",
      });
    } finally {
      if (id === previewReqId.current) setPreviewLoading(null);
    }
  };

  const handleApplyPreset = async (target: PresetItem) => {
    await selectAndApplyPreset(target, { keepView: true });
    setPreviewState(null);
    setPreviewErrorState(null);
  };

  const baselineLabel = activeBaselineReport
    ? `${activeBaselineReport.config_snapshot?.preset_name ?? activeBaselineReport.score_basis.configuration.preset ?? "当前策略"}${activeBaselineReport.config_snapshot?.customized ? "（定制）" : ""}`
    : "";

  const isShowcaseMode = showcaseReport !== null;

  return (
    <main className="mx-auto w-full max-w-[1220px] space-y-6 px-4 py-7 text-[#14243a] sm:px-8">
      {/* Page Header */}
      <header className="flex flex-wrap items-start justify-between gap-4">
        <div>
          <h1 className="text-[26px] font-bold tracking-tight">评分模型与策略</h1>
          <p className="mt-1.5 max-w-[740px] text-sm leading-relaxed text-[#526478]">
            复核分是用于排列人工审查顺序的启发式优先级，而非缺陷概率。同一规则多处命中只计一次权重，再经指数饱和函数映射至 0–100，命中红线（Gatekeeper）直接抬升复核等级但不改变统计分。
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-2">
          <button
            type="button"
            onClick={() => openView("workbench")}
            className="inline-flex items-center gap-1.5 rounded-lg border border-[#d0d7de] bg-white px-3.5 py-2 text-sm font-semibold text-[#0969da] hover:bg-[#edf6ff]"
          >
            {report ? "返回代码审查工作台" : "进入代码审查工作台"} <ArrowRight size={15} />
          </button>
        </div>
      </header>

      {wb.notice && (
        <div
          role="status"
          className="flex flex-wrap items-center justify-between gap-2 rounded-lg border border-[#4ac26b] bg-[#dafbe1] px-4 py-2.5 text-xs font-medium text-[#1a7f37]"
        >
          <span>{wb.notice}</span>
          {report && (
            <button
              type="button"
              onClick={() => openView("workbench")}
              className="font-semibold underline"
            >
              回到工作台查看更新后的报告
            </button>
          )}
        </div>
      )}

      {showcaseError && (
        <div role="alert" className="rounded-lg border border-[#ff8182] bg-[#ffebe9] px-4 py-2.5 text-xs text-[#b4232a]">
          {showcaseError}
        </div>
      )}

      {initializing ? (
        <p role="status" className="text-sm text-[#526478]">
          正在加载评分策略与规则目录…
        </p>
      ) : unavailable.includes("评分策略") ? (
        <div role="alert" className="rounded-xl border border-[#d0d7de] bg-white p-6 text-sm text-[#526478]">
          评分策略加载失败，请检查本地服务后刷新页面。
        </div>
      ) : (
        <>
          {/* Context & Mode Switcher Bar */}
          <div className="flex flex-wrap items-center justify-between gap-3 rounded-xl border border-[#d0d7de] bg-white px-4 py-3">
            <div className="flex flex-wrap items-center gap-2 text-xs">
              {activeBaselineReport ? (
                <>
                  <span className="inline-flex items-center gap-1.5 font-semibold text-[#14243a]">
                    {activeBaselineReport.pr_number != null ? (
                      <GitPullRequest size={14} className="text-[#0969da]" />
                    ) : (
                      <FolderGit2 size={14} className="text-[#0969da]" />
                    )}
                    {isShowcaseMode ? "红线示例预览（未改动工作台）：" : "当前审查对象："}
                    <span>{reportTitleTag(activeBaselineReport)}</span>
                  </span>
                  <span className="rounded-full bg-[#f1f3f5] px-2 py-0.5 text-[#526478]">
                    {baselineLabel}
                  </span>
                  {isShowcaseMode && (
                    <>
                      <button
                        type="button"
                        onClick={() => void openPreview(showcaseReport)}
                        className="font-semibold text-[#0969da] hover:underline"
                      >
                        在工作台打开此案例
                      </button>
                      <button
                        type="button"
                        onClick={() => setShowcaseReport(null)}
                        className="inline-flex items-center gap-0.5 text-[#59636e] hover:text-[#1f2328]"
                      >
                        <X size={12} /> 退出示例预览
                      </button>
                    </>
                  )}
                </>
              ) : (
                <span className="text-[#526478]">
                  当前未载入审查报告，正在使用交互试算沙盒；也可在下方红线机制区一键预览内置真实案例。
                </span>
              )}
            </div>

            <div className="inline-flex rounded-lg border border-[#d0d7de] bg-[#f6f8fa] p-0.5 text-xs font-medium">
              <button
                type="button"
                disabled={!activeBaselineReport}
                onClick={() => setTabMode("report")}
                className={`inline-flex items-center gap-1.5 rounded-md px-3 py-1.5 transition ${
                  effectiveMode === "report"
                    ? "bg-white text-[#0969da] shadow-2xs"
                    : "text-[#526478] hover:text-[#14243a] disabled:cursor-not-allowed disabled:opacity-45"
                }`}
              >
                <Calculator size={13} />
                {isShowcaseMode ? "示例算分拆解" : "当前报告算分"}
              </button>
              <button
                type="button"
                onClick={() => setTabMode("sandbox")}
                className={`inline-flex items-center gap-1.5 rounded-md px-3 py-1.5 transition ${
                  effectiveMode === "sandbox"
                    ? "bg-white text-[#0969da] shadow-2xs"
                    : "text-[#526478] hover:text-[#14243a]"
                }`}
              >
                <Sliders size={13} /> 交互试算
              </button>
            </div>
          </div>

          {/* 1. Saturation Curve */}
          <SaturationCurveChart
            anchor={activeBreakdown?.anchor ?? SATURATION_ANCHOR}
            thresholds={activeBreakdown?.thresholds ?? balancedPreset?.thresholds ?? { medium: 30, high: 65 }}
            primaryPoint={
              activeBreakdown
                ? {
                    weight: activeBreakdown.earnedPoints,
                    score: activeBreakdown.score,
                    label:
                      effectiveMode === "sandbox"
                        ? "试算结果"
                        : isShowcaseMode
                          ? `示例 #${showcaseReport.pr_number}`
                          : "当前报告",
                    gatekeeperCase: activeBreakdown.gatekeeperCase,
                  }
                : null
            }
            comparePoint={
              previewBreakdown && previewPreset
                ? {
                    weight: previewBreakdown.earnedPoints,
                    score: previewBreakdown.score,
                    label: `预览 · ${previewPreset.name}`,
                    gatekeeperCase: previewBreakdown.gatekeeperCase,
                  }
                : null
            }
            compareThresholds={previewBreakdown?.thresholds ?? null}
          />

          {/* 2. White-box Breakdown (and Sandbox Controls in sandbox mode) */}
          {activeBreakdown && (
            <ScoreBreakdownCard
              breakdown={activeBreakdown}
              variant="full"
              modeLabel={
                effectiveMode === "sandbox"
                  ? "交互试算"
                  : isShowcaseMode
                    ? `示例预览 #${showcaseReport.pr_number}`
                    : "当前报告"
              }
              onOpenRule={(ruleId) => browseRules(ruleId, emptyFilters)}
              onLocateEvidence={
                effectiveMode === "report"
                  ? (ev) => {
                      if (showcaseReport) {
                        void openPreview(showcaseReport, ev);
                      } else {
                        locateEvidence(ev);
                      }
                    }
                  : undefined
              }
            />
          )}

          {effectiveMode === "sandbox" && (
            <ScoringSandbox
              presets={presets}
              catalog={catalog}
              selectedPresetId={activeSandboxPreset?.preset ?? "balanced"}
              onSelectPresetId={setSandboxPresetId}
              selections={sandboxSelections}
              onChangeSelections={setSandboxSelections}
            />
          )}

          {/* 3. Gatekeeper rules + 2 outcome cases */}
          <GatekeeperSection
            gatekeeperRules={gatekeeperRules}
            packMap={wb.packMap}
            showcasePrs={showcasePrs}
            activeShowcasePr={showcaseReport?.pr_number ?? null}
            showcaseLoadingPr={showcaseLoadingPr}
            onPreviewShowcasePr={(prNumber) => void handlePreviewShowcasePr(prNumber)}
            onClearShowcase={() => setShowcaseReport(null)}
            onInspectRule={(ruleId) => browseRules(ruleId, emptyFilters)}
          />

          {/* 4. 4 Presets Comparison + Non-destructive Preview + Explicit Apply */}
          <PresetComparePanel
            presets={presets}
            catalogMap={catalogMap}
            baselineReport={activeBaselineReport}
            baselineLabel={baselineLabel}
            isShowcaseMode={isShowcaseMode}
            isWorkbenchDirty={isDirty}
            previewPreset={previewPreset}
            previewReport={previewReport}
            previewLoadingId={previewLoadingId}
            previewError={previewError}
            applying={busy}
            onPreviewPreset={(preset) => void handlePreviewPreset(preset)}
            onClearPreview={() => {
              ++previewReqId.current;
              setPreviewState(null);
              setPreviewLoading(null);
              setPreviewErrorState(null);
            }}
            onApplyPreset={(preset) => void handleApplyPreset(preset)}
            onOpenRule={(ruleId) => browseRules(ruleId, emptyFilters)}
          />
        </>
      )}
    </main>
  );
}
