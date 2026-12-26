"use client";

import { useMemo } from "react";
import { Check, LoaderCircle, Lock, Package, RotateCcw, ShieldAlert, Zap } from "lucide-react";
import {
  packSourceLabel,
  rerunTierLabel,
  resolveReportPackInfo,
  togglePackWithDependencies,
} from "@/lib/formatters";
import type {
  AnalysisMode,
  AuditConfig,
  PackSummary,
  PresetItem,
  Report,
  RuleCatalogItem,
} from "@/types/audit";
import { TermHint } from "@/components/shared/TermHint";
import { PresetGrid } from "./PresetGrid";
import { RuleWeightsMatrix } from "./RuleWeightsMatrix";
import { ThresholdsSidebar } from "./ThresholdsSidebar";

type Props = {
  mode: AnalysisMode;
  report: Report;
  catalog: RuleCatalogItem[];
  catalogMap: Map<string, RuleCatalogItem>;
  packs: PackSummary[];
  packMap: Map<string, PackSummary>;
  presets: PresetItem[];
  config: AuditConfig;
  setConfig: React.Dispatch<React.SetStateAction<AuditConfig | null>>;
  isDirty: boolean;
  predictedTier: "tier1" | "tier2";
  busy: boolean;
  baselineScore: number | null;
  onSelectPreset: (item: PresetItem) => void;
  onRestoreAutoPacks: () => void;
  onApply: () => void;
  onReset: () => void;
};

export function PolicyTab({
  mode,
  report,
  catalog,
  catalogMap,
  packs,
  packMap,
  presets,
  config,
  setConfig,
  isDirty,
  predictedTier,
  busy,
  baselineScore,
  onSelectPreset,
  onRestoreAutoPacks,
  onApply,
  onReset,
}: Props) {
  const packInfo = useMemo(() => resolveReportPackInfo(report), [report]);
  const activePacks = useMemo(
    () => (config.active_packs?.length ? config.active_packs : packInfo.activePacks),
    [config.active_packs, packInfo.activePacks],
  );
  const activePackSet = useMemo(() => new Set(activePacks), [activePacks]);
  const activeCatalog = useMemo(
    () => (activePackSet.size > 0 ? catalog.filter((r) => activePackSet.has(r.pack)) : catalog),
    [catalog, activePackSet],
  );
  const skippedPacks = useMemo(
    () => packs.map((p) => p.pack_id).filter((pid) => !activePackSet.has(pid)),
    [packs, activePackSet],
  );
  const excludedByStackCount = Math.max(0, catalog.length - activeCatalog.length);
  const isManualPackMode =
    mode === "project" && (config.packsOverride != null || packInfo.source === "cli_or_api");

  const togglePack = (targetPackId: string) => {
    if (mode !== "project" || packs.length === 0) return;
    setConfig((curr) => {
      if (!curr) return curr;
      const currentActive = curr.active_packs?.length ? curr.active_packs : packInfo.activePacks;
      const nextPacks = togglePackWithDependencies(currentActive, targetPackId, packs);
      const prevSet = new Set(currentActive);
      const nextSet = new Set(nextPacks);
      const presetObj =
        presets.find((p) => p.preset === (curr.preset ?? "balanced")) ?? presets[0];
      const presetEnabledSet = new Set(presetObj?.enabled_rules ?? []);

      const nextEnabled = curr.enabled_rules.filter((id) => {
        const rule = catalogMap.get(id);
        return !rule || nextSet.has(rule.pack);
      });
      const nextWeights: Record<string, number> = {};
      for (const [id, w] of Object.entries(curr.rule_weights)) {
        const rule = catalogMap.get(id);
        if (!rule || nextSet.has(rule.pack)) {
          nextWeights[id] = w;
        }
      }

      for (const rule of catalog) {
        if (nextSet.has(rule.pack) && !prevSet.has(rule.pack)) {
          const enableInPreset = presetObj ? presetEnabledSet.has(rule.rule_id) : rule.enabled_by_default;
          if (enableInPreset && !nextEnabled.includes(rule.rule_id)) {
            nextEnabled.push(rule.rule_id);
          }
          nextWeights[rule.rule_id] = enableInPreset
            ? (presetObj?.rule_weights[rule.rule_id] ?? rule.default_weight)
            : 0;
        }
      }

      return {
        ...curr,
        active_packs: nextPacks,
        packsOverride: nextPacks,
        enabled_rules: nextEnabled,
        rule_weights: nextWeights,
      };
    });
  };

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
      {/* Live Policy Context Strip */}
      <section className="grid gap-4 rounded-lg border border-[#d0d7de] bg-white p-4 sm:grid-cols-3">
        <div>
          <span className="inline-flex items-center gap-1 text-xs text-[#59636e]">
            累计去重权重
            <TermHint termKey="anchor_k" />
          </span>
          <strong className="mt-1 block text-2xl font-bold text-[#1f2328]">
            {report.score_basis.earned_points}{" "}
            <small className="text-sm font-normal text-[#59636e]">pts → {report.score} 分</small>
          </strong>
          <small className="text-xs text-[#59636e]">
            饱和锚点 k={report.score_basis.saturation_anchor ?? 12} · 基线分 {baselineScore ?? report.score}
          </small>
        </div>
        <div>
          <span className="inline-flex items-center gap-1 text-xs text-[#59636e]">
            红线抬升状态
            <TermHint termKey="gatekeeper" />
          </span>
          <div className="mt-1 flex items-center gap-1.5 text-sm font-semibold">
            {report.score_basis.gatekeeper_lift ? (
              <span className="inline-flex items-center gap-1 text-[#cf222e]">
                <ShieldAlert size={15} /> 已触发红线抬升
              </span>
            ) : (
              <span className="text-[#1f2328]">未触发红线</span>
            )}
          </div>
          <small className="text-xs text-[#59636e]">
            {report.score_basis.gatekeeper_lift
              ? "红线规则一票抬升不受调高阈值解除"
              : "调整规则包、权重或阈值后点击应用生效"}
          </small>
        </div>
        <div>
          <span className="inline-flex items-center gap-1 text-xs text-[#59636e]">
            重跑层级与配置快照
            <TermHint termKey="rerun_tier" align="right" />
          </span>
          <strong className="mt-1 block text-sm font-semibold text-[#1f2328]">
            {rerunTierLabel(report.snapshot_meta)}
          </strong>
          <small className="font-mono text-xs text-[#59636e]">
            快照 #{report.config_snapshot?.config_digest.slice(0, 10) ?? "—"} · 启用{" "}
            {config.enabled_rules.length}/{activeCatalog.length} 激活规则
            {excludedByStackCount > 0 ? `（按栈跳过 ${excludedByStackCount}）` : ""}
          </small>
        </div>
      </section>

      {/* Rule Pack Scope Selector (interactive in local project mode, read-only in curated DRF sample mode) */}
      {packs.length > 0 && (
        <section className="rounded-lg border border-[#d0d7de] bg-white p-4">
          <div className="mb-3 flex flex-wrap items-center justify-between gap-2">
            <div>
              <h2 className="inline-flex items-center gap-1.5 text-sm font-semibold text-[#1f2328]">
                <Package size={15} className="text-[#0969da]" />
                规则包作用域（Rule Packs）
                <span className="rounded-full bg-[#f6f8fa] px-2 py-0.5 text-[11px] font-medium text-[#526478]">
                  {isManualPackMode ? "手动覆盖模式" : packSourceLabel(packInfo.source)}
                </span>
              </h2>
              <p className="mt-0.5 text-xs text-[#59636e]">
                {mode === "project"
                  ? "当前已激活 " +
                    `${activePacks.length} / ${packs.length} 个规则包（${activeCatalog.length} 条规则）。勾选或取消框架包将自动维护前置依赖并触发 Tier 1 重跑。`
                  : `离线 DRF 样本固定激活 ${activePacks.length} 个基线规则包（${activeCatalog.length} 条规则）；切换至本地 Git 仓库后可手动调整规则包。`}
              </p>
            </div>
            {mode === "project" && isManualPackMode && (
              <button
                type="button"
                disabled={busy}
                onClick={onRestoreAutoPacks}
                className="primer-btn text-xs"
              >
                <RotateCcw size={13} /> 恢复自动探测
              </button>
            )}
          </div>

          <div className="grid gap-2 sm:grid-cols-2 lg:grid-cols-4">
            {packs.map((pack) => {
              const isActive = activePackSet.has(pack.pack_id);
              const locked = pack.always_on || mode !== "project";
              return (
                <button
                  key={pack.pack_id}
                  type="button"
                  disabled={locked || busy}
                  onClick={() => togglePack(pack.pack_id)}
                  title={pack.description}
                  className={`flex flex-col justify-between rounded-md border p-2.5 text-left transition ${
                    isActive
                      ? "border-[#0969da]/70 bg-[#edf6ff]/50"
                      : "border-[#d8dee4] bg-[#f6f8fa]/60 opacity-75"
                  } ${
                    !locked
                      ? "cursor-pointer hover:border-[#0969da] hover:opacity-100"
                      : "cursor-default"
                  }`}
                >
                  <div className="flex items-center justify-between gap-1.5">
                    <div className="flex min-w-0 items-center gap-1.5">
                      <span
                        className={`flex h-4 w-4 shrink-0 items-center justify-center rounded border text-[10px] ${
                          isActive
                            ? "border-[#0969da] bg-[#0969da] text-white"
                            : "border-[#afb8c1] bg-white text-transparent"
                        }`}
                      >
                        <Check size={11} />
                      </span>
                      <strong className="truncate text-xs font-semibold text-[#1f2328]">
                        {pack.display_name}
                      </strong>
                    </div>
                    {pack.always_on && (
                      <span
                        className="inline-flex shrink-0 items-center gap-0.5 rounded bg-[#eaeef2] px-1.5 py-0.2 text-[10px] text-[#526478]"
                        title="始终激活的通用基础规则包"
                      >
                        <Lock size={9} /> 常驻
                      </span>
                    )}
                  </div>
                  <div className="mt-1.5 flex flex-wrap items-center justify-between gap-1 text-[11px] text-[#59636e]">
                    <code className="font-mono">{pack.pack_id}</code>
                    <span>
                      {pack.rule_count} 条
                      {pack.requires?.length ? ` · 依赖 ${pack.requires.join("+")}` : ""}
                    </span>
                  </div>
                </button>
              );
            })}
          </div>
        </section>
      )}

      <PresetGrid
        presets={presets}
        activePacks={activePacks}
        catalogMap={catalogMap}
        config={config}
        report={report}
        busy={busy}
        onSelectPreset={onSelectPreset}
        onReset={onReset}
      />

      <div className="grid gap-4 lg:grid-cols-[1fr_300px]">
        <RuleWeightsMatrix
          catalog={activeCatalog}
          packMap={packMap}
          skippedPacks={skippedPacks}
          excludedByStackCount={excludedByStackCount}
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
