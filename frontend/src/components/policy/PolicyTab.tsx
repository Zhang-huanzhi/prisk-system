"use client";

import { Check, LoaderCircle, RotateCcw, ShieldAlert, Zap } from "lucide-react";
import {
  DOMAIN_LABELS,
  DOMAIN_ORDER,
  gatekeeperSummary,
  rerunTierLabel,
} from "@/lib/formatters";
import type { AuditConfig, PresetItem, Report, RuleCatalogItem } from "@/types/audit";
import { DomainIcon, GatekeeperPill, RiskPill } from "@/components/shared/Badges";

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
  const deepDepth = config.rule_thresholds?.["code.deep_control_flow"]?.max_depth ?? 4;
  const secretLen = config.rule_thresholds?.["code.hardcoded_secret"]?.min_length ?? 8;

  const toggleRule = (ruleId: string) => {
    setConfig((curr) => {
      if (!curr) return curr;
      const enabled = curr.enabled_rules.includes(ruleId);
      const nextRules = enabled
        ? curr.enabled_rules.filter((id) => id !== ruleId)
        : [...curr.enabled_rules, ruleId];
      return { ...curr, enabled_rules: nextRules };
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

  const rulesByDomain = DOMAIN_ORDER.map((domain) => ({
    domain,
    label: DOMAIN_LABELS[domain],
    items: catalog.filter((r) => r.domain === domain),
  })).filter((g) => g.items.length > 0);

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
          <span className="text-xs text-[#59636e]">计分依据（已得 / 可得权重）</span>
          <strong className="mt-1 block text-2xl font-bold text-[#1f2328]">
            {report.score_basis.earned_points}{" "}
            <small className="text-sm font-normal text-[#59636e]">/ {report.score_basis.maximum_points}</small>
          </strong>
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

      {/* 4 Calibrated Presets */}
      <section>
        <div className="mb-2.5 flex items-center justify-between">
          <div>
            <h2 className="text-sm font-semibold text-[#1f2328]">4 套实证校准场景预设（点击即生效）</h2>
            <p className="text-xs text-[#59636e]">均基于 23 条活跃研究规则（默认关闭高噪全局可变状态），切换自动触发局部重跑</p>
          </div>
          <button type="button" onClick={onReset} disabled={busy} className="primer-btn text-xs">
            <RotateCcw size={13} /> 恢复均衡基线
          </button>
        </div>

        <div className="grid gap-3 md:grid-cols-2 xl:grid-cols-4">
          {presets.map((item) => {
            const active = config.preset === item.preset && !report.config_snapshot?.customized;
            return (
              <button
                key={item.preset}
                type="button"
                disabled={busy}
                onClick={() => onSelectPreset(item)}
                className={`flex flex-col justify-between rounded-lg border p-3.5 text-left transition ${
                  active
                    ? "border-[#0969da] bg-[#ddf4ff]/35 ring-1 ring-[#0969da]"
                    : "border-[#d0d7de] bg-white hover:border-[#0969da]/60"
                }`}
              >
                <div>
                  <div className="flex items-center justify-between gap-2">
                    <strong className="text-[13px] font-semibold text-[#1f2328]">{item.name}</strong>
                    {active && <Check size={14} className="text-[#0969da]" />}
                  </div>
                  <code className="mt-0.5 block font-mono text-[11px] text-[#59636e]">{item.preset}</code>
                  <p className="mt-2 text-xs leading-relaxed text-[#59636e]">{item.description}</p>
                </div>
                <div className="mt-3 flex flex-wrap gap-1.5 border-t border-[#d8dee4] pt-2 font-mono text-[11px] text-[#59636e]">
                  <span>阈值 {item.thresholds.medium}/{item.thresholds.high}</span>
                  <span>·</span>
                  <span>深度&gt;{item.rule_thresholds?.["code.deep_control_flow"]?.max_depth ?? 4}</span>
                  <span>·</span>
                  <span>密钥≥{item.rule_thresholds?.["code.hardcoded_secret"]?.min_length ?? 8}</span>
                </div>
              </button>
            );
          })}
        </div>
      </section>

      {/* Weights Matrix + Threshold Panel */}
      <div className="grid gap-4 lg:grid-cols-[1fr_300px]">
        {/* Domain-Grouped 24 Rule Weights */}
        <section className="space-y-3">
          {rulesByDomain.map((group) => (
            <div key={group.domain} className="overflow-hidden rounded-lg border border-[#d0d7de] bg-white">
              <div className="flex items-center justify-between border-b border-[#d0d7de] bg-[#f6f8fa] px-4 py-2 text-xs font-semibold text-[#1f2328]">
                <span className="flex items-center gap-1.5">
                  <span className="text-[#0969da]">
                    <DomainIcon domain={group.domain} size={14} />
                  </span>
                  {group.label}
                </span>
                <span className="text-[#59636e]">
                  {group.items.filter((r) => config.enabled_rules.includes(r.rule_id)).length} / {group.items.length} 启用
                </span>
              </div>

              <div className="divide-y divide-[#d8dee4]">
                {group.items.map((rule) => {
                  const enabled = config.enabled_rules.includes(rule.rule_id);
                  const weight = config.rule_weights[rule.rule_id] ?? rule.default_weight;
                  return (
                    <div
                      key={rule.rule_id}
                      className={`flex flex-wrap items-center justify-between gap-3 px-4 py-2.5 text-xs ${
                        enabled ? "bg-white" : "bg-[#f6f8fa]/60 opacity-75"
                      }`}
                    >
                      <label className="flex min-w-[220px] flex-1 cursor-pointer items-start gap-2.5 select-none">
                        <input
                          type="checkbox"
                          checked={enabled}
                          onChange={() => toggleRule(rule.rule_id)}
                          className="mt-0.5 accent-[#0969da]"
                        />
                        <div>
                          <div className="flex flex-wrap items-center gap-1.5">
                            <strong className="font-semibold text-[#1f2328]">{rule.name}</strong>
                            {rule.gatekeeper && <GatekeeperPill compact />}
                            {rule.rule_id === "code.global_mutable_state" && (
                              <span className="rounded bg-[#fff8c5] px-1.5 py-0.5 text-[10px] text-[#9a6700]">
                                高噪默认关闭
                              </span>
                            )}
                          </div>
                          <code className="font-mono text-[11px] text-[#59636e]">{rule.rule_id}</code>
                        </div>
                      </label>

                      <div className="flex items-center gap-2.5">
                        <input
                          type="range"
                          min={0}
                          max={5}
                          step={1}
                          value={weight}
                          disabled={!enabled}
                          onChange={(e) => updateWeight(rule.rule_id, Number(e.target.value))}
                          className="w-24 accent-[#0969da]"
                        />
                        <output className="w-5 text-right font-mono text-xs font-semibold text-[#1f2328]">
                          {weight}
                        </output>
                      </div>
                    </div>
                  );
                })}
              </div>
            </div>
          ))}
        </section>

        {/* Right Sticky Thresholds Panel */}
        <aside className="sticky top-[68px] h-fit space-y-4 rounded-lg border border-[#d0d7de] bg-white p-4 text-xs">
          <div>
            <h3 className="text-sm font-semibold text-[#1f2328]">复核等级分段阈值</h3>
            <p className="mt-0.5 text-[#59636e]">修改触发 Tier 2（毫秒级仅重算评分）</p>

            {/* Visual 0-100 bar */}
            <div className="mt-3 flex h-2.5 w-full overflow-hidden rounded-full bg-[#d0d7de]">
              <div
                style={{ width: `${config.thresholds.medium}%` }}
                className="bg-[#2da44e]"
                title={`常规 < ${config.thresholds.medium}`}
              />
              <div
                style={{ width: `${Math.max(0, config.thresholds.high - config.thresholds.medium)}%` }}
                className="bg-[#d4a72c]"
                title={`建议复核 ${config.thresholds.medium}..${config.thresholds.high - 1}`}
              />
              <div
                style={{ width: `${Math.max(0, 100 - config.thresholds.high)}%` }}
                className="bg-[#cf222e]"
                title={`优先复核 ≥ ${config.thresholds.high}`}
              />
            </div>

            <div className="mt-3 grid grid-cols-2 gap-2.5">
              <label className="block">
                <span className="text-[#59636e]">建议复核 (medium)</span>
                <input
                  type="number"
                  min={0}
                  max={99}
                  value={config.thresholds.medium}
                  onChange={(e) =>
                    setConfig((c) =>
                      c ? { ...c, thresholds: { ...c.thresholds, medium: Number(e.target.value) } } : c,
                    )
                  }
                  className="mt-1 w-full rounded-md border border-[#d0d7de] px-2.5 py-1.5 font-mono text-xs text-[#1f2328]"
                />
              </label>
              <label className="block">
                <span className="text-[#59636e]">优先复核 (high)</span>
                <input
                  type="number"
                  min={1}
                  max={100}
                  value={config.thresholds.high}
                  onChange={(e) =>
                    setConfig((c) =>
                      c ? { ...c, thresholds: { ...c.thresholds, high: Number(e.target.value) } } : c,
                    )
                  }
                  className="mt-1 w-full rounded-md border border-[#d0d7de] px-2.5 py-1.5 font-mono text-xs text-[#1f2328]"
                />
              </label>
            </div>
          </div>

          <div className="border-t border-[#d8dee4] pt-4">
            <h3 className="text-sm font-semibold text-[#1f2328]">规则内部判定参数</h3>
            <p className="mt-0.5 text-[#59636e]">修改触发 Tier 1（复用 AST 重算受影响规则）</p>

            <div className="mt-3 space-y-3">
              <label className="block">
                <span className="text-[#59636e]">深层控制流最大嵌套深度 (2~10)</span>
                <input
                  type="number"
                  min={2}
                  max={10}
                  value={deepDepth}
                  onChange={(e) => {
                    const val = Math.max(2, Math.min(10, Number(e.target.value) || 4));
                    setConfig((c) =>
                      c
                        ? {
                            ...c,
                            rule_thresholds: {
                              ...c.rule_thresholds,
                              "code.deep_control_flow": { max_depth: val },
                            },
                          }
                        : c,
                    );
                  }}
                  className="mt-1 w-full rounded-md border border-[#d0d7de] px-2.5 py-1.5 font-mono text-xs text-[#1f2328]"
                />
              </label>

              <label className="block">
                <span className="text-[#59636e]">硬编码凭据最小字符长度 (4~32)</span>
                <input
                  type="number"
                  min={4}
                  max={32}
                  value={secretLen}
                  onChange={(e) => {
                    const val = Math.max(4, Math.min(32, Number(e.target.value) || 8));
                    setConfig((c) =>
                      c
                        ? {
                            ...c,
                            rule_thresholds: {
                              ...c.rule_thresholds,
                              "code.hardcoded_secret": { min_length: val },
                            },
                          }
                        : c,
                    );
                  }}
                  className="mt-1 w-full rounded-md border border-[#d0d7de] px-2.5 py-1.5 font-mono text-xs text-[#1f2328]"
                />
              </label>
            </div>
          </div>

          <button
            type="button"
            onClick={onApply}
            disabled={busy || !isDirty}
            className="primer-btn-primary w-full justify-center py-2"
          >
            {busy ? <LoaderCircle size={14} className="animate-spin" /> : <Zap size={14} />}
            应用配置并重算
          </button>
        </aside>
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
