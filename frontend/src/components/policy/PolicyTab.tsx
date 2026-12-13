"use client";

import { Check, LoaderCircle, ShieldAlert, Zap } from "lucide-react";
import { gatekeeperSummary, rerunTierLabel } from "@/lib/formatters";
import type { AuditConfig, PresetItem, Report, RuleCatalogItem } from "@/types/audit";
import { RiskPill } from "@/components/shared/Badges";
import { PresetGrid } from "./PresetGrid";
import { RuleWeightsMatrix } from "./RuleWeightsMatrix";
import { ThresholdsSidebar } from "./ThresholdsSidebar";

type Props = {
  report: Report;
  catalog: RuleCatalogItem[];
  catalogMap: Map<string, RuleCatalogItem>;
  presets: PresetItem[];
  config: AuditConfig;
  setConfig: React.Dispatch<React.SetStateAction<AuditConfig | null>>;
  isDirty: boolean;
  predictedTier: "tier1" | "tier2";
  busy: boolean;
  baselineScore: number | null;
  onSelectPreset: (item: PresetItem) => void;
  onApply: () => void;
  onReset: () => void;
};

export function PolicyTab({
  report,
  catalog,
  catalogMap,
  presets,
  config,
  setConfig,
  isDirty,
  predictedTier,
  busy,
  baselineScore,
  onSelectPreset,
  onApply,
  onReset,
}: Props) {
  const gatekeeper = gatekeeperSummary(report, catalogMap);

  const toggleRule = (ruleId: string) => {
    setConfig((curr) => {
      if (!curr) return curr;
      const enabled = curr.enabled_rules.includes(ruleId);
      const nextRules = enabled
        ? curr.enabled_rules.filter((id) => id !== ruleId)
        : [...curr.enabled_rules, ruleId];
      const nextWeights = { ...curr.rule_weights };
      if (!enabled && (nextWeights[ruleId] ?? 0) === 0) {
        nextWeights[ruleId] = catalogMap.get(ruleId)?.default_weight ?? 2;
      }
      return { ...curr, enabled_rules: nextRules, rule_weights: nextWeights };
    });
  };

  const updateWeight = (ruleId: string, weight: number) => {
    setConfig((curr) => {
      if (!curr) return curr;
      return {
        ...curr,
        rule_weights: { ...curr.rule_weights, [ruleId]: weight },
      };
    });
  };

  return (
    <div className="space-y-5 pb-16">
      {/* Live Scoring Summary */}
      <section className="grid gap-4 rounded-lg border border-[#d0d7de] bg-white p-4 sm:grid-cols-3">
        <div>
          <span className="text-xs text-[#59636e]">当前分析评分</span>
          <div className="mt-1 flex items-center gap-2">
            <strong className="text-2xl font-bold text-[#1f2328]">
              {report.score}
              <small className="text-sm font-normal text-[#59636e]">/100</small>
            </strong>
            <RiskPill level={report.risk_level} />
          </div>
        </div>
        <div>
          <span className="text-xs text-[#59636e]">累计风险权重（指数饱和映射）</span>
          <strong className="mt-1 block text-2xl font-bold text-[#1f2328]">
            {report.score_basis.earned_points}{" "}
            <small className="text-sm font-normal text-[#59636e]">pts</small>
          </strong>
          <small className="text-xs text-[#59636e]">
            锚点 k={report.score_basis.saturation_anchor ?? 12} · 启用权重上限 {report.score_basis.maximum_points} pts
          </small>
        </div>
        <div>
          <span className="text-xs text-[#59636e]">快照指纹与重跑层级</span>
          <strong className="mt-1 block font-mono text-base font-semibold text-[#1f2328]">
            #{report.config_snapshot?.config_digest.slice(0, 10) ?? "—"}
          </strong>
          <small className="text-xs text-[#59636e]">
            {rerunTierLabel(report.snapshot_meta)} · 基线分 {baselineScore ?? report.score}
          </small>
        </div>
      </section>

      {gatekeeper && (
        <div className="flex items-center gap-2.5 rounded-lg border border-[#ff8182] bg-[#ffebe9] px-4 py-3 text-xs font-medium text-[#cf222e]">
          <ShieldAlert size={16} className="shrink-0" />
          <span>{gatekeeper.text}</span>
        </div>
      )}

      <PresetGrid
        presets={presets}
        totalRules={catalog.length || 36}
        config={config}
        report={report}
        busy={busy}
        onSelectPreset={onSelectPreset}
        onReset={onReset}
      />

      <div className="grid gap-4 lg:grid-cols-[1fr_300px]">
        <RuleWeightsMatrix
          catalog={catalog}
          config={config}
          onToggleRule={toggleRule}
          onUpdateWeight={updateWeight}
        />
        <ThresholdsSidebar
          config={config}
          setConfig={setConfig}
          isDirty={isDirty}
          busy={busy}
          onApply={onApply}
        />
      </div>

      {/* Sticky Dirty-State Apply Bar */}
      {isDirty && (
        <div className="fixed right-6 bottom-5 left-6 z-40 mx-auto flex max-w-2xl items-center justify-between gap-3 rounded-lg border border-[#0969da] bg-[#1f2328] px-4 py-2.5 text-xs text-white shadow-xl">
          <div className="flex items-center gap-2">
            <Zap size={15} className="text-[#54aeff]" />
            <span>
              有未应用的策略更改 · 预计触发{" "}
              <strong className="text-[#79c0ff]">
                {predictedTier === "tier1" ? "Tier 1（复用 AST 重算规则）" : "Tier 2（仅重算评分）"}
              </strong>
            </span>
          </div>
          <div className="flex items-center gap-2">
            <button
              type="button"
              onClick={onReset}
              disabled={busy}
              className="rounded border border-white/25 px-2.5 py-1 text-xs text-white/90 hover:bg-white/10"
            >
              还原默认
            </button>
            <button
              type="button"
              onClick={onApply}
              disabled={busy}
              className="inline-flex items-center gap-1 rounded bg-[#1f883d] px-3 py-1 text-xs font-semibold text-white hover:bg-[#1a7f37]"
            >
              {busy ? <LoaderCircle size={13} className="animate-spin" /> : <Check size={13} />}
              立即应用
            </button>
          </div>
        </div>
      )}
    </div>
  );
}
