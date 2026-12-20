"use client";

import { LoaderCircle, Zap } from "lucide-react";
import type { AuditConfig } from "@/types/audit";
import { TermHint } from "@/components/shared/TermHint";

type Props = {
  config: AuditConfig;
  setConfig: React.Dispatch<React.SetStateAction<AuditConfig | null>>;
  isDirty: boolean;
  busy: boolean;
  onApply: () => void;
};

export function ThresholdsSidebar({
  config,
  setConfig,
  isDirty,
  busy,
  onApply,
}: Props) {
  const deepDepth = config.rule_thresholds?.["code.deep_control_flow"]?.max_depth ?? 4;
  const secretLen = config.rule_thresholds?.["code.hardcoded_secret"]?.min_length ?? 8;

  return (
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
        <div className="mt-1 flex items-center justify-between font-mono text-[10px] text-[#59636e]">
          <span>0</span>
          <span>M:{config.thresholds.medium}</span>
          <span>H:{config.thresholds.high}</span>
          <span>100</span>
        </div>
        <p className="mt-1.5 text-[11px] leading-relaxed text-[#59636e]">
          采用指数饱和标尺（k=12 <TermHint termKey="anchor_k" align="right" />），同一命中权重在不同规则子集预设下得分保持稳定。
        </p>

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
  );
}
