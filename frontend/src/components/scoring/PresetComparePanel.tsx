"use client";

import { AlertTriangle, ArrowRight, Check, Eye, LoaderCircle, ShieldAlert, X } from "lucide-react";
import {
  DOMAIN_LABELS,
  resolveReportPackInfo,
  riskLabel,
  scopePresetToPacks,
} from "@/lib/formatters";
import { diffScoringReports } from "@/lib/scoring-model";
import type { PresetItem, Report, RuleCatalogItem } from "@/types/audit";
import { DomainIcon, RiskPill } from "@/components/shared/Badges";

type Props = {
  presets: PresetItem[];
  catalogMap: Map<string, RuleCatalogItem>;
  baselineReport: Report | null;
  baselineLabel: string;
  isShowcaseMode: boolean;
  isWorkbenchDirty: boolean;
  previewPreset: PresetItem | null;
  previewReport: Report | null;
  previewLoadingId: string | null;
  previewError: string;
  applying: boolean;
  onPreviewPreset: (preset: PresetItem) => void;
  onClearPreview: () => void;
  onApplyPreset: (preset: PresetItem) => void;
  onOpenRule: (ruleId: string) => void;
};

function presetParamSummary(preset: PresetItem): string {
  const depth = preset.rule_thresholds?.["code.deep_control_flow"]?.max_depth ?? 4;
  const secretLen = preset.rule_thresholds?.["code.hardcoded_secret"]?.min_length ?? 8;
  const parts: string[] = [];
  if (depth !== 4) parts.push(`嵌套深度≤${depth}`);
  if (secretLen !== 8) parts.push(`凭据长度≥${secretLen}`);
  return parts.length > 0 ? parts.join(" · ") : "默认参数";
}

export function PresetComparePanel({
  presets,
  catalogMap,
  baselineReport,
  baselineLabel,
  isShowcaseMode,
  isWorkbenchDirty,
  previewPreset,
  previewReport,
  previewLoadingId,
  previewError,
  applying,
  onPreviewPreset,
  onClearPreview,
  onApplyPreset,
  onOpenRule,
}: Props) {
  const baselinePresetId =
    baselineReport?.config_snapshot?.preset ??
    baselineReport?.score_basis.configuration.preset ??
    null;
  const baselineCustomized = Boolean(baselineReport?.config_snapshot?.customized);
  const baselinePacks = resolveReportPackInfo(baselineReport).activePacks;

  const diff =
    baselineReport && previewReport
      ? diffScoringReports(baselineReport, previewReport, catalogMap)
      : null;

  return (
    <section className="overflow-hidden rounded-xl border border-[#d0d7de] bg-white">
      <div className="flex flex-wrap items-center justify-between gap-2 border-b border-[#d0d7de] bg-[#f6f8fa] px-5 py-3.5">
        <div>
          <h2 className="text-[17px] font-semibold text-[#14243a]">4 套场景审查策略对照</h2>
          <p className="mt-0.5 text-xs text-[#526478]">
            {baselineReport
              ? `当前以「${baselineLabel}」为对照基准。点击任意策略可无副作用预览差异，仅在显式点击「应用」后才替换工作台配置。`
              : "不同审查场景启用不同的规则子集与复核阈值。载入任意样本或本地仓库后，可实时对比同一变更在各策略下的评分差异。"}
          </p>
        </div>
        {previewPreset && (
          <button
            type="button"
            onClick={onClearPreview}
            className="inline-flex items-center gap-1 rounded-md border border-[#d0d7de] bg-white px-2.5 py-1.5 text-xs font-medium text-[#1f2328] hover:bg-[#eaeef2]"
          >
            <X size={13} /> 关闭策略预览
          </button>
        )}
      </div>

      {presets.length > 0 ? (
        <div className="overflow-x-auto">
          <table className="w-full min-w-[740px] text-left text-[13px]">
            <thead className="border-b border-[#dbe4ee] bg-[#fbfcfe] text-[#526478]">
              <tr>
                <th className="px-5 py-3 font-semibold">审查策略与适用场景</th>
                <th className="px-4 py-3 font-semibold whitespace-nowrap">启用规则</th>
                <th className="px-4 py-3 font-semibold whitespace-nowrap">含红线</th>
                <th className="px-4 py-3 font-semibold whitespace-nowrap">建议 / 优先阈值</th>
                <th className="px-4 py-3 font-semibold whitespace-nowrap">特殊参数</th>
                <th className="px-5 py-3 text-right font-semibold whitespace-nowrap">操作</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-[#eaeef2]">
              {presets.map((preset) => {
                const isBaseline =
                  baselineReport !== null &&
                  baselinePresetId === preset.preset &&
                  !baselineCustomized;
                const isPreviewing = previewPreset?.preset === preset.preset;
                const isLoading = previewLoadingId === preset.preset;
                const scoped = scopePresetToPacks(preset, baselinePacks, catalogMap);

                return (
                  <tr
                    key={preset.preset}
                    className={
                      isPreviewing
                        ? "bg-[#f5f0ff]/60"
                        : isBaseline
                          ? "bg-[#edf6ff]/50"
                          : "hover:bg-[#f6f8fa]/70"
                    }
                  >
                    <th className="px-5 py-3.5 align-top font-semibold text-[#14243a]">
                      <div className="flex flex-wrap items-center gap-2">
                        <span>{preset.name}</span>
                        <code className="rounded bg-[#f1f3f5] px-1.5 py-0.5 font-mono text-[11px] font-normal text-[#526478]">
                          {preset.preset}
                        </code>
                        {isBaseline && (
                          <span className="rounded-full bg-[#ddf4ff] px-2 py-0.5 text-[11px] font-semibold text-[#0969da]">
                            当前基准
                          </span>
                        )}
                        {isPreviewing && (
                          <span className="rounded-full bg-[#fbefff] px-2 py-0.5 text-[11px] font-semibold text-[#8250df]">
                            正在预览
                          </span>
                        )}
                      </div>
                      <p className="mt-1 max-w-[460px] text-xs leading-relaxed font-normal text-[#526478]">
                        {preset.description}
                      </p>
                    </th>
                    <td className="px-4 py-3.5 align-top font-mono font-semibold text-[#14243a]">
                      {scoped.enabledRules.length}
                      <span className="font-normal text-[#59636e]">/{scoped.activePackRuleCount}</span>
                    </td>
                    <td className="px-4 py-3.5 align-top font-mono text-[#526478]">
                      {scoped.gatekeeperCount} / {scoped.totalGatekeepersInPool}
                    </td>
                    <td className="px-4 py-3.5 align-top font-mono">
                      <span className="text-[#9a6700]">{preset.thresholds.medium}</span>
                      <span className="mx-1 text-[#8c959f]">/</span>
                      <strong className="text-[#cf222e]">{preset.thresholds.high}</strong>
                    </td>
                    <td className="px-4 py-3.5 align-top text-xs text-[#526478]">
                      {presetParamSummary(preset)}
                    </td>
                    <td className="px-5 py-3.5 text-right align-top whitespace-nowrap">
                      {baselineReport ? (
                        isBaseline ? (
                          <span className="text-xs text-[#59636e]">已生效</span>
                        ) : (
                          <button
                            type="button"
                            disabled={previewLoadingId !== null || applying}
                            onClick={() =>
                              isPreviewing ? onClearPreview() : onPreviewPreset(preset)
                            }
                            className={`inline-flex items-center gap-1.5 rounded-md px-3 py-1.5 text-xs font-semibold transition ${
                              isPreviewing
                                ? "bg-[#8250df] text-white hover:bg-[#6e40c9]"
                                : "border border-[#d0d7de] bg-white text-[#1f2328] hover:border-[#8250df] hover:text-[#8250df]"
                            }`}
                          >
                            {isLoading ? (
                              <LoaderCircle size={13} className="animate-spin" />
                            ) : (
                              <Eye size={13} />
                            )}
                            {isPreviewing ? "收起预览" : "对照预览"}
                          </button>
                        )
                      ) : (
                        <button
                          type="button"
                          disabled={applying}
                          onClick={() => onApplyPreset(preset)}
                          className="inline-flex items-center gap-1 rounded-md border border-[#d0d7de] bg-white px-2.5 py-1.5 text-xs font-medium text-[#0969da] hover:bg-[#edf6ff]"
                        >
                          设为默认策略
                        </button>
                      )}
                    </td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        </div>
      ) : (
        <p className="p-5 text-sm text-[#59636e]">暂无可对比的策略。</p>
      )}

      {previewError && (
        <div role="alert" className="border-t border-[#ff8182] bg-[#ffebe9] px-5 py-3 text-xs text-[#b4232a]">
          策略预览失败：{previewError}
        </div>
      )}

      {/* Side-by-side non-destructive preset comparison panel */}
      {diff && previewPreset && baselineReport && (
        <div className="border-t-2 border-[#8250df] bg-[#faf7ff] p-5">
          <div className="flex flex-wrap items-start justify-between gap-3">
            <div>
              <div className="flex flex-wrap items-center gap-2">
                <span className="rounded-full bg-[#8250df] px-2.5 py-0.5 text-[11px] font-semibold text-white">
                  无副作用策略预览
                </span>
                <h3 className="text-sm font-semibold text-[#14243a]">
                  {baselineLabel} <ArrowRight size={13} className="mx-0.5 inline text-[#8250df]" />{" "}
                  {previewPreset.name}
                </h3>
              </div>
              <p className="mt-1 text-xs text-[#526478]">
                {isShowcaseMode
                  ? "当前处于红线示例临时预览模式，对照结果不影响工作台；退出示例预览后可将策略应用到当前工作台。"
                  : "以下结果由后端引擎基于缓存快照独立计算，尚未修改工作台配置；上方饱和曲线已同步标出紫色对照落点。"}
              </p>
            </div>

            <div className="flex flex-wrap items-center gap-2">
              {!isShowcaseMode && (
                <button
                  type="button"
                  disabled={applying}
                  onClick={() => onApplyPreset(previewPreset)}
                  className="inline-flex items-center gap-1.5 rounded-md bg-[#1f883d] px-3.5 py-2 text-xs font-semibold text-white shadow-xs hover:bg-[#1a7f37] disabled:opacity-60"
                >
                  {applying ? (
                    <LoaderCircle size={13} className="animate-spin" />
                  ) : (
                    <Check size={13} />
                  )}
                  应用「{previewPreset.name}」到工作台
                </button>
              )}
              <button
                type="button"
                onClick={onClearPreview}
                className="rounded-md border border-[#d0d7de] bg-white px-3 py-2 text-xs font-medium text-[#1f2328] hover:bg-[#f6f8fa]"
              >
                保留当前策略
              </button>
            </div>
          </div>

          {!isShowcaseMode && isWorkbenchDirty && (
            <div className="mt-3 flex items-center gap-2 rounded-md border border-[#d4a72c] bg-[#fff8c5] px-3 py-2 text-xs text-[#6a4c00]">
              <AlertTriangle size={14} className="shrink-0" />
              <span>工作台「策略配置」中存在未应用的自定义草稿；点击上方「应用」将用「{previewPreset.name}」替换该草稿。</span>
            </div>
          )}

          {/* Key delta summary cards */}
          <div className="mt-4 grid gap-3 sm:grid-cols-3">
            <div className="rounded-lg border border-[#d8b9ff] bg-white p-3">
              <span className="text-[11px] text-[#526478]">复核优先级分与累计权重</span>
              <div className="mt-1 flex flex-wrap items-baseline gap-2 font-mono">
                <span className="text-sm text-[#59636e]">{diff.currentScore}分</span>
                <ArrowRight size={13} className="text-[#8250df]" />
                <strong className="text-lg font-bold text-[#14243a]">{diff.previewScore}分</strong>
                <span
                  className={`rounded px-1.5 py-0.5 text-[11px] font-semibold ${
                    diff.scoreDelta > 0
                      ? "bg-[#ffebe9] text-[#cf222e]"
                      : diff.scoreDelta < 0
                        ? "bg-[#dafbe1] text-[#1a7f37]"
                        : "bg-[#f1f3f5] text-[#526478]"
                  }`}
                >
                  {diff.scoreDelta > 0 ? `+${diff.scoreDelta}` : diff.scoreDelta === 0 ? "不变" : diff.scoreDelta}
                </span>
              </div>
              <p className="mt-1 font-mono text-[11px] text-[#59636e]">
                W: {diff.currentEarned} → {diff.previewEarned} pts（
                {diff.earnedDelta > 0 ? `+${diff.earnedDelta}` : diff.earnedDelta}）
              </p>
            </div>

            <div className="rounded-lg border border-[#d8b9ff] bg-white p-3">
              <span className="text-[11px] text-[#526478]">复核等级与红线状态</span>
              <div className="mt-1.5 flex flex-wrap items-center gap-2">
                <RiskPill level={diff.currentLevel} />
                <ArrowRight size={13} className="text-[#8250df]" />
                <RiskPill level={diff.previewLevel} />
              </div>
              <p className="mt-1.5 text-[11px] text-[#59636e]">
                红线：{diff.currentGatekeeperLift ? "已触发" : "未触发"} →{" "}
                <strong className={diff.previewGatekeeperLift ? "text-[#cf222e]" : "text-[#14243a]"}>
                  {diff.previewGatekeeperLift ? "触发红线" : "未触发"}
                </strong>
              </p>
            </div>

            <div className="rounded-lg border border-[#d8b9ff] bg-white p-3">
              <span className="text-[11px] text-[#526478]">规则范围与阈值变化</span>
              <div className="mt-1 font-mono text-sm font-semibold text-[#14243a]">
                {diff.currentEnabledCount} → {diff.previewEnabledCount} 条规则
              </div>
              <p className="mt-1 font-mono text-[11px] text-[#59636e]">
                阈值 {diff.currentThresholds.medium}/{diff.currentThresholds.high} →{" "}
                {diff.previewThresholds.medium}/{diff.previewThresholds.high}
                {diff.thresholdDiffs.length > 0 &&
                  ` · 参数变化 ${diff.thresholdDiffs
                    .map((item) => `${item.param}:${item.currentValue ?? "—"}→${item.previewValue ?? "—"}`)
                    .join("、")}`}
              </p>
            </div>
          </div>

          {/* Rule-level diff table */}
          <div className="mt-4 overflow-hidden rounded-lg border border-[#d8b9ff] bg-white">
            <div className="border-b border-[#eaeef2] bg-[#fbfcfe] px-3.5 py-2 text-xs font-semibold text-[#14243a]">
              命中规则差异明细（共涉及 {diff.ruleDeltas.length} 条规则）
            </div>
            {diff.ruleDeltas.length > 0 ? (
              <div className="divide-y divide-[#eaeef2]">
                {diff.ruleDeltas.map((item) => {
                  const badge =
                    item.kind === "added"
                      ? { text: "新命中", cls: "bg-[#ffebe9] text-[#cf222e]" }
                      : item.kind === "removed"
                        ? { text: "未启用 / 不再命中", cls: "bg-[#f1f3f5] text-[#526478]" }
                        : item.kind === "weight_changed"
                          ? { text: "权重调整", cls: "bg-[#fff8c5] text-[#804d00]" }
                          : { text: "保持一致", cls: "bg-[#dafbe1] text-[#1a7f37]" };

                  return (
                    <div
                      key={item.ruleId}
                      className="flex flex-wrap items-center justify-between gap-2 px-3.5 py-2 text-xs"
                    >
                      <div className="flex min-w-0 items-center gap-2">
                        <span className="shrink-0 text-[#0969da]">
                          <DomainIcon domain={item.domain} size={13} />
                        </span>
                        <button
                          type="button"
                          onClick={() => onOpenRule(item.ruleId)}
                          className="truncate font-semibold text-[#14243a] hover:text-[#0969da] hover:underline"
                        >
                          {item.name}
                        </button>
                        <span className="hidden text-[#59636e] sm:inline">
                          ({DOMAIN_LABELS[item.domain] ?? item.domain})
                        </span>
                        {catalogMap.get(item.ruleId)?.gatekeeper && (
                          <ShieldAlert size={12} className="shrink-0 text-[#cf222e]" />
                        )}
                      </div>
                      <div className="flex shrink-0 items-center gap-2 font-mono">
                        <span className={`rounded-full px-2 py-0.5 text-[11px] font-semibold ${badge.cls}`}>
                          {badge.text}
                        </span>
                        <span className="text-[#59636e]">
                          {item.currentWeight !== null ? `+${item.currentWeight}` : "—"} →{" "}
                          <strong className="text-[#14243a]">
                            {item.previewWeight !== null ? `+${item.previewWeight}` : "—"}
                          </strong>{" "}
                          pts
                        </span>
                      </div>
                    </div>
                  );
                })}
              </div>
            ) : (
              <p className="px-3.5 py-3 text-xs text-[#59636e]">
                两种策略下本次变更均无命中规则，得分与等级均为 0 / {riskLabel(diff.previewLevel)}。
              </p>
            )}
          </div>
        </div>
      )}
    </section>
  );
}
