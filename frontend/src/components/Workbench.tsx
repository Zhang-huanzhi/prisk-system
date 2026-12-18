"use client";

import { AlertCircle, Check, LoaderCircle } from "lucide-react";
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
          wb.project && void wb.analyzeBranch(wb.project, wb.baseRef, wb.headRef, wb.draftConfig ?? undefined)
        }
        onLaunchSample={() => void wb.openSampleExperience(false)}
        onBrowseSamples={() => void wb.openSampleExperience(true)}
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
            void wb.analyzeBranch(wb.project, nextBase, nextHead, wb.appliedConfig ?? undefined, false);
          }
        }}
        onSwapBranches={wb.swapBranches}
        onRefreshBranches={() => void wb.refreshProjectBranches()}
        onForceRefresh={() =>
          wb.project &&
          void wb.analyzeBranch(wb.project, wb.baseRef, wb.headRef, wb.appliedConfig ?? undefined, true)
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
            scoreDelta={wb.scoreDelta}
            onLocateEvidence={(ev) => wb.locateEvidence(ev)}
            onOpenRuleCard={wb.openRuleDrawer}
            onOpenRulesTab={() => wb.openTab("rules")}
            onOpenPolicyTab={() => wb.openTab("policy")}
          />
        )}

        <main className="flex min-w-0 flex-1 flex-col">
          <PrHeaderBar
            report={wb.report}
            mode={wb.mode}
            activeTab={wb.activeTab}
            isDirty={wb.isDirty}
            onSelectTab={wb.openTab}
          />

          <div className="mx-auto w-full max-w-[1440px] flex-1 space-y-4 px-6 py-5">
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
                    report={wb.report}
                    catalogMap={wb.catalogMap}
                    baselineScore={wb.baselineScore}
                    onShowRules={() => wb.openTab("rules")}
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
                    jumpableEvidence={wb.jumpableEvidence}
                    activeEvidenceIdx={wb.activeEvidenceIdx}
                    onStepEvidence={wb.stepEvidence}
                    onOpenRuleCard={wb.openRuleDrawer}
                  />
                )}

                {wb.activeTab === "rules" && (
                  <RulesTab
                    report={wb.report}
                    catalog={wb.catalog}
                    catalogMap={wb.catalogMap}
                    onLocate={(ev) => wb.locateEvidence(ev)}
                    onOpenRuleCard={wb.openRuleDrawer}
                  />
                )}

                {wb.activeTab === "policy" && wb.draftConfig && (
                  <PolicyTab
                    report={wb.report}
                    catalog={wb.catalog}
                    catalogMap={wb.catalogMap}
                    presets={wb.presets}
                    config={wb.draftConfig}
                    setConfig={wb.setDraftConfig}
                    isDirty={wb.isDirty}
                    predictedTier={wb.predictedTier}
                    busy={wb.busy}
                    baselineScore={wb.baselineScore}
                    onSelectPreset={(presetItem) => void wb.selectAndApplyPreset(presetItem)}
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
