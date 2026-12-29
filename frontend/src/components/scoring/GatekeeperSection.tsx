"use client";

import { ArrowRight, Eye, LoaderCircle, ShieldAlert, X } from "lucide-react";
import { DOMAIN_LABELS, packDisplayName } from "@/lib/formatters";
import type { PackSummary, RuleCatalogItem } from "@/types/audit";
import { DomainIcon, PackPill } from "@/components/shared/Badges";
import { DisclosureSection } from "@/components/shared/DisclosureSection";

type Props = {
  gatekeeperRules: RuleCatalogItem[];
  packMap?: Map<string, PackSummary>;
  showcasePrs: {
    thresholdAndGatekeeperPr: number | null;
    liftedByGatekeeperPr: number | null;
  };
  activeShowcasePr: number | null;
  showcaseLoadingPr: number | null;
  onPreviewShowcasePr: (prNumber: number) => void;
  onClearShowcase: () => void;
  onInspectRule: (ruleId: string) => void;
};

export function GatekeeperSection({
  gatekeeperRules,
  packMap,
  showcasePrs,
  activeShowcasePr,
  showcaseLoadingPr,
  onPreviewShowcasePr,
  onClearShowcase,
  onInspectRule,
}: Props) {
  return (
    <section className="space-y-4 rounded-xl border border-[#d0d7de] bg-white p-5">
      <div className="flex flex-wrap items-start justify-between gap-2">
        <div>
          <h2 className="flex items-center gap-2 text-[17px] font-semibold text-[#14243a]">
            <ShieldAlert size={18} className="text-[#cf222e]" />
            红线（Gatekeeper）一票抬升机制
          </h2>
          <p className="mt-1 text-sm text-[#526478]">
            当变更命中以下 {gatekeeperRules.length || 5} 条高危破坏性红线且当前策略启用了对应规则时，复核等级直接抬升至
            <strong className="text-[#cf222e]">「优先复核」</strong>，但
            <strong className="text-[#14243a]">统计分本身保持不变</strong>，以保留原始风险权重信号。
          </p>
        </div>
        {activeShowcasePr !== null && (
          <button
            type="button"
            onClick={onClearShowcase}
            className="inline-flex items-center gap-1 rounded-md border border-[#d0d7de] bg-[#f6f8fa] px-2.5 py-1.5 text-xs font-medium text-[#1f2328] hover:bg-[#eaeef2]"
          >
            <X size={13} /> 退出红线示例预览（#{activeShowcasePr}）
          </button>
        )}
      </div>

      {/* Two Gatekeeper outcome cases */}
      <div className="grid gap-3 md:grid-cols-2">
        <div className="flex flex-col justify-between rounded-lg border border-[#ff8182] bg-[#ffebe9]/45 p-4">
          <div>
            <div className="flex items-center justify-between gap-2">
              <strong className="text-sm font-semibold text-[#b4232a]">情形一：统计分已达阈值 + 命中红线</strong>
              <span className="rounded-full bg-white px-2 py-0.5 font-mono text-[11px] font-semibold text-[#b4232a]">
                S ≥ high 且红线命中
              </span>
            </div>
            <p className="mt-2 text-xs leading-relaxed text-[#45576b]">
              多条规则叠加使统计分本身已超过优先复核阈值（如默认策略下 71 分 ≥ 65 分），同时命中红线规则。红线作为确定性高危信号保留展示，不额外加分。
            </p>
          </div>
          {showcasePrs.thresholdAndGatekeeperPr !== null && (
            <div className="mt-3 pt-2 border-t border-[#ff8182]/40">
              <button
                type="button"
                disabled={showcaseLoadingPr !== null}
                onClick={() => onPreviewShowcasePr(showcasePrs.thresholdAndGatekeeperPr!)}
                className={`inline-flex items-center gap-1.5 rounded-md px-3 py-1.5 text-xs font-semibold transition ${
                  activeShowcasePr === showcasePrs.thresholdAndGatekeeperPr
                    ? "bg-[#b4232a] text-white"
                    : "border border-[#ff8182] bg-white text-[#b4232a] hover:bg-[#ffebe9]"
                }`}
              >
                {showcaseLoadingPr === showcasePrs.thresholdAndGatekeeperPr ? (
                  <LoaderCircle size={13} className="animate-spin" />
                ) : (
                  <Eye size={13} />
                )}
                预览真实案例 #{showcasePrs.thresholdAndGatekeeperPr}（高分 + 红线）
              </button>
            </div>
          )}
        </div>

        <div className="flex flex-col justify-between rounded-lg border border-[#d4a72c] bg-[#fff8c5]/55 p-4">
          <div>
            <div className="flex items-center justify-between gap-2">
              <strong className="text-sm font-semibold text-[#804d00]">情形二：统计分未达阈值，红线抬升等级</strong>
              <span className="rounded-full bg-white px-2 py-0.5 font-mono text-[11px] font-semibold text-[#804d00]">
                S &lt; high → 优先复核
              </span>
            </div>
            <p className="mt-2 text-xs leading-relaxed text-[#45576b]">
              即使 PR 仅改动少量文件、统计分落于常规或建议复核区间（如 34 分 &lt; 65 分），只要命中破坏性迁移或权限放宽红线，复核等级仍强制抬升至「优先复核」，分数保持原值不变。
            </p>
          </div>
          {showcasePrs.liftedByGatekeeperPr !== null && (
            <div className="mt-3 pt-2 border-t border-[#d4a72c]/40">
              <button
                type="button"
                disabled={showcaseLoadingPr !== null}
                onClick={() => onPreviewShowcasePr(showcasePrs.liftedByGatekeeperPr!)}
                className={`inline-flex items-center gap-1.5 rounded-md px-3 py-1.5 text-xs font-semibold transition ${
                  activeShowcasePr === showcasePrs.liftedByGatekeeperPr
                    ? "bg-[#9a6700] text-white"
                    : "border border-[#d4a72c] bg-white text-[#804d00] hover:bg-[#fff8c5]"
                }`}
              >
                {showcaseLoadingPr === showcasePrs.liftedByGatekeeperPr ? (
                  <LoaderCircle size={13} className="animate-spin" />
                ) : (
                  <Eye size={13} />
                )}
                预览真实案例 #{showcasePrs.liftedByGatekeeperPr}（低分红线抬升）
              </button>
            </div>
          )}
        </div>
      </div>

      {/* Gatekeeper rules from backend registry (collapsed by default to keep mechanism concise) */}
      {gatekeeperRules.length > 0 ? (
        <DisclosureSection
          compact
          title={`全部红线规则定义与触发条件（${gatekeeperRules.length} 条）`}
          summary={gatekeeperRules.map((r) => r.name).slice(0, 3).join(" · ") + (gatekeeperRules.length > 3 ? " 等" : "")}
        >
          <div className="grid gap-3 md:grid-cols-2 lg:grid-cols-3">
            {gatekeeperRules.map((rule) => (
              <div
                key={rule.rule_id}
                className="flex flex-col justify-between rounded-lg border border-[#dbe4ee] bg-[#f6f8fa] p-3.5"
              >
                <div>
                  <div className="flex flex-wrap items-center justify-between gap-2">
                    <span className="inline-flex items-center gap-1.5 text-xs font-medium text-[#526478]">
                      <DomainIcon domain={rule.domain} size={13} />
                      {DOMAIN_LABELS[rule.domain] ?? rule.domain}
                      {rule.pack && (
                        <PackPill
                          pack={rule.pack}
                          label={packDisplayName(rule.pack, packMap)}
                          alwaysOn={packMap?.get(rule.pack)?.always_on}
                          compact
                        />
                      )}
                    </span>
                    <span className="rounded bg-white px-1.5 py-0.5 font-mono text-[11px] font-semibold text-[#14243a]">
                      默认 +{rule.default_weight} pts
                    </span>
                  </div>
                  <h3 className="mt-1.5 text-sm font-semibold text-[#14243a]">{rule.name}</h3>
                  <code className="mt-0.5 block truncate font-mono text-[11px] text-[#59636e]">
                    {rule.rule_id}
                  </code>
                  <p className="mt-2 text-xs leading-relaxed text-[#45576b]">
                    {rule.gatekeeper_condition || rule.definition?.trigger || rule.trigger}
                  </p>
                </div>
                <button
                  type="button"
                  onClick={() => onInspectRule(rule.rule_id)}
                  className="mt-3 inline-flex items-center gap-1 text-xs font-semibold text-[#0969da] hover:underline"
                >
                  查阅完整规则卡片 <ArrowRight size={13} />
                </button>
              </div>
            ))}
          </div>
        </DisclosureSection>
      ) : (
        <p className="text-xs text-[#59636e]">规则目录加载后将显示全部红线规则及精确触发条件。</p>
      )}
    </section>
  );
}
