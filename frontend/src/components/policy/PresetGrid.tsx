"use client";

import { Check, RotateCcw } from "lucide-react";
import type { AuditConfig, PresetItem, Report } from "@/types/audit";

type Props = {
  presets: PresetItem[];
  totalRules: number;
  config: AuditConfig;
  report: Report;
  busy: boolean;
  onSelectPreset: (item: PresetItem) => void;
  onReset: () => void;
};

export function PresetGrid({
  presets,
  totalRules,
  config,
  report,
  busy,
  onSelectPreset,
  onReset,
}: Props) {
  return (
    <section>
      <div className="mb-2.5 flex items-center justify-between">
        <div>
          <h2 className="text-sm font-semibold text-[#1f2328]">4 套 DRF 场景预设（点击即生效）</h2>
          <p className="text-xs text-[#59636e]">
            按审查目标裁剪规则子集、权重侧重与分级阈值（共 {totalRules} 条活跃规则），切换自动触发局部重跑
          </p>
        </div>
        <button type="button" onClick={onReset} disabled={busy} className="primer-btn text-xs">
          <RotateCcw size={13} /> 恢复均衡全量基线
        </button>
      </div>

      <div className="grid gap-3 md:grid-cols-2 xl:grid-cols-4">
        {presets.map((item) => {
          const active = config.preset === item.preset && !report.config_snapshot?.customized;
          const deepDepth = item.rule_thresholds?.["code.deep_control_flow"]?.max_depth ?? 4;
          const secretLen = item.rule_thresholds?.["code.hardcoded_secret"]?.min_length ?? 8;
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
                <div className="mt-0.5 flex items-center justify-between gap-2">
                  <code className="font-mono text-[11px] text-[#59636e]">{item.preset}</code>
                  <span className="rounded-full bg-[#eaeef2] px-1.5 py-0.5 font-mono text-[10px] font-semibold text-[#1f2328]">
                    {item.enabled_rule_count}/{totalRules} 规则
                  </span>
                </div>
                <p className="mt-2 text-xs leading-relaxed text-[#59636e]">{item.description}</p>
              </div>
              <div className="mt-3 flex flex-wrap gap-1.5 border-t border-[#d8dee4] pt-2 font-mono text-[11px] text-[#59636e]">
                <span>
                  阈值 {item.thresholds.medium}/{item.thresholds.high}
                </span>
                <span>·</span>
                <span>深度&gt;{deepDepth}</span>
                <span>·</span>
                <span>密钥≥{secretLen}</span>
              </div>
            </button>
          );
        })}
      </div>
    </section>
  );
}
