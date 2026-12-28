"use client";

import { useWorkbench } from "@/hooks/useWorkbench";
import { GlobalHeader } from "@/components/layout/GlobalHeader";
import { IntroPage } from "@/components/intro/IntroPage";
import { RuleKnowledgeBase } from "@/components/rules/RuleKnowledgeBase";
import { emptyFilters } from "@/lib/rule-browser";
import { ScoringModelPage } from "@/components/scoring/ScoringModelPage";
import { EvaluationPage } from "@/components/evaluation/EvaluationPage";
import { Workbench } from "@/components/Workbench";
import { ProjectSwitchModal } from "@/components/source/ProjectSwitchModal";
import { SampleDrawer } from "@/components/source/SampleDrawer";
import { RuleDetailDrawer } from "@/components/rules/RuleDetailDrawer";

export function AppShell() {
  const wb = useWorkbench();

  return (
    <div className="flex min-h-screen flex-col bg-[#f6f8fa] text-[#1f2328]">
      <GlobalHeader
        activeView={wb.activeView}
        ruleCount={wb.initializing || wb.unavailable.includes("规则目录") ? null : wb.catalog.length}
        report={wb.report}
        onSelectView={wb.openView}
      />

      <div className="flex min-h-0 flex-1 flex-col">
        {wb.unavailable.length > 0 && (
          <div role="alert" className="bg-[#fff8c5] px-5 py-3 text-center text-[#804d00]">
            {wb.unavailable.join("、")}暂时不可用，请检查本地服务。
            <button className="ml-3 underline" onClick={() => window.location.reload()}>刷新页面</button>
          </div>
        )}
        {wb.activeView !== "workbench" && wb.error && (
          <div role="alert" className="bg-[#ffebe9] p-3 text-center text-[#b4232a]">{wb.error}</div>
        )}
        {wb.activeView === "intro" && (
          <IntroPage
            {...wb}
            busy={wb.busy || wb.projectBusy}
            onLocal={() => {
              wb.openView("workbench");
              if (wb.report) wb.setProjectModalOpen(true);
            }}
          />
        )}

        {wb.activeView === "kb" && <RuleKnowledgeBase wb={wb} />}
        {wb.activeView === "scoring" && <ScoringModelPage wb={wb} />}
        {wb.activeView === "evaluation" && <EvaluationPage wb={wb} />}

        {wb.activeView === "workbench" && <Workbench wb={wb} />}
      </div>

      <footer className="border-t border-[#d8dee4] bg-white/70 px-6 py-3">
        <div className="mx-auto flex max-w-[1440px] flex-wrap items-center justify-between gap-2 text-[11px] text-[#59636e]">
          <span>后端代码变更风险分析与审查系统 · Prisk-System v2.1</span>
          <span>复核优先级仅用于人工排序，不代表缺陷概率或代码安全证明</span>
        </div>
      </footer>

      {/* Global Modals & Drawers */}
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
        catalogMap={wb.catalogMap}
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

      {wb.selectedRuleId && <RuleDetailDrawer
        key={wb.selectedRuleId}
        catalogMap={wb.catalogMap}
        packMap={wb.packMap}
        onSelect={wb.openRuleDrawer}
        ruleId={wb.selectedRuleId}
        rule={wb.catalogMap.get(wb.selectedRuleId)}
        report={wb.report}
        config={wb.draftConfig}
        onClose={wb.closeRuleDrawer}
        onBrowse={() => wb.browseRules(wb.selectedRuleId, emptyFilters)}
        onLocate={wb.locateEvidence}
      />}
    </div>
  );
}
