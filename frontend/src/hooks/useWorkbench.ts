"use client";

import { emptyFilters, type RuleFilters, type RuleOrigin } from "@/lib/rule-browser";
import { useCallback, useEffect, useEffectEvent, useMemo, useRef, useState } from "react";
import {
  analyzeBranchApi,
  analyzeSample,
  exportReportApi,
  fetchPresets,
  fetchRuleCatalog,
  fetchSampleReport,
  fetchSamples,
  loadProjectApi,
  refreshBranchesApi,
} from "@/lib/api";
import { rerunTierLabel } from "@/lib/formatters";
import type {
  AnalysisMode,
  AuditConfig,
  AuditConfigRequest,
  Evidence,
  PackSummary,
  SampleReport,
  PresetItem,
  Project,
  Report,
  RuleCatalogItem,
  SampleDataset,
  SamplePRItem,
  TabId,
  TopView,
} from "@/types/audit";
import { useEvidenceNavigation } from "./useEvidenceNavigation";
import { useProjectHistory } from "./useProjectHistory";
import { useWorkbenchConfig } from "./useWorkbenchConfig";

const VALID_VIEWS: TopView[] = ["intro", "kb", "scoring", "evaluation", "workbench"];
const VALID_TABS: TabId[] = ["overview", "code", "rules", "policy"];

export function useWorkbench() {
  const [initializing, setInitializing] = useState(true);
  const [unavailable, setUnavailable] = useState<string[]>([]);
  const requestId = useRef(0);
  const [catalog, setCatalog] = useState<RuleCatalogItem[]>([]);
  const [packs, setPacks] = useState<PackSummary[]>([]);
  const [presets, setPresets] = useState<PresetItem[]>([]);
  const [dataset, setDataset] = useState<SampleDataset | null>(null);
  const [datasetPreset, setDatasetPreset] = useState<string>("balanced");
  const [datasetLoading, setDatasetLoading] = useState(false);

  const [activeView, setActiveView] = useState<TopView>("intro");
  const [mode, setMode] = useState<AnalysisMode>("project");
  const [activeTab, setActiveTab] = useState<TabId>("overview");
  const [report, setReport] = useState<Report | null>(null);
  const [baselineScore, setBaselineScore] = useState<number | null>(null);
  const [scoreDelta, setScoreDelta] = useState<number | null>(null);

  const [project, setProject] = useState<Project | null>(null);
  const [projectPath, setProjectPath] = useState("");
  const [baseRef, setBaseRef] = useState("");
  const [headRef, setHeadRef] = useState("");
  const [activePr, setActivePr] = useState<number | null>(null);

  const [sampleDrawerOpen, setSampleDrawerOpen] = useState(false);
  const [projectModalOpen, setProjectModalOpen] = useState(false);
  const [launcherOpen, setLauncherOpen] = useState(false);
  const [selectedRuleId, setSelectedRuleId] = useState<string | null>(null);
  const [kbRule, setKbRule] = useState<string | null>(null);
  const [lastKbRule, setLastKbRule] = useState<string | null>(null);
  const [filters, setFilters] = useState(emptyFilters);
  const directoryScrollRef = useRef(0);
  const [origin, setOrigin] = useState<RuleOrigin>();
  const openRuleDrawer = (ruleId: string, evidence?: Evidence) => {
    setSelectedRuleId(ruleId);
    setOrigin(report && evidence ? { report, evidence, ruleId } : undefined);
  };
  const [sidebarCollapsed, setSidebarCollapsed] = useState(false);

  const [busy, setBusy] = useState(false);
  const [projectBusy, setProjectBusy] = useState(false);
  const [exporting, setExporting] = useState(false);
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");

  const { recentProjects, hydrateRecentProjects, recordRecentProject } = useProjectHistory();
  const {
    draftConfig,
    setDraftConfig,
    appliedConfig,
    isDirty,
    predictedTier,
    initFromPreset,
    syncFromReport,
  } = useWorkbenchConfig();

  const showNotice = useCallback((msg: string) => {
    setNotice(msg);
    window.setTimeout(() => {
      setNotice((curr) => (curr === msg ? "" : curr));
    }, 2400);
  }, []);

  const catalogMap = useMemo(() => {
    const map = new Map<string, RuleCatalogItem>();
    for (const item of catalog) map.set(item.rule_id, item);
    return map;
  }, [catalog]);

  const packMap = useMemo(() => {
    const map = new Map<string, PackSummary>();
    for (const item of packs) map.set(item.pack_id, item);
    return map;
  }, [packs]);

  const syncUrl = useCallback(
    (
      nextView: TopView,
      nextMode: AnalysisMode,
      params: { pr?: number | null; project?: Project | null; base?: string; head?: string; tab: TabId; rule?: string | null; filters?: RuleFilters },
      historyMode: "push" | "replace" = "replace",
    ) => {
      const query = new URLSearchParams();
      if (nextView !== "intro" || params.pr != null || params.project) {
        query.set("view", nextView);
      }
      if (nextView === "kb" && params.rule) query.set("rule", params.rule);
      if (nextMode === "sample" && params.pr != null) {
        query.set("pr", String(params.pr));
        query.set("tab", params.tab);
      } else if (nextMode === "project" && params.project) {
        query.set("project", params.project.project_id);
        if (params.base) query.set("base", params.base);
        if (params.head) query.set("head", params.head);
        query.set("tab", params.tab);
      }
      const qs = query.toString();
      const url = qs ? `${window.location.pathname}?${qs}` : window.location.pathname;
      const state = nextView === "kb" ? { filters: params.filters } : null;
      if (historyMode === "push" && url !== window.location.pathname + window.location.search) {
        window.history.pushState(state, "", url);
      } else window.history.replaceState(state, "", url);
    },
    [],
  );

  const openView = useCallback(
    (view: TopView) => {
      window.scrollTo(0, 0);
      if (view === "workbench") setLauncherOpen(false);
      setActiveView(view);
      syncUrl(view, mode, { pr: activePr, project, base: baseRef, head: headRef, tab: activeTab, rule: kbRule, filters }, "push");
    },
    [mode, activePr, project, baseRef, headRef, activeTab, kbRule, filters, syncUrl],
  );

  const browseRules = (rule: string | null, nextFilters: RuleFilters, replace = false) => {
    setSelectedRuleId(null);
    setActiveView("kb");
    setKbRule(rule);
    if (rule) setLastKbRule(rule);
    setFilters(nextFilters);
    if (!replace) window.scrollTo(0, 0);
    syncUrl("kb", mode, { pr: activePr, project, base: baseRef, head: headRef,
      tab: activeTab, rule, filters: nextFilters }, replace ? "replace" : "push");
  };

  const openTab = useCallback(
    (tab: TabId) => {
      setLauncherOpen(false);
      setActiveView("workbench");
      setActiveTab(tab);
      syncUrl("workbench", mode, { pr: activePr, project, base: baseRef, head: headRef, tab },
        activeView === "workbench" ? "replace" : "push");
    },
    [activeView, mode, activePr, project, baseRef, headRef, syncUrl],
  );

  const closeRuleDrawer = useCallback(() => setSelectedRuleId(null), []);

  const {
    selectedPath,
    setSelectedPath,
    focusLines,
    setFocusLines,
    locateNonce,
    jumpableEvidence,
    activeEvidenceIdx,
    resetForReport,
    clearSelectionState,
    locateEvidence,
    focusEvidence,
    stepEvidence,
  } = useEvidenceNavigation({
    report,
    catalogMap,
    onOpenCodeTab: openTab,
    onCloseRuleDrawer: closeRuleDrawer,
    showNotice,
  });

  const refreshSamples = useCallback(async (presetName?: string): Promise<SampleDataset | null> => {
    setDatasetLoading(true);
    try {
      const data = await fetchSamples(presetName);
      setDataset(data);
      if (data.default_preset) setDatasetPreset(data.default_preset);
      return data;
    } catch (cause) {
      setError(cause instanceof Error ? cause.message : "加载样本列表失败");
      return null;
    } finally {
      setDatasetLoading(false);
    }
  }, []);

  const loadSamplePr = useCallback(
    async (
      prNumber: number,
      tab: TabId = "overview",
      customConfig?: AuditConfig | AuditConfigRequest,
      options: { restoreView?: TopView; preview?: SampleReport; evidence?: Evidence } = {},
    ) => {
      const id = ++requestId.current;
      const view = options.restoreView ?? "workbench";
      setBusy(true);
      setError("");
      setActiveView(view);
      setMode("sample");
      if (prNumber !== activePr || mode !== "sample") setReport(null);
      setActivePr(prNumber);
      setActiveTab(tab);
      clearSelectionState();
      setSampleDrawerOpen(false);
      setLauncherOpen(false);
      if (!options.restoreView) {
        window.scrollTo(0, 0);
        syncUrl(view, "sample", { pr: prNumber, tab }, "push");
      }
      try {
        const nextReport = options.preview ?? (customConfig
          ? await analyzeSample(prNumber, customConfig)
          : await fetchSampleReport(prNumber, datasetPreset));
        if (id !== requestId.current) return;
        setReport(nextReport);
        setOrigin(undefined);
        syncFromReport(nextReport);
        setBaselineScore(nextReport.score);
        setScoreDelta(null);
        resetForReport(nextReport);
        if (options.evidence) focusEvidence(nextReport, options.evidence);
      } catch (cause) {
        if (id !== requestId.current) return;
        setReport(null);
        setError(cause instanceof Error ? cause.message : "载入 PR 失败");
      } finally {
        if (id === requestId.current) setBusy(false);
      }
    },
    [activePr, mode, datasetPreset, focusEvidence, syncUrl, clearSelectionState, syncFromReport, resetForReport],
  );

  const analyzeBranch = useCallback(
    async (
      loaded: Project,
      base: string,
      head: string,
      nextConfig?: AuditConfig | AuditConfigRequest,
      refresh = false,
      tabOverride?: TabId,
      restoring = false,
      keepView = false,
    ) => {
      if (!base || !head || base === head) {
        setError("基准分支与目标分支不能相同");
        return;
      }
      setBusy(true);
      setError("");
      const id = ++requestId.current;
      if (!restoring && !keepView) setActiveView("workbench");
      setMode("project");
      setActivePr(null);
      setBaseRef(base);
      setHeadRef(head);
      const targetTab = tabOverride ?? activeTab;
      setActiveTab(targetTab);
      setLauncherOpen(false);
      if (!restoring && !keepView) syncUrl("workbench", "project", { project: loaded, base, head, tab: targetTab }, "push");
      try {
        const prevScore = report && report.base_ref === base && report.head_ref === head ? report.score : null;
        const nextReport = await analyzeBranchApi({
          project_id: loaded.project_id,
          base_ref: base,
          head_ref: head,
          config: nextConfig,
          refresh,
        });
        if (id !== requestId.current) return;
        setProject(loaded);
        setReport(nextReport);
        setOrigin(undefined);
        syncFromReport(nextReport);
        if (prevScore === null) {
          setBaselineScore(nextReport.score);
          setScoreDelta(null);
        } else {
          setScoreDelta(nextReport.score - prevScore);
        }
        resetForReport(nextReport);
        setProjectModalOpen(false);
        if (refresh) {
          showNotice("已强制丢弃缓存并全量刷新 Git / AST 快照");
        } else if (nextConfig) {
          showNotice(`配置已生效 · ${rerunTierLabel(nextReport.snapshot_meta)}`);
        }
      } catch (cause) {
        if (id !== requestId.current) return;
        if (restoring || report?.base_ref !== base || report?.head_ref !== head) setReport(null);
        setError(cause instanceof Error ? cause.message : "分支分析失败");
      } finally {
        if (id === requestId.current) setBusy(false);
      }
    },
    [activeTab, report, showNotice, syncUrl, syncFromReport, resetForReport],
  );

  const loadProject = useCallback(
    async (path: string, autoAnalyze = false, restore?: { base: string; head: string; tab: TabId }) => {
      const id = ++requestId.current;
      setBusy(false);
      setProjectBusy(true);
      setError("");
      try {
        const loaded = await loadProjectApi(path);
        if (id !== requestId.current) return;
        setProject(loaded);
        setProjectPath(loaded.path);
        recordRecentProject(loaded);

        if (restore && restore.base && restore.head) {
          const { base, head, tab } = restore;
          if ([base, head].every(ref => loaded.branches.some(branch => branch.ref === ref)) && base !== head) {
            await analyzeBranch(loaded, base, head, undefined, false, tab, true);
            return;
          }
          setError("链接中的分支已不可用，请重新选择分支。");
        }
        const nextBase = loaded.default_branch;
        const currentBranch = loaded.branches.find(
          (item) => item.ref === loaded.current_branch && item.ref !== nextBase,
        )?.ref;
        const nextHead = currentBranch ?? loaded.branches.find((item) => item.ref !== nextBase)?.ref ?? nextBase;
        setBaseRef(nextBase);
        setHeadRef(nextHead);

        if (autoAnalyze && nextBase && nextHead && nextBase !== nextHead) {
          const initialPreset = draftConfig?.preset ?? "balanced";
          await analyzeBranch(loaded, nextBase, nextHead, { preset: initialPreset }, false, "overview");
        }
      } catch (cause) {
        if (id !== requestId.current) return;
        setError(cause instanceof Error ? cause.message : "项目加载失败");
      } finally {
        setProjectBusy(false);
      }
    },
    [analyzeBranch, draftConfig, recordRecentProject],
  );

  const refreshProjectBranches = useCallback(async () => {
    if (!project) return;
    setProjectBusy(true);
    try {
      const updated = await refreshBranchesApi(project.project_id);
      setProject(updated);
      showNotice(`已刷新 ${updated.branches.length} 个分支`);
    } catch (cause) {
      setError(cause instanceof Error ? cause.message : "刷新分支失败");
    } finally {
      setProjectBusy(false);
    }
  }, [project, showNotice]);

  const branchSafeConfig = useCallback((): AuditConfig | AuditConfigRequest | undefined => {
    if (!appliedConfig) return undefined;
    if (!report?.config_snapshot?.customized) {
      const payload: AuditConfigRequest = { preset: appliedConfig.preset ?? "balanced" };
      if (appliedConfig.packsOverride != null) {
        payload.packs = appliedConfig.packsOverride;
      }
      return payload;
    }
    return appliedConfig;
  }, [appliedConfig, report]);

  const swapBranches = useCallback(() => {
    if (!project || !baseRef || !headRef || baseRef === headRef) return;
    void analyzeBranch(project, headRef, baseRef, branchSafeConfig(), false);
  }, [project, baseRef, headRef, branchSafeConfig, analyzeBranch]);

  const applyConfig = useCallback(
    async (
      overrideCfg?: AuditConfig | AuditConfigRequest,
      options: { keepView?: boolean } = {},
    ) => {
      const targetCfg = overrideCfg ?? draftConfig;
      if (!targetCfg) return;
      if (mode === "project" && project) {
        await analyzeBranch(project, baseRef, headRef, targetCfg, false, undefined, false, Boolean(options.keepView));
        return;
      }
      if (mode === "sample" && activePr !== null) {
        const id = ++requestId.current;
        setBusy(true);
        setError("");
        try {
          const prevScore = report?.score ?? null;
          const nextReport = await analyzeSample(activePr, targetCfg);
          if (id !== requestId.current) return;
          setReport(nextReport);
          setOrigin(undefined);
          syncFromReport(nextReport);
          if (prevScore !== null) setScoreDelta(nextReport.score - prevScore);
          showNotice(`重算完成 · ${rerunTierLabel(nextReport.snapshot_meta)}`);
        } catch (cause) {
          if (id !== requestId.current) return;
          setError(cause instanceof Error ? cause.message : "重算失败");
        } finally {
          if (id === requestId.current) setBusy(false);
        }
      }
    },
    [draftConfig, mode, project, baseRef, headRef, activePr, report, analyzeBranch, syncFromReport, showNotice],
  );

  const selectAndApplyPreset = useCallback(
    async (presetItem: PresetItem, options: { keepView?: boolean } = {}) => {
      setDatasetPreset(presetItem.preset);
      const hasActiveTarget =
        (mode === "project" && project !== null && Boolean(baseRef) && Boolean(headRef)) ||
        (mode === "sample" && activePr !== null);
      if (!hasActiveTarget) {
        initFromPreset(presetItem);
        void refreshSamples(presetItem.preset);
        showNotice(`已将默认审查策略切换为「${presetItem.name}」`);
        return;
      }
      const presetPayload: AuditConfigRequest = { preset: presetItem.preset };
      if (mode === "project" && appliedConfig?.packsOverride != null) {
        presetPayload.packs = appliedConfig.packsOverride;
      }
      await applyConfig(presetPayload, options);
      if (mode === "sample") {
        void refreshSamples(presetItem.preset);
      }
    },
    [applyConfig, appliedConfig, mode, project, baseRef, headRef, activePr, initFromPreset, refreshSamples, showNotice],
  );

  const restoreAutoPacks = useCallback(async () => {
    if (mode !== "project" || !project || !baseRef || !headRef) return;
    const presetName = draftConfig?.preset ?? appliedConfig?.preset ?? "balanced";
    await analyzeBranch(project, baseRef, headRef, { preset: presetName }, false);
    showNotice("已恢复零配置技术栈自动探测");
  }, [mode, project, baseRef, headRef, draftConfig, appliedConfig, analyzeBranch, showNotice]);

  const resetConfigToPreset = useCallback(async () => {
    const defaultPresetItem = presets.find((p) => p.preset === "balanced") ?? presets[0];
    if (!defaultPresetItem) return;
    await selectAndApplyPreset(defaultPresetItem);
  }, [presets, selectAndApplyPreset]);

  const openSampleExperience = useCallback(
    async (openDrawer = false) => {
      setError("");
      const activeData = dataset ?? (await refreshSamples());
      if (!activeData) return;
      const targetPr =
        activeData.default_pr_number ?? activeData.prs.find((item) => item.status === "ok")?.pr_number;
      if (targetPr == null) {
        setError("当前样本集中没有可分析的 PR。");
        return;
      }
      await loadSamplePr(targetPr, "overview");
      if (openDrawer) setSampleDrawerOpen(true);
    },
    [dataset, refreshSamples, loadSamplePr],
  );

  const sampleSafeConfig = useCallback((): AuditConfig | AuditConfigRequest => {
    const fallbackPreset = appliedConfig?.preset ?? datasetPreset ?? "balanced";
    if (mode !== "sample" || !appliedConfig) {
      return { preset: fallbackPreset };
    }
    if (!report?.config_snapshot?.customized) {
      return { preset: fallbackPreset };
    }
    return appliedConfig;
  }, [mode, appliedConfig, datasetPreset, report]);

  const chooseSamplePr = useCallback(
    (item: SamplePRItem) => {
      void loadSamplePr(item.pr_number, "overview", sampleSafeConfig());
    },
    [loadSamplePr, sampleSafeConfig],
  );

  const stepSamplePr = useCallback(
    (direction: -1 | 1) => {
      if (!dataset || activePr === null) return;
      const okPrs = dataset.prs.filter((p) => p.status === "ok");
      const idx = okPrs.findIndex((p) => p.pr_number === activePr);
      if (idx === -1) return;
      const next = okPrs[(idx + direction + okPrs.length) % okPrs.length];
      if (next) {
        void loadSamplePr(next.pr_number, activeTab, sampleSafeConfig());
      }
    },
    [dataset, activePr, activeTab, sampleSafeConfig, loadSamplePr],
  );

  const downloadReport = useCallback(
    async (format: "md" | "json") => {
      if (!report) return;
      setExporting(true);
      try {
        const content = await exportReportApi(format, report);
        const blob = new Blob([content], {
          type: format === "json" ? "application/json;charset=utf-8" : "text/markdown;charset=utf-8",
        });
        const link = document.createElement("a");
        link.href = URL.createObjectURL(blob);
        const name = report.pr_number
          ? `prisk-pr-${report.pr_number}`
          : `prisk-${report.base_ref ?? "base"}-to-${report.head_ref ?? "head"}`;
        link.download = `${name.replace(/[^a-zA-Z0-9._-]/g, "_")}.${format}`;
        link.click();
        URL.revokeObjectURL(link.href);
        showNotice(`已导出 ${format.toUpperCase()} 复核报告（含配置快照指纹）`);
      } catch (cause) {
        setError(cause instanceof Error ? cause.message : "报告导出失败");
      } finally {
        setExporting(false);
      }
    },
    [report, showNotice],
  );

  const restoreLocation = useEffectEvent((samples: SampleDataset | null, recent: typeof recentProjects) => {
    const q = new URLSearchParams(window.location.search);
    const view = q.get("view") as TopView | null;
    const tab = q.get("tab") as TabId | null;
    const targetTab = tab && VALID_TABS.includes(tab) ? tab : "overview";
    const pr = Number(q.get("pr"));
    const projectId = q.get("project");
    const targetView = view && VALID_VIEWS.includes(view) ? view : pr || projectId ? "workbench" : "intro";
    setSelectedRuleId(null);
    setActiveView(targetView);
    if (targetView === "kb") {
      setKbRule(q.get("rule"));
      if (q.has("rule")) setLastKbRule(q.get("rule"));
      setFilters({ ...emptyFilters, ...(window.history.state?.filters ?? {}) });
    }
    if (targetView === "kb" && !pr && !projectId) {
      setError("");
      ++requestId.current;
      setReport(null);
      setActivePr(null);
      setMode("sample");
      setBusy(false);
      setProjectBusy(false);
      setOrigin(undefined);
    }
    if (pr) {
      if (mode === "sample" && pr === activePr && (report || busy)) {
        setActiveTab(targetTab);
      } else if (samples?.prs.some(item => item.pr_number === pr && item.status === "ok")) {
        void loadSamplePr(pr, targetTab, undefined, { restoreView: targetView });
      } else {
        setReport(null);
        setError("链接中的样本不可用，请重新选择案例。");
      }
    } else if (projectId) {
      const base = q.get("base") ?? "";
      const head = q.get("head") ?? "";
      const match = recent.find(item => item.project_id === projectId);
      if (mode === "project" && project?.project_id === projectId && base === baseRef && head === headRef) {
        setActiveTab(targetTab);
      } else if (match) {
        setProjectPath(match.path);
        setReport(null);
        void loadProject(match.path, false, { base, head, tab: targetTab });
      } else {
        setReport(null);
        setError("请先在这台设备上打开对应的本地仓库。");
      }
    }
  });

  const onPopState = useEffectEvent(() => restoreLocation(dataset, recentProjects));

  // Initial boot: fetch catalog, presets, samples, and restore URL context
  useEffect(() => {
    let cancelled = false;

    Promise.all([
      fetchRuleCatalog().catch(() => null),
      fetchPresets().catch(() => null),
      fetchSamples().catch(() => null),
    ]).then(([catRes, presetRes, sampleRes]) => {
      if (cancelled) return;
      const recent = hydrateRecentProjects();
      if (catRes?.rules) setCatalog(catRes.rules);
      if (catRes?.packs) setPacks(catRes.packs);
      if (presetRes?.presets?.length) {
        setPresets(presetRes.presets);
        const def = presetRes.presets.find((p) => p.preset === presetRes.default_preset) ?? presetRes.presets[0];
        if (def) initFromPreset(def);
      }
      if (sampleRes) {
        setDataset(sampleRes);
        if (sampleRes.default_preset) setDatasetPreset(sampleRes.default_preset);
      }

      setUnavailable([
        ...(!catRes ? ["规则目录"] : []),
        ...(!presetRes ? ["评分策略"] : []),
        ...(!sampleRes ? ["案例列表"] : []),
      ]);
      setInitializing(false);
      restoreLocation(sampleRes, recent);
    });

    window.addEventListener("popstate", onPopState);

    return () => {
      cancelled = true;
      window.removeEventListener("popstate", onPopState);
    };
  }, [hydrateRecentProjects, initFromPreset]);

  return {
    initializing,
    unavailable,
    activeView,
    openView,
    openPreview: (preview: SampleReport, evidence?: Evidence) =>
      loadSamplePr(preview.pr_number, evidence ? "code" : "overview", undefined, { preview, evidence }),
    catalog,
    catalogMap,
    packs,
    packMap,
    presets,
    dataset,
    datasetPreset,
    datasetLoading,
    mode,
    setMode,
    activeTab,
    openTab,
    report,
    baselineScore,
    scoreDelta,
    draftConfig,
    setDraftConfig,
    appliedConfig,
    isDirty,
    predictedTier,
    project,
    projectPath,
    setProjectPath,
    baseRef,
    setBaseRef,
    headRef,
    setHeadRef,
    recentProjects,
    activePr,
    selectedPath,
    setSelectedPath,
    focusLines,
    setFocusLines,
    locateNonce,
    jumpableEvidence,
    activeEvidenceIdx,
    sampleDrawerOpen,
    setSampleDrawerOpen,
    projectModalOpen,
    setProjectModalOpen,
    launcherOpen,
    openLauncher: () => {
      setActiveView("workbench");
      setLauncherOpen(true);
    },
    closeLauncher: () => setLauncherOpen(false),
    selectedRuleId,
    openRuleDrawer,
    closeRuleDrawer,
    browseRules,
    filters,
    kbRule,
    lastKbRule,
    directoryScrollRef,
    origin,
    sidebarCollapsed,
    setSidebarCollapsed,
    busy,
    projectBusy,
    exporting,
    error,
    setError,
    notice,
    refreshSamples,
    loadProject,
    refreshProjectBranches,
    analyzeBranch,
    branchSafeConfig,
    swapBranches,
    applyConfig,
    selectAndApplyPreset,
    restoreAutoPacks,
    resetConfigToPreset,
    openSampleExperience,
    chooseSamplePr,
    stepSamplePr,
    locateEvidence,
    stepEvidence,
    downloadReport,
  };
}

export type WorkbenchState = ReturnType<typeof useWorkbench>;
