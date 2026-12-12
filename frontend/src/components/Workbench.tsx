"use client";

import { AlertCircle, Check, LoaderCircle } from "lucide-react";
import { useWorkbench } from "@/hooks/useWorkbench";
import { TopContextBar } from "@/components/layout/TopContextBar";
import { ReviewSidebar } from "@/components/layout/ReviewSidebar";
import { PrHeaderBar } from "@/components/layout/PrHeaderBar";
import { WelcomeLauncher } from "@/components/source/WelcomeLauncher";
import { ProjectSwitchModal } from "@/components/source/ProjectSwitchModal";
import { SampleDrawer } from "@/components/source/SampleDrawer";
import { OverviewTab } from "@/components/overview/OverviewTab";
import { CodeReviewTab } from "@/components/code-review/CodeReviewTab";
import { RulesTab } from "@/components/rules/RulesTab";
import { RuleDetailDrawer } from "@/components/rules/RuleDetailDrawer";
import { PolicyTab } from "@/components/policy/PolicyTab";

export function Workbench() {
  const wb = useWorkbench();

  // Landing screen when no report is active yet
  if (!wb.report && !wb.busy) {
    return (
      <>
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
        <SampleDrawer
          open={wb.sampleDrawerOpen}
          dataset={wb.dataset}
          presets={wb.presets}
          datasetPreset={wb.datasetPreset}
          datasetLoading={wb.datasetLoading}
          activePr={wb.activePr}
          onClose={() => wb.setSampleDrawerOpen(false)}
          onChangePreset={(presetName) => {
            const matched = wb.presets.find((p) => p.preset === presetName);
            if (matched) void wb.selectAndApplyPreset(matched);
            else void wb.refreshSamples(presetName);
          }}
          onChoosePr={wb.chooseSamplePr}
        />
      </>
    );
  }

  return (
    <div className="flex min-h-screen flex-col bg-[#f6f8fa] text-[#1f2328]">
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
            onOpenRuleCard={(id) => wb.setSelectedRuleId(id)}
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
                <span>正在解析提交快照并执行 {Object.keys(wb.catalogMap).length || 36} 条活跃规则…</span>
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
                    onOpenRuleCard={(id) => wb.setSelectedRuleId(id)}
                  />
                )}

                {wb.activeTab === "rules" && (
                  <RulesTab
                    report={wb.report}
                    catalog={wb.catalog}
                    catalogMap={wb.catalogMap}
                    onLocate={(ev) => wb.locateEvidence(ev)}
                    onOpenRuleCard={(id) => wb.setSelectedRuleId(id)}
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

            <footer className="flex flex-wrap items-center justify-between gap-2 border-t border-[#d8dee4] pt-3 text-[11px] text-[#59636e]">
              <span>
                Prisk-System v2.0 · {wb.report?.schema_version ?? "prisk.v2"} ·{" "}
                {wb.report?.config_snapshot?.schema_version ?? "config.snapshot.v2"}
              </span>
              <span>复核优先级仅用于人工排序，不代表缺陷概率或代码安全证明</span>
            </footer>
          </div>
        </main>
      </div>

      {/* Modals & Drawers */}
      <ProjectSwitchModal
        open={wb.projectModalOpen}
        path={wb.projectPath}
        setPath={wb.setProjectPath}
        recentProjects={wb.recentProjects}
        busy={wb.projectBusy || wb.busy}
        onClose={() => wb.setProjectModalOpen(false)}
        onLoadAndAnalyze={(p) => void wb.loadProject(p, true)}
      />

      <SampleDrawer
        open={wb.sampleDrawerOpen}
        dataset={wb.dataset}
        presets={wb.presets}
        datasetPreset={wb.datasetPreset}
        datasetLoading={wb.datasetLoading}
        activePr={wb.activePr}
        onClose={() => wb.setSampleDrawerOpen(false)}
        onChangePreset={(presetName) => {
          const matched = wb.presets.find((p) => p.preset === presetName);
          if (matched) void wb.selectAndApplyPreset(matched);
          else void wb.refreshSamples(presetName);
        }}
        onChoosePr={wb.chooseSamplePr}
      />

      <RuleDetailDrawer
        ruleId={wb.selectedRuleId}
        ruleMeta={wb.selectedRuleId ? wb.catalogMap.get(wb.selectedRuleId) : undefined}
        report={wb.report}
        config={wb.draftConfig}
        onClose={() => wb.setSelectedRuleId(null)}
        onLocate={(ev) => wb.locateEvidence(ev)}
      />
    </div>
  );
}
