"use client";

import { useCallback, useEffect, useMemo, useState } from "react";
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
import {
  configFromPreset,
  configFromReport,
  configsEqual,
  flattenJumpableEvidence,
  predictRerunTier,
  rerunTierLabel,
} from "@/lib/formatters";
import type {
  AnalysisMode,
  AuditConfig,
  Evidence,
  PresetItem,
  Project,
  RecentProject,
  Report,
  RuleCatalogItem,
  SampleDataset,
  SamplePRItem,
  TabId,
} from "@/types/audit";

const RECENT_STORAGE_KEY = "prisk.recentProjects";
const VALID_TABS: TabId[] = ["overview", "code", "rules", "policy"];

function readRecentProjects(): RecentProject[] {
  try {
    const raw = window.localStorage.getItem(RECENT_STORAGE_KEY);
    if (!raw) return [];
    const parsed = JSON.parse(raw) as Array<string | RecentProject>;
    return parsed.map((item) =>
      typeof item === "string"
        ? { project_id: "", name: item.split(/[\\/]/).pop() ?? item, path: item }
        : item,
    );
  } catch {
    return [];
  }
}

function saveRecentProjects(items: RecentProject[]): void {
  try {
    window.localStorage.setItem(RECENT_STORAGE_KEY, JSON.stringify(items));
  } catch {
    // ignore storage quota errors
  }
}

export function useWorkbench() {
  const [catalog, setCatalog] = useState<RuleCatalogItem[]>([]);
  const [presets, setPresets] = useState<PresetItem[]>([]);
  const [dataset, setDataset] = useState<SampleDataset | null>(null);
  const [datasetPreset, setDatasetPreset] = useState<string>("balanced");
  const [datasetLoading, setDatasetLoading] = useState(false);

  const [mode, setMode] = useState<AnalysisMode>("project");
  const [activeTab, setActiveTab] = useState<TabId>("overview");
  const [report, setReport] = useState<Report | null>(null);
  const [baselineScore, setBaselineScore] = useState<number | null>(null);
  const [scoreDelta, setScoreDelta] = useState<number | null>(null);

  const [draftConfig, setDraftConfig] = useState<AuditConfig | null>(null);
  const [appliedConfig, setAppliedConfig] = useState<AuditConfig | null>(null);

  const [project, setProject] = useState<Project | null>(null);
  const [projectPath, setProjectPath] = useState("");
  const [baseRef, setBaseRef] = useState("");
  const [headRef, setHeadRef] = useState("");
  const [recentProjects, setRecentProjects] = useState<RecentProject[]>([]);
  const [activePr, setActivePr] = useState<number | null>(null);

  const [selectedPath, setSelectedPath] = useState("");
  const [focusLines, setFocusLines] = useState<number[]>([]);
  const [activeEvidenceIdx, setActiveEvidenceIdx] = useState<number>(0);

  const [sampleDrawerOpen, setSampleDrawerOpen] = useState(false);
  const [projectModalOpen, setProjectModalOpen] = useState(false);
  const [selectedRuleId, setSelectedRuleId] = useState<string | null>(null);
  const [sidebarCollapsed, setSidebarCollapsed] = useState(false);

  const [busy, setBusy] = useState(false);
  const [projectBusy, setProjectBusy] = useState(false);
  const [exporting, setExporting] = useState(false);
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");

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

  const jumpableEvidence = useMemo(
    () => (report ? flattenJumpableEvidence(report) : []),
    [report],
  );

  const isDirty = useMemo(
    () => !configsEqual(draftConfig, appliedConfig),
    [draftConfig, appliedConfig],
  );

  const predictedTier = useMemo(
    () => (draftConfig ? predictRerunTier(draftConfig, appliedConfig) : "tier2"),
    [draftConfig, appliedConfig],
  );

  const syncUrl = useCallback(
    (
      nextMode: AnalysisMode,
      params: { pr?: number | null; project?: Project | null; base?: string; head?: string; tab: TabId },
      historyMode: "push" | "replace" = "replace",
    ) => {
      const query = new URLSearchParams();
      if (nextMode === "sample" && params.pr != null) {
        query.set("pr", String(params.pr));
      } else if (nextMode === "project" && params.project) {
        query.set("project", params.project.project_id);
        if (params.base) query.set("base", params.base);
        if (params.head) query.set("head", params.head);
      }
      query.set("tab", params.tab);
      const url = `${window.location.pathname}?${query.toString()}`;
      if (historyMode === "push") window.history.pushState(null, "", url);
      else window.history.replaceState(null, "", url);
    },
    [],
  );

  const pickDefaultFile = (nextReport: Report): string => {
    const withFinding = nextReport.findings[0]?.evidence[0]?.path;
    if (withFinding && nextReport.files.some((f) => f.path === withFinding)) return withFinding;
    const firstBiz = nextReport.files.find((f) => f.role === "business" && f.hunks.length > 0);
    const firstHunk = nextReport.files.find((f) => f.hunks.length > 0);
    return (firstBiz ?? firstHunk ?? nextReport.files[0])?.path ?? "";
  };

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
      customConfig?: AuditConfig,
      historyMode: "push" | "replace" = "push",
    ) => {
      setBusy(true);
      setError("");
      setMode("sample");
      setActivePr(prNumber);
      setActiveTab(tab);
      setFocusLines([]);
      setActiveEvidenceIdx(0);
      setSampleDrawerOpen(false);
      syncUrl("sample", { pr: prNumber, tab }, historyMode);
      try {
        const nextReport = customConfig
          ? await analyzeSample(prNumber, customConfig)
          : await fetchSampleReport(prNumber, datasetPreset);
        const resolvedCfg = configFromReport(nextReport);
        setReport(nextReport);
        setDraftConfig(resolvedCfg);
        setAppliedConfig(resolvedCfg);
        setBaselineScore(nextReport.score);
        setScoreDelta(null);
        setSelectedPath(pickDefaultFile(nextReport));
      } catch (cause) {
        setError(cause instanceof Error ? cause.message : "载入 PR 失败");
      } finally {
        setBusy(false);
      }
    },
    [datasetPreset, syncUrl],
  );

  const analyzeBranch = useCallback(
    async (
      loaded: Project,
      base: string,
      head: string,
      nextConfig?: AuditConfig,
      refresh = false,
      tabOverride?: TabId,
    ) => {
      if (!base || !head || base === head) {
        setError("基准分支与目标分支不能相同");
        return;
      }
      setBusy(true);
      setError("");
      setMode("project");
      setActivePr(null);
      const targetTab = tabOverride ?? activeTab;
      try {
        const prevScore = report && report.base_ref === base && report.head_ref === head ? report.score : null;
        const nextReport = await analyzeBranchApi({
          project_id: loaded.project_id,
          base_ref: base,
          head_ref: head,
          config: nextConfig,
          refresh,
        });
        const resolvedCfg = configFromReport(nextReport);
        setProject(loaded);
        setBaseRef(base);
        setHeadRef(head);
        setReport(nextReport);
        setDraftConfig(resolvedCfg);
        setAppliedConfig(resolvedCfg);
        if (prevScore === null) {
          setBaselineScore(nextReport.score);
          setScoreDelta(null);
        } else {
          setScoreDelta(nextReport.score - prevScore);
        }
        setSelectedPath(pickDefaultFile(nextReport));
        setFocusLines([]);
        setActiveEvidenceIdx(0);
        setProjectModalOpen(false);
        syncUrl("project", { project: loaded, base, head, tab: targetTab }, "push");
        if (refresh) {
          showNotice("已强制丢弃缓存并全量刷新 Git / AST 快照");
        } else if (nextConfig) {
          showNotice(`配置已生效 · ${rerunTierLabel(nextReport.snapshot_meta)}`);
        }
      } catch (cause) {
        setError(cause instanceof Error ? cause.message : "分支分析失败");
      } finally {
        setBusy(false);
      }
    },
    [activeTab, report, showNotice, syncUrl],
  );

  const loadProject = useCallback(
    async (path: string, autoAnalyze = false) => {
      setProjectBusy(true);
      setError("");
      try {
        const loaded = await loadProjectApi(path);
        setProject(loaded);
        setProjectPath(loaded.path);
        const existing = readRecentProjects().filter((item) => item.path !== loaded.path);
        const updated = [{ project_id: loaded.project_id, name: loaded.name, path: loaded.path }, ...existing].slice(0, 6);
        setRecentProjects(updated);
        saveRecentProjects(updated);

        const nextBase = loaded.default_branch;
        const currentBranch = loaded.branches.find(
          (item) => item.ref === loaded.current_branch && item.ref !== nextBase,
        )?.ref;
        const nextHead = currentBranch ?? loaded.branches.find((item) => item.ref !== nextBase)?.ref ?? nextBase;
        setBaseRef(nextBase);
        setHeadRef(nextHead);

        if (autoAnalyze && nextBase && nextHead && nextBase !== nextHead) {
          await analyzeBranch(loaded, nextBase, nextHead, draftConfig ?? undefined, false, "overview");
        }
      } catch (cause) {
        setError(cause instanceof Error ? cause.message : "项目加载失败");
      } finally {
        setProjectBusy(false);
      }
    },
    [analyzeBranch, draftConfig],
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

  const swapBranches = useCallback(() => {
    if (!project || !baseRef || !headRef || baseRef === headRef) return;
    void analyzeBranch(project, headRef, baseRef, appliedConfig ?? undefined, false);
  }, [project, baseRef, headRef, appliedConfig, analyzeBranch]);

  const applyConfig = useCallback(
    async (overrideCfg?: AuditConfig) => {
      const targetCfg = overrideCfg ?? draftConfig;
      if (!targetCfg) return;
      if (mode === "project" && project) {
        await analyzeBranch(project, baseRef, headRef, targetCfg, false);
        return;
      }
      if (mode === "sample" && activePr !== null) {
        setBusy(true);
        setError("");
        try {
          const prevScore = report?.score ?? null;
          const nextReport = await analyzeSample(activePr, targetCfg);
          const resolvedCfg = configFromReport(nextReport);
          setReport(nextReport);
          setDraftConfig(resolvedCfg);
          setAppliedConfig(resolvedCfg);
          if (prevScore !== null) setScoreDelta(nextReport.score - prevScore);
          showNotice(`重算完成 · ${rerunTierLabel(nextReport.snapshot_meta)}`);
        } catch (cause) {
          setError(cause instanceof Error ? cause.message : "重算失败");
        } finally {
          setBusy(false);
        }
      }
    },
    [draftConfig, mode, project, baseRef, headRef, activePr, report, analyzeBranch, showNotice],
  );

  const selectAndApplyPreset = useCallback(
    async (presetItem: PresetItem) => {
      const nextCfg = configFromPreset(presetItem);
      setDraftConfig(nextCfg);
      setDatasetPreset(presetItem.preset);
      await applyConfig(nextCfg);
      if (mode === "sample") {
        void refreshSamples(presetItem.preset);
      }
    },
    [applyConfig, mode, refreshSamples],
  );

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

  const chooseSamplePr = useCallback(
    (item: SamplePRItem) => {
      void loadSamplePr(item.pr_number, "overview", appliedConfig ?? undefined);
    },
    [loadSamplePr, appliedConfig],
  );

  const stepSamplePr = useCallback(
    (direction: -1 | 1) => {
      if (!dataset || activePr === null) return;
      const okPrs = dataset.prs.filter((p) => p.status === "ok");
      const idx = okPrs.findIndex((p) => p.pr_number === activePr);
      if (idx === -1) return;
      const next = okPrs[(idx + direction + okPrs.length) % okPrs.length];
      if (next) void loadSamplePr(next.pr_number, activeTab, appliedConfig ?? undefined);
    },
    [dataset, activePr, activeTab, appliedConfig, loadSamplePr],
  );

  const openTab = useCallback(
    (tab: TabId) => {
      setActiveTab(tab);
      syncUrl(mode, { pr: activePr, project, base: baseRef, head: headRef, tab }, "replace");
    },
    [mode, activePr, project, baseRef, headRef, syncUrl],
  );

  const locateEvidence = useCallback(
    (evidence: Evidence, jumpIndex?: number) => {
      if (!report) return;
      const file = report.files.find(
        (item) =>
          item.path === evidence.path ||
          item.old_path === evidence.path ||
          item.new_path === evidence.path,
      );
      if (!file) return;
      setSelectedPath(file.path);
      setFocusLines(evidence.lines ?? []);
      setSelectedRuleId(null);
      if (typeof jumpIndex === "number") {
        setActiveEvidenceIdx(jumpIndex);
      } else {
        const matchedIdx = jumpableEvidence.findIndex(
          (item) =>
            item.evidence.path === file.path &&
            item.evidence.node_id === evidence.node_id &&
            JSON.stringify(item.evidence.lines) === JSON.stringify(evidence.lines),
        );
        if (matchedIdx >= 0) setActiveEvidenceIdx(matchedIdx);
      }
      openTab("code");
      window.setTimeout(() => {
        const targetLine = (evidence.lines ?? [])[0];
        if (targetLine != null) {
          const rows = [...document.querySelectorAll<HTMLElement>("[data-diff-old-line], [data-diff-new-line]")];
          const row = rows.find(
            (el) =>
              el.dataset.filePath === file.path &&
              (Number(el.dataset.diffOldLine) === targetLine || Number(el.dataset.diffNewLine) === targetLine),
          );
          if (row) {
            row.scrollIntoView({ behavior: "smooth", block: "center" });
            return;
          }
        }
        const card = document.getElementById(`diff-file-${encodeURIComponent(file.path)}`);
        card?.scrollIntoView({ behavior: "smooth", block: "start" });
      }, 90);
    },
    [report, jumpableEvidence, openTab],
  );

  const stepEvidence = useCallback(
    (direction: -1 | 1) => {
      if (!jumpableEvidence.length) return;
      const nextIdx = (activeEvidenceIdx + direction + jumpableEvidence.length) % jumpableEvidence.length;
      const target = jumpableEvidence[nextIdx];
      if (target) locateEvidence(target.evidence, nextIdx);
    },
    [jumpableEvidence, activeEvidenceIdx, locateEvidence],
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

  // Initial boot: fetch catalog, presets, samples, and restore URL context
  useEffect(() => {
    let cancelled = false;

    Promise.all([
      fetchRuleCatalog().catch(() => null),
      fetchPresets().catch(() => null),
      fetchSamples().catch(() => null),
    ]).then(([catRes, presetRes, sampleRes]) => {
      if (cancelled) return;
      const recent = readRecentProjects();
      setRecentProjects(recent);
      if (catRes?.rules) setCatalog(catRes.rules);
      if (presetRes?.presets?.length) {
        setPresets(presetRes.presets);
        const def = presetRes.presets.find((p) => p.preset === presetRes.default_preset) ?? presetRes.presets[0];
        if (def) {
          const initCfg = configFromPreset(def);
          setDraftConfig(initCfg);
          setAppliedConfig(initCfg);
        }
      }
      if (sampleRes) {
        setDataset(sampleRes);
        if (sampleRes.default_preset) setDatasetPreset(sampleRes.default_preset);
      }

      const query = new URLSearchParams(window.location.search);
      const requestedTab = query.get("tab") as TabId | null;
      const safeTab: TabId = requestedTab && VALID_TABS.includes(requestedTab) ? requestedTab : "overview";
      const requestedPr = Number(query.get("pr"));
      if (requestedPr && sampleRes?.prs.some((item) => item.pr_number === requestedPr && item.status === "ok")) {
        void loadSamplePr(requestedPr, safeTab, undefined, "replace");
        return;
      }
      const requestedProj = query.get("project");
      const matchedRecent = recent.find((item) => item.project_id === requestedProj);
      if (matchedRecent) {
        setProjectPath(matchedRecent.path);
        void loadProject(matchedRecent.path, false);
      }
    });

    return () => {
      cancelled = true;
    };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  return {
    catalog,
    catalogMap,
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
    jumpableEvidence,
    activeEvidenceIdx,
    sampleDrawerOpen,
    setSampleDrawerOpen,
    projectModalOpen,
    setProjectModalOpen,
    selectedRuleId,
    setSelectedRuleId,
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
    swapBranches,
    applyConfig,
    selectAndApplyPreset,
    resetConfigToPreset,
    openSampleExperience,
    chooseSamplePr,
    stepSamplePr,
    locateEvidence,
    stepEvidence,
    downloadReport,
  };
}
