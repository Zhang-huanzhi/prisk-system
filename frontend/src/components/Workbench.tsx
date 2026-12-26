"use client";

import { useMemo, useState } from "react";
import { AlertCircle, Check, Compass, LoaderCircle } from "lucide-react";
import { buildTypicalCaseGuides } from "@/lib/workbench-insights";
import type { WorkbenchState } from "@/hooks/useWorkbench";
import { TopContextBar } from "@/components/layout/TopContextBar";
import { ReviewSidebar } from "@/components/layout/ReviewSidebar";
import { PrHeaderBar } from "@/components/layout/PrHeaderBar";
import { WelcomeLauncher } from "@/components/source/WelcomeLauncher";
import { OverviewTab } from "@/components/overview/OverviewTab";
import { CodeReviewTab } from "@/components/code-review/CodeReviewTab";
import { RulesTab } from "@/components/rules/RulesTab";
import { PolicyTab } from "@/components/policy/PolicyTab";

type Props = {
  wb: WorkbenchState;
};

export function Workbench({ wb }: Props) {
  const [rulesFilterIntent, setRulesFilterIntent] = useState<{ filter: string; nonce: number }>({
    filter: "all",
    nonce: 0,
  });

  const typicalGuides = useMemo(
    () =>
      buildTypicalCaseGuides(
        wb.dataset,
        wb.dataset?.config_snapshot?.thresholds?.high ?? 65,
      ),
    [wb.dataset],
  );

  const openRulesWithFilter = (stateFilter = "all") => {
    setRulesFilterIntent((prev) => ({ filter: stateFilter, nonce: prev.nonce + 1 }));
    wb.openTab("rules");
  };

  // Empty state inside Workbench view when no report is active yet
  if (!wb.report && !wb.busy) {
    return (
      <WelcomeLauncher
        path={wb.projectPath}
        setPath={wb.setProjectPath}
        project={wb.project}
        baseRef={wb.baseRef}
        setBaseRef={wb.setBaseRef}
        headRef={wb.headRef}
        setHeadRef={wb.setHeadRef}
        recentProjects={wb.recentProjects}
        dataset={wb.dataset}
        busy={wb.projectBusy || wb.busy}
        error={wb.error}
        onLoadProject={(p) => void wb.loadProject(p, false)}
        onAnalyze={() =>
          wb.project &&
          void wb.analyzeBranch(
            wb.project,
            wb.baseRef,
            wb.headRef,
            { preset: wb.draftConfig?.preset ?? "balanced" },
          )
        }
        onLaunchSample={() => void wb.openSampleExperience(false)}
        onBrowseSamples={() => void wb.openSampleExperience(true)}
        onChooseSamplePr={wb.chooseSamplePr}
      />
    );
  }

  return (
    <div className="flex min-h-0 flex-1 flex-col">
      <TopContextBar
        mode={wb.mode}
        project={wb.project}
        baseRef={wb.baseRef}
        headRef={wb.headRef}
        report={wb.report}
        dataset={wb.dataset}
        activePr={wb.activePr}
        busy={wb.busy}
        projectBusy={wb.projectBusy}
        exporting={wb.exporting}
        sidebarCollapsed={wb.sidebarCollapsed}
        onToggleSidebar={() => wb.setSidebarCollapsed((v) => !v)}
        onOpenProjectModal={() => wb.setProjectModalOpen(true)}
        onOpenSampleDrawer={() => wb.setSampleDrawerOpen(true)}
        onSwitchToSample={() => void wb.openSampleExperience(false)}
        onSwitchBranches={(nextBase, nextHead) => {
          wb.setBaseRef(nextBase);
          wb.setHeadRef(nextHead);
          if (wb.project && nextBase && nextHead && nextBase !== nextHead) {
            void wb.analyzeBranch(wb.project, nextBase, nextHead, wb.branchSafeConfig(), false);
          }
        }}
        onSwapBranches={wb.swapBranches}
        onRefreshBranches={() => void wb.refreshProjectBranches()}
        onForceRefresh={() =>
          wb.project &&
          void wb.analyzeBranch(wb.project, wb.baseRef, wb.headRef, wb.branchSafeConfig(), true)
        }
        onStepSample={wb.stepSamplePr}
        onExport={(fmt) => void wb.downloadReport(fmt)}
      />

      <div className="flex min-h-0 flex-1">
        {!wb.sidebarCollapsed && (
          <ReviewSidebar
            report={wb.report}
            catalog={wb.catalog}
            catalogMap={wb.catalogMap}
            packMap={wb.packMap}
            scoreDelta={wb.scoreDelta}
            onLocateEvidence={(ev) => wb.locateEvidence(ev)}
            onOpenRuleCard={wb.openRuleDrawer}
            onOpenRulesTab={openRulesWithFilter}
            onOpenPolicyTab={() => wb.openTab("policy")}
          />
        )}

        <main className="flex min-w-0 flex-1 flex-col">
          <PrHeaderBar
            report={wb.report}
            mode={wb.mode}
            activeTab={wb.activeTab}
            isDirty={wb.isDirty}
            packMap={wb.packMap}
            onSelectTab={(tab) => {
              if (tab === "rules") {
                openRulesWithFilter("all");
              } else {
                wb.openTab(tab);
              }
            }}
            onInspectExcludedByStack={() => openRulesWithFilter("excluded_by_stack")}
            onInspectUnsupportedDeps={() => {
              wb.openTab("overview");
              window.requestAnimationFrame(() => {
                document
                  .getElementById("stack-transparency-panel")
                  ?.scrollIntoView({ behavior: "smooth", block: "center" });
              });
            }}
          />

          <div className="mx-auto w-full max-w-[1440px] flex-1 space-y-4 px-4 py-4 sm:px-6 sm:py-5">
            {/* Compact One-Click Typical Showcase Strip in Sample Mode */}
            {wb.mode === "sample" && typicalGuides.length > 0 && (
              <div className="flex flex-wrap items-center gap-1.5 rounded-lg border border-[#d8dee4] bg-white px-3 py-2 text-xs">
                <span className="mr-1 inline-flex items-center gap-1 font-medium text-[#59636e]">
                  <Compass size={13} className="text-[#0969da]" />
                  典型案例速切：
                </span>
                {typicalGuides.map((guide) => {
                  const active = guide.item.pr_number === wb.activePr;
                  return (
                    <button
                      key={guide.id}
                      type="button"
                      disabled={wb.busy}
                      onClick={() => wb.chooseSamplePr(guide.item)}
                      className={`inline-flex items-center gap-1.5 rounded-full border px-2.5 py-0.5 text-[11.5px] transition ${
                        active
                          ? "border-[#0969da] bg-[#ddf4ff] font-semibold text-[#0969da]"
                          : "border-[#d0d7de] bg-[#f6f8fa] text-[#1f2328] hover:border-[#0969da] hover:bg-white"
                      }`}
                      title={`${guide.shortTitle}：${guide.highlight}`}
                    >
                      <span className="font-mono font-semibold">#{guide.item.pr_number}</span>
                      <span>{guide.badge}</span>
                      <span className="font-mono text-[10.5px] opacity-80">{guide.item.score}分</span>
                    </button>
                  );
                })}
                <button
                  type="button"
                  onClick={() => wb.setSampleDrawerOpen(true)}
                  className="ml-auto text-[11.5px] font-medium text-[#0969da] hover:underline"
                >
                  全部 {wb.dataset?.counts.analyzable ?? 36} 条 →
                </button>
              </div>
            )}

            {wb.error && (
              <div className="flex items-center gap-2 rounded-md border border-[#ff8182] bg-[#ffebe9] px-4 py-2.5 text-xs text-[#cf222e]">
                <AlertCircle size={15} />
                <span>{wb.error}</span>
              </div>
            )}
            {wb.notice && (
              <div className="flex items-center gap-2 rounded-md border border-[#4ac26b] bg-[#dafbe1] px-4 py-2 text-xs font-medium text-[#1a7f37]">
                <Check size={14} />
                <span>{wb.notice}</span>
              </div>
            )}

            {!wb.report ? (
              <div className="flex items-center justify-center gap-2.5 rounded-lg border border-[#d0d7de] bg-white p-14 text-sm text-[#59636e]">
                <LoaderCircle size={20} className="animate-spin text-[#0969da]" />
                <span>正在加载变更和规则评估结果…</span>
              </div>
            ) : (
              <>
                {wb.activeTab === "overview" && (
                  <OverviewTab
                    key={wb.report.pr_number ?? wb.report.head_sha ?? "overview"}
                    report={wb.report}
                    catalogMap={wb.catalogMap}
                    packMap={wb.packMap}
                    totalCatalogRules={wb.catalog.length || 57}
                    baselineScore={wb.baselineScore}
                    scoreDelta={wb.scoreDelta}
                    onShowRules={openRulesWithFilter}
                    onShowCode={() => wb.openTab("code")}
                    onShowScoring={() => wb.openView("scoring")}
                    onOpenRuleCard={wb.openRuleDrawer}
                    onLocate={(ev) => wb.locateEvidence(ev)}
                  />
                )}

                {wb.activeTab === "code" && (
                  <CodeReviewTab
                    report={wb.report}
                    catalogMap={wb.catalogMap}
                    selectedPath={wb.selectedPath}
                    setSelectedPath={(path) => {
                      wb.setSelectedPath(path);
                      wb.setFocusLines([]);
                    }}
                    focusLines={wb.focusLines}
                    locateNonce={wb.locateNonce}
                    jumpableEvidence={wb.jumpableEvidence}
                    activeEvidenceIdx={wb.activeEvidenceIdx}
                    onStepEvidence={wb.stepEvidence}
                    onOpenRuleCard={wb.openRuleDrawer}
                  />
                )}

                {wb.activeTab === "rules" && (
                  <RulesTab
                    key={`${wb.report.pr_number ?? wb.report.head_sha ?? "rules"}-${rulesFilterIntent.nonce}`}
                    report={wb.report}
                    catalog={wb.catalog}
                    catalogMap={wb.catalogMap}
                    packs={wb.packs}
                    packMap={wb.packMap}
                    initialStateFilter={rulesFilterIntent.filter}
                    onLocate={(ev) => wb.locateEvidence(ev)}
                    onOpenRuleCard={wb.openRuleDrawer}
                  />
                )}

                {wb.activeTab === "policy" && wb.draftConfig && (
                  <PolicyTab
                    mode={wb.mode}
                    report={wb.report}
                    catalog={wb.catalog}
                    catalogMap={wb.catalogMap}
                    packs={wb.packs}
                    packMap={wb.packMap}
                    presets={wb.presets}
                    config={wb.draftConfig}
                    setConfig={wb.setDraftConfig}
                    isDirty={wb.isDirty}
                    predictedTier={wb.predictedTier}
                    busy={wb.busy}
                    baselineScore={wb.baselineScore}
                    onSelectPreset={(presetItem) => void wb.selectAndApplyPreset(presetItem)}
                    onRestoreAutoPacks={() => void wb.restoreAutoPacks()}
                    onApply={() => void wb.applyConfig()}
                    onReset={() => void wb.resetConfigToPreset()}
                  />
                )}
              </>
            )}

          </div>
        </main>
      </div>
    </div>
  );
}
