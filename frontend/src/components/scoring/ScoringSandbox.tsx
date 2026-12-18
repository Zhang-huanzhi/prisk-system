"use client";

import { useMemo, useState } from "react";
import { RotateCcw, ShieldAlert, Sliders } from "lucide-react";
import { DOMAIN_LABELS, DOMAIN_ORDER } from "@/lib/formatters";
import type { SandboxSelection } from "@/lib/scoring-model";
import type { PresetItem, RuleCatalogItem } from "@/types/audit";
import { DomainIcon } from "@/components/shared/Badges";

type Props = {
  presets: PresetItem[];
  catalog: RuleCatalogItem[];
  selectedPresetId: string;
  onSelectPresetId: (presetId: string) => void;
  selections: SandboxSelection[];
  onChangeSelections: (next: SandboxSelection[]) => void;
};

const OCCURRENCE_STEPS = [1, 2, 5, 32] as const;

export function ScoringSandbox({
  presets,
  catalog,
  selectedPresetId,
  onSelectPresetId,
  selections,
  onChangeSelections,
}: Props) {
  const [domainFilter, setDomainFilter] = useState<string>("all");

  const activePreset = useMemo(
    () => presets.find((p) => p.preset === selectedPresetId) ?? presets[0] ?? null,
    [presets, selectedPresetId],
  );

  const enabledSet = useMemo(
    () => new Set(activePreset?.enabled_rules ?? []),
    [activePreset],
  );

  const selectionMap = useMemo(
    () => new Map(selections.map((item) => [item.ruleId, item.occurrences])),
    [selections],
  );

  const visibleRules = useMemo(() => {
    return catalog.filter((rule) => {
      if (domainFilter !== "all" && rule.domain !== domainFilter) return false;
      return true;
    });
  }, [catalog, domainFilter]);

  const toggleRule = (ruleId: string) => {
    if (selectionMap.has(ruleId)) {
      onChangeSelections(selections.filter((item) => item.ruleId !== ruleId));
    } else {
      onChangeSelections([...selections, { ruleId, occurrences: 1 }]);
    }
  };

  const setOccurrences = (ruleId: string, occurrences: number) => {
    onChangeSelections(
      selections.map((item) =>
        item.ruleId === ruleId ? { ...item, occurrences } : item,
      ),
    );
  };

  const applyScenario = (kind: "dedup" | "gatekeeper_lift" | "multi_domain") => {
    if (!activePreset) return;
    const enabled = new Set(activePreset.enabled_rules);
    if (kind === "dedup") {
      const candidates: SandboxSelection[] = [
        { ruleId: "code.deep_control_flow", occurrences: 32 },
        { ruleId: "data.django_destructive_migration", occurrences: 2 },
        { ruleId: "code.swallowed_exception", occurrences: 5 },
      ].filter((item) => enabled.has(item.ruleId));
      onChangeSelections(
        candidates.length > 0
          ? candidates
          : activePreset.enabled_rules.slice(0, 2).map((ruleId, idx) => ({
              ruleId,
              occurrences: idx === 0 ? 32 : 2,
            })),
      );
      return;
    }
    if (kind === "gatekeeper_lift") {
      const gkRule =
        catalog.find((r) => r.gatekeeper && enabled.has(r.rule_id))?.rule_id ??
        activePreset.enabled_rules[0];
      onChangeSelections(gkRule ? [{ ruleId: gkRule, occurrences: 1 }] : []);
      return;
    }
    const picked: SandboxSelection[] = [];
    const seenDomains = new Set<string>();
    for (const rule of catalog) {
      if (!enabled.has(rule.rule_id)) continue;
      if (!seenDomains.has(rule.domain) && (activePreset.rule_weights[rule.rule_id] ?? 0) >= 3) {
        seenDomains.add(rule.domain);
        picked.push({ ruleId: rule.rule_id, occurrences: 1 });
      }
      if (picked.length >= 4) break;
    }
    onChangeSelections(picked);
  };

  if (!activePreset) return null;

  return (
    <section className="overflow-hidden rounded-xl border border-[#d0d7de] bg-white">
      <div className="flex flex-wrap items-center justify-between gap-2 border-b border-[#d0d7de] bg-[#f6f8fa] px-4 py-3">
        <div className="flex items-center gap-2">
          <Sliders size={16} className="text-[#0969da]" />
          <div>
            <h2 className="text-sm font-semibold text-[#14243a]">交互式算分试算（沙盒）</h2>
            <p className="text-xs text-[#526478]">
              勾选规则并调整同一规则的模拟命中次数（×1 / ×2 / ×5 / ×32），实时观察上方曲线与公式代入；试算不影响工作台状态。
            </p>
          </div>
        </div>

        <div className="flex flex-wrap items-center gap-2">
          <label className="flex items-center gap-1.5 text-xs text-[#526478]">
            <span>试算策略：</span>
            <select
              aria-label="选择试算策略"
              value={activePreset.preset}
              onChange={(e) => onSelectPresetId(e.target.value)}
              className="rounded-md border border-[#d0d7de] bg-white px-2 py-1 text-xs font-medium text-[#14243a]"
            >
              {presets.map((p) => (
                <option key={p.preset} value={p.preset}>
                  {p.name}（{p.thresholds.medium}/{p.thresholds.high}）
                </option>
              ))}
            </select>
          </label>
          <button
            type="button"
            onClick={() => onChangeSelections([])}
            className="inline-flex items-center gap-1 rounded-md border border-[#d0d7de] bg-white px-2.5 py-1 text-xs text-[#526478] hover:bg-[#eaeef2]"
          >
            <RotateCcw size={12} /> 清空
          </button>
        </div>
      </div>

      {/* Quick demo presets */}
      <div className="flex flex-wrap items-center justify-between gap-2 border-b border-[#eaeef2] bg-[#fbfcfe] px-4 py-2.5">
        <div className="flex flex-wrap items-center gap-2 text-xs">
          <span className="font-medium text-[#526478]">快捷演示：</span>
          <button
            type="button"
            onClick={() => applyScenario("dedup")}
            className="rounded-full border border-[#d0d7de] bg-white px-2.5 py-1 font-medium text-[#14243a] hover:border-[#0969da] hover:text-[#0969da]"
          >
            同规则重复 32 次（验证去重）
          </button>
          <button
            type="button"
            onClick={() => applyScenario("gatekeeper_lift")}
            className="rounded-full border border-[#ff8182] bg-[#ffebe9]/50 px-2.5 py-1 font-medium text-[#b4232a] hover:bg-[#ffebe9]"
          >
            仅 1 条红线（低分抬升等级）
          </button>
          <button
            type="button"
            onClick={() => applyScenario("multi_domain")}
            className="rounded-full border border-[#d0d7de] bg-white px-2.5 py-1 font-medium text-[#14243a] hover:border-[#0969da] hover:text-[#0969da]"
          >
            多域叠加越过优先阈值
          </button>
        </div>

        <div className="flex flex-wrap items-center gap-1 text-xs">
          <button
            type="button"
            onClick={() => setDomainFilter("all")}
            className={`rounded px-2 py-1 ${domainFilter === "all" ? "bg-[#0969da] text-white" : "text-[#526478] hover:bg-[#eaeef2]"}`}
          >
            全部
          </button>
          {DOMAIN_ORDER.map((domain) => (
            <button
              key={domain}
              type="button"
              onClick={() => setDomainFilter(domain)}
              className={`rounded px-2 py-1 ${domainFilter === domain ? "bg-[#0969da] text-white" : "text-[#526478] hover:bg-[#eaeef2]"}`}
            >
              {DOMAIN_LABELS[domain]}
            </button>
          ))}
        </div>
      </div>

      {/* Rule picker */}
      <div className="max-h-[300px] divide-y divide-[#eaeef2] overflow-y-auto">
        {visibleRules.map((rule) => {
          const enabled = enabledSet.has(rule.rule_id);
          const occurrences = selectionMap.get(rule.rule_id);
          const checked = occurrences !== undefined;
          const weight = activePreset.rule_weights[rule.rule_id] ?? 0;

          return (
            <div
              key={rule.rule_id}
              className={`flex flex-wrap items-center justify-between gap-2 px-4 py-2 text-xs ${
                !enabled
                  ? "bg-[#f6f8fa]/70 text-[#8c959f]"
                  : checked
                    ? "bg-[#edf6ff]/60"
                    : "hover:bg-[#f6f8fa]"
              }`}
            >
              <label className="flex min-w-0 flex-1 cursor-pointer items-center gap-2.5">
                <input
                  type="checkbox"
                  disabled={!enabled}
                  checked={checked && enabled}
                  onChange={() => toggleRule(rule.rule_id)}
                  className="h-3.5 w-3.5 accent-[#0969da]"
                />
                <span className={enabled ? "text-[#0969da]" : "text-[#8c959f]"}>
                  <DomainIcon domain={rule.domain} size={13} />
                </span>
                <span className="truncate font-medium text-[#14243a]">{rule.name}</span>
                {rule.gatekeeper && (
                  <span className="inline-flex shrink-0 items-center gap-0.5 rounded bg-[#ffebe9] px-1.5 py-0.5 text-[10px] font-semibold text-[#cf222e]">
                    <ShieldAlert size={10} /> 红线
                  </span>
                )}
                {!enabled && (
                  <span className="shrink-0 rounded bg-[#eaeef2] px-1.5 py-0.5 text-[10px] text-[#59636e]">
                    当前试算策略未启用
                  </span>
                )}
              </label>

              <div className="flex shrink-0 items-center gap-2">
                {checked && enabled && (
                  <div className="inline-flex items-center overflow-hidden rounded-md border border-[#d0d7de] bg-white">
                    {OCCURRENCE_STEPS.map((count) => (
                      <button
                        key={count}
                        type="button"
                        onClick={() => setOccurrences(rule.rule_id, count)}
                        className={`px-1.5 py-0.5 font-mono text-[11px] ${
                          occurrences === count
                            ? "bg-[#0969da] font-semibold text-white"
                            : "text-[#526478] hover:bg-[#f6f8fa]"
                        }`}
                        title={`模拟命中 ${count} 处线索（权重仍仅计 1 次）`}
                      >
                        ×{count}
                      </button>
                    ))}
                  </div>
                )}
                <span className="w-[52px] text-right font-mono font-semibold text-[#14243a]">
                  +{weight} pts
                </span>
              </div>
            </div>
          );
        })}
      </div>
    </section>
  );
}
