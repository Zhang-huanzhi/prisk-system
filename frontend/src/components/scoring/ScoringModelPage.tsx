"use client";

import { useMemo, useRef, useState } from "react";
import {
  ArrowRight,
  Calculator,
  FolderGit2,
  GitPullRequest,
  ShieldAlert,
  Sliders,
  X,
} from "lucide-react";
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

type ScoringTabId = "report" | "sandbox" | "strategy";

const DEFAULT_SANDBOX_SELECTIONS: SandboxSelection[] = [
  { ruleId: "code.deep_control_flow", occurrences: 6 },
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

  const [selectedTab, setSelectedTab] = useState<ScoringTabId | null>(null);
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

  const activeTab: ScoringTabId =
    selectedTab === "report" && !activeBaselineReport
      ? "sandbox"
      : selectedTab ?? (activeBaselineReport ? "report" : "sandbox");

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

  const reportBreakdown = useMemo(
    () => (activeBaselineReport ? buildReportBreakdown(activeBaselineReport, catalogMap) : null),
    [activeBaselineReport, catalogMap],
  );

  const sandboxBreakdown = useMemo(
    () =>
      activeSandboxPreset
        ? buildSandboxBreakdown({
            preset: activeSandboxPreset,
            selections: sandboxSelections,
            catalogMap,
          })
        : null,
    [activeSandboxPreset, sandboxSelections, catalogMap],
  );

  const previewBreakdown = useMemo(
    () => (previewReport ? buildReportBreakdown(previewReport, catalogMap) : null),
    [previewReport, catalogMap],
  );

  const handlePreviewShowcasePr = async (prNumber: number) => {
    const id = ++showcaseReqId.current;
    setShowcaseLoadingPr(prNumber);
    setShowcaseError("");
    try {
      const data = await fetchSampleReport(prNumber, "balanced");
      if (id !== showcaseReqId.current) return;
      setShowcaseReport(data);
      setSelectedTab("report");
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

  const tabs: {
    id: ScoringTabId;
    step: string;
    label: string;
    hint: string;
    icon: typeof Calculator;
    disabled?: boolean;
  }[] = [
    {
      id: "report",
      step: "01",
      label: isShowcaseMode ? "示例算分与曲线" : "算分曲线与拆解",
      hint: activeBaselineReport
        ? `${reportTitleTag(activeBaselineReport)} · ${reportBreakdown?.score ?? 0} 分`
        : "载入报告或案例后可用",
      icon: Calculator,
      disabled: !activeBaselineReport,
    },
    {
      id: "sandbox",
      step: "02",
      label: "交互试算沙盒",
      hint: "自选规则体验去重与饱和映射",
      icon: Sliders,
    },
    {
      id: "strategy",
      step: "03",
      label: "红线机制与策略对照",
      hint: `${presets.length || 4} 套预设对比 · ${gatekeeperRules.length || 5} 条红线`,
      icon: ShieldAlert,
    },
  ];

  return (
    <main className="mx-auto w-full max-w-[1220px] space-y-5 px-4 py-6 text-[#14243a] sm:px-8">
      {/* Compact Page Header */}
      <header className="flex flex-wrap items-start justify-between gap-4 border-b border-[#d8dee4] pb-4">
        <div>
          <h1 className="text-2xl font-bold tracking-tight">评分模型与策略</h1>
          <p className="mt-1 max-w-[700px] text-sm text-[#526478]">
            单规则去重计权 + 指数饱和曲线（0–100）+ 红线一票抬升。按下方三个专题分步查看算分原理、试算沙盒与策略对照。
          </p>
        </div>

        <button
          type="button"
          onClick={() => openView("workbench")}
          className="inline-flex items-center gap-1.5 rounded-lg border border-[#d0d7de] bg-white px-3.5 py-2 text-xs font-semibold text-[#0969da] hover:bg-[#edf6ff]"
        >
          {report ? "返回代码审查工作台" : "进入代码审查工作台"} <ArrowRight size={14} />
        </button>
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
          {/* Compact Context Strip */}
          {activeBaselineReport && (
            <div className="flex flex-wrap items-center justify-between gap-2 rounded-lg border border-[#d0d7de] bg-[#fbfcfe] px-4 py-2 text-xs">
              <div className="flex flex-wrap items-center gap-2">
                <span className="inline-flex items-center gap-1.5 font-semibold text-[#14243a]">
                  {activeBaselineReport.pr_number != null ? (
                    <GitPullRequest size={14} className="text-[#0969da]" />
                  ) : (
                    <FolderGit2 size={14} className="text-[#0969da]" />
                  )}
                  {isShowcaseMode ? "红线示例预览（未改动工作台）：" : "当前审查对象："}
                  <span>{reportTitleTag(activeBaselineReport)}</span>
                </span>
                <span className="rounded-full bg-[#eaeef2] px-2 py-0.5 text-[#526478]">
                  {baselineLabel}
                </span>
              </div>

              <div className="flex flex-wrap items-center gap-3">
                {previewPreset && (
                  <button
                    type="button"
                    onClick={() => setSelectedTab("report")}
                    className="font-semibold text-[#8250df] hover:underline"
                  >
                    正在对照「{previewPreset.name}」· 查看曲线落点 →
                  </button>
                )}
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
                      <X size={12} /> 退出预览
                    </button>
                  </>
                )}
              </div>
            </div>
          )}

          {/* Guided 3-Tab Switcher */}
          <nav
            aria-label="评分模型专题导航"
            role="tablist"
            className="grid gap-2 rounded-xl border border-[#d0d7de] bg-[#f6f8fa] p-1.5 sm:grid-cols-3"
          >
            {tabs.map((tab) => {
              const Icon = tab.icon;
              const active = activeTab === tab.id;
              return (
                <button
                  key={tab.id}
                  type="button"
                  role="tab"
                  disabled={tab.disabled}
                  aria-selected={active}
                  onClick={() => setSelectedTab(tab.id)}
                  className={`flex items-start gap-2.5 rounded-lg px-3.5 py-2.5 text-left transition ${
                    active
                      ? "bg-white text-[#14243a] shadow-xs ring-1 ring-[#0969da]/35"
                      : "text-[#526478] hover:bg-white/60 hover:text-[#14243a] disabled:cursor-not-allowed disabled:opacity-45"
                  }`}
                >
                  <span
                    className={`mt-0.5 inline-flex h-5 w-5 shrink-0 items-center justify-center rounded-md font-mono text-[11px] font-bold ${
                      active ? "bg-[#0969da] text-white" : "bg-[#eaeef2] text-[#526478]"
                    }`}
                  >
                    {tab.step}
                  </span>
                  <span className="min-w-0 flex-1">
                    <span className="flex items-center gap-1.5 text-[13px] font-semibold">
                      <Icon size={14} className={active ? "text-[#0969da]" : "text-[#59636e]"} />
                      <span className="truncate">{tab.label}</span>
                    </span>
                    <span className="mt-0.5 block truncate text-[11.5px] text-[#59636e]">
                      {tab.hint}
                    </span>
                  </span>
                </button>
              );
            })}
          </nav>

          {/* TAB 01: Report Curve & White-Box Breakdown */}
          {activeTab === "report" && reportBreakdown && (
            <div className="space-y-5">
              <SaturationCurveChart
                anchor={reportBreakdown.anchor}
                thresholds={reportBreakdown.thresholds}
                primaryPoint={{
                  weight: reportBreakdown.earnedPoints,
                  score: reportBreakdown.score,
                  label: isShowcaseMode ? `示例 #${showcaseReport.pr_number}` : "当前报告",
                  gatekeeperCase: reportBreakdown.gatekeeperCase,
                }}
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

              <ScoreBreakdownCard
                breakdown={reportBreakdown}
                variant="full"
                modeLabel={isShowcaseMode ? `示例预览 #${showcaseReport.pr_number}` : "当前报告"}
                onOpenRule={(ruleId) => browseRules(ruleId, emptyFilters)}
                onLocateEvidence={(ev) => {
                  if (showcaseReport) {
                    void openPreview(showcaseReport, ev);
                  } else {
                    locateEvidence(ev);
                  }
                }}
              />
            </div>
          )}

          {/* TAB 02: Interactive Scoring Sandbox */}
          {activeTab === "sandbox" && (
            <div className="space-y-5">
              <SaturationCurveChart
                anchor={sandboxBreakdown?.anchor ?? SATURATION_ANCHOR}
                thresholds={
                  sandboxBreakdown?.thresholds ??
                  balancedPreset?.thresholds ?? { medium: 30, high: 65 }
                }
                primaryPoint={
                  sandboxBreakdown
                    ? {
                        weight: sandboxBreakdown.earnedPoints,
                        score: sandboxBreakdown.score,
                        label: "试算结果",
                        gatekeeperCase: sandboxBreakdown.gatekeeperCase,
                      }
                    : null
                }
                comparePoint={null}
                compareThresholds={null}
              />

              <ScoringSandbox
                presets={presets}
                catalog={catalog}
                selectedPresetId={activeSandboxPreset?.preset ?? "balanced"}
                onSelectPresetId={setSandboxPresetId}
                selections={sandboxSelections}
                onChangeSelections={setSandboxSelections}
              />

              {sandboxBreakdown && (
                <ScoreBreakdownCard
                  breakdown={sandboxBreakdown}
                  variant="compact"
                  modeLabel="交互试算"
                  onOpenRule={(ruleId) => browseRules(ruleId, emptyFilters)}
                />
              )}
            </div>
          )}

          {/* TAB 03: Gatekeeper Mechanism & 4-Preset Comparison */}
          {activeTab === "strategy" && (
            <div className="space-y-5">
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
            </div>
          )}
        </>
      )}
    </main>
  );
}
