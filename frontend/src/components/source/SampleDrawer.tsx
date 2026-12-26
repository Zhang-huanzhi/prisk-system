"use client";

import { useEffect, useMemo, useState } from "react";
import { Compass, Search, X } from "lucide-react";
import {
  cohortLabel,
  DOMAIN_LABELS,
  scopePresetToPacks,
  shortRepoName,
} from "@/lib/formatters";
import { buildTypicalCaseGuides, type TypicalCaseTone } from "@/lib/workbench-insights";
import type { PresetItem, RuleCatalogItem, SampleDataset, SamplePRItem } from "@/types/audit";
import { GatekeeperPill, RiskPill } from "@/components/shared/Badges";

function guideBadgeTone(tone: TypicalCaseTone): string {
  if (tone === "danger") return "bg-[#ffebe9] text-[#cf222e]";
  if (tone === "warning") return "bg-[#fff8c5] text-[#6a4c00]";
  if (tone === "info") return "bg-[#ddf4ff] text-[#0969da]";
  return "bg-[#eaeef2] text-[#526478]";
}

type Props = {
  open: boolean;
  dataset: SampleDataset | null;
  catalogMap?: Map<string, RuleCatalogItem>;
  presets: PresetItem[];
  datasetPreset: string;
  datasetLoading: boolean;
  activePr: number | null;
  onClose: () => void;
  onChangePreset: (preset: string) => void;
  onChoosePr: (item: SamplePRItem) => void;
};

export function SampleDrawer({
  open,
  dataset,
  catalogMap,
  presets,
  datasetPreset,
  datasetLoading,
  activePr,
  onClose,
  onChangePreset,
  onChoosePr,
}: Props) {
  const [search, setSearch] = useState("");
  const [riskFilter, setRiskFilter] = useState("all");
  const [repoFilter, setRepoFilter] = useState("all");
  const [domainFilter, setDomainFilter] = useState("all");

  const availableRepos = useMemo(() => {
    const repos = new Set<string>();
    for (const item of dataset?.prs ?? []) {
      if (item.status === "ok" && item.repo) repos.add(item.repo);
    }
    return Array.from(repos).sort();
  }, [dataset]);

  const filteredPrs = useMemo(
    () =>
      (dataset?.prs ?? []).filter((item) => {
        if (item.status !== "ok") return false;
        if (riskFilter !== "all" && item.risk_level !== riskFilter) return false;
        if (repoFilter !== "all" && item.repo !== repoFilter) return false;
        if (domainFilter !== "all" && !item.domains.includes(domainFilter)) return false;
        const hay = `${item.pr_number} ${item.repo ?? ""} ${item.title} ${item.author ?? ""} ${item.cohort ?? ""}`.toLowerCase();
        return hay.includes(search.toLowerCase());
      }),
    [dataset, riskFilter, repoFilter, domainFilter, search],
  );

  const typicalGuides = useMemo(
    () =>
      buildTypicalCaseGuides(
        dataset,
        dataset?.config_snapshot?.thresholds?.high ?? 65,
      ),
    [dataset],
  );
  const showQuickGuides =
    typicalGuides.length > 0 &&
    !search.trim() &&
    riskFilter === "all" &&
    repoFilter === "all" &&
    domainFilter === "all";

  useEffect(() => {
    if (!open) return;
    const onKeyDown = (e: KeyboardEvent) => {
      if (e.key === "Escape") onClose();
    };
    window.addEventListener("keydown", onKeyDown);
    return () => window.removeEventListener("keydown", onKeyDown);
  }, [open, onClose]);

  if (!open) return null;

  return (
    <div
      className="fixed inset-0 z-50 flex justify-end bg-[#1f2328]/40 backdrop-blur-[1px]"
      role="presentation"
      onMouseDown={(e) => {
        if (e.target === e.currentTarget) onClose();
      }}
    >
      <section
        className="flex h-full w-full max-w-[460px] flex-col border-l border-[#d0d7de] bg-white shadow-2xl"
        role="dialog"
        aria-modal="true"
        aria-labelledby="sample-drawer-title"
      >
        <header className="flex items-start justify-between border-b border-[#d0d7de] bg-[#f6f8fa] px-4 py-3.5">
          <div>
            <h2 id="sample-drawer-title" className="text-sm font-semibold text-[#1f2328]">
              多仓精选 DRF 体验样本（{dataset?.counts.analyzable ?? 0} 条）
            </h2>
            <small className="text-xs text-[#59636e]">
              {dataset?.counts.levels.high ?? 0} 优先 · {dataset?.counts.levels.medium ?? 0} 建议 ·{" "}
              {dataset?.counts.levels.low ?? 0} 常规 · {dataset?.counts.gatekeeper_lift_prs ?? 0} 命中红线
            </small>
          </div>
          <button type="button" onClick={onClose} className="primer-icon-btn" title="关闭">
            <X size={16} />
          </button>
        </header>

        <div className="space-y-2 border-b border-[#d0d7de] p-3.5">
          <div className="flex items-center gap-2">
            <span className="shrink-0 text-xs font-medium text-[#59636e]">评分预设</span>
            <select
              value={datasetPreset}
              disabled={datasetLoading}
              onChange={(e) => onChangePreset(e.target.value)}
              className="flex-1 rounded-md border border-[#d0d7de] bg-[#f6f8fa] px-2.5 py-1.5 text-xs text-[#1f2328]"
            >
              {presets.map((p) => {
                const scopedCount =
                  catalogMap && dataset?.config_snapshot?.active_packs?.length
                    ? scopePresetToPacks(p, dataset.config_snapshot.active_packs, catalogMap)
                        .enabledRules.length
                    : p.enabled_rule_count;
                return (
                  <option key={p.preset} value={p.preset}>
                    {p.name}（{scopedCount} 规则 · {p.thresholds.medium}/{p.thresholds.high}）
                  </option>
                );
              })}
            </select>
          </div>

          <div className="flex items-center gap-2 rounded-md border border-[#d0d7de] bg-white px-2.5 py-1.5">
            <Search size={14} className="text-[#59636e]" />
            <input
              value={search}
              onChange={(e) => setSearch(e.target.value)}
              placeholder="搜索 PR 编号、标题或作者..."
              className="w-full text-xs text-[#1f2328] focus:outline-none"
            />
            {search && (
              <button type="button" onClick={() => setSearch("")} className="text-[#59636e] hover:text-[#1f2328]">
                <X size={13} />
              </button>
            )}
          </div>

          <div className="grid grid-cols-3 gap-1.5">
            <select
              value={riskFilter}
              onChange={(e) => setRiskFilter(e.target.value)}
              className="rounded-md border border-[#d0d7de] bg-[#f6f8fa] px-2 py-1 text-xs text-[#1f2328]"
            >
              <option value="all">全部等级</option>
              <option value="high">优先复核</option>
              <option value="medium">建议复核</option>
              <option value="low">常规</option>
            </select>
            <select
              value={repoFilter}
              onChange={(e) => setRepoFilter(e.target.value)}
              className="rounded-md border border-[#d0d7de] bg-[#f6f8fa] px-2 py-1 text-xs text-[#1f2328]"
            >
              <option value="all">全部仓库</option>
              {availableRepos.map((repo) => (
                <option key={repo} value={repo}>
                  {shortRepoName(repo)}
                </option>
              ))}
            </select>
            <select
              value={domainFilter}
              onChange={(e) => setDomainFilter(e.target.value)}
              className="rounded-md border border-[#d0d7de] bg-[#f6f8fa] px-2 py-1 text-xs text-[#1f2328]"
            >
              <option value="all">全部域</option>
              {Object.entries(DOMAIN_LABELS).map(([k, v]) => (
                <option key={k} value={k}>
                  {v}
                </option>
              ))}
            </select>
          </div>
        </div>

        <div className="flex-1 overflow-y-auto">
          {showQuickGuides && (
            <div className="border-b border-[#d0d7de] bg-[#fbfcfe] p-3.5">
              <div className="mb-2 flex items-center gap-1.5 text-xs font-semibold text-[#1f2328]">
                <Compass size={13} className="text-[#0969da]" />
                <span>典型演示案例速达</span>
              </div>
              <div className="grid grid-cols-2 gap-2">
                {typicalGuides.map((guide) => {
                  const selected = guide.item.pr_number === activePr;
                  return (
                    <button
                      key={guide.id}
                      type="button"
                      onClick={() => onChoosePr(guide.item)}
                      className={`flex flex-col justify-between rounded-md border p-2.5 text-left transition ${
                        selected
                          ? "border-[#0969da] bg-[#ddf4ff]/55"
                          : "border-[#d8dee4] bg-white hover:border-[#0969da]"
                      }`}
                    >
                      <div>
                        <div className="flex items-center justify-between gap-1">
                          <span
                            className={`rounded px-1.5 py-0.5 text-[10px] font-semibold ${guideBadgeTone(guide.tone)}`}
                          >
                            {guide.badge}
                          </span>
                          <span className="font-mono text-[10.5px] font-semibold text-[#0969da]">
                            #{guide.item.pr_number}
                          </span>
                        </div>
                        <strong className="mt-1.5 block truncate text-xs font-semibold text-[#1f2328]">
                          {guide.shortTitle}
                        </strong>
                      </div>
                      <div className="mt-1.5 flex items-center justify-between text-[10.5px] text-[#59636e]">
                        <span>{guide.repoLabel}</span>
                        <span className="font-mono font-semibold text-[#1f2328]">
                          {guide.item.score} 分{guide.item.gatekeeper_lift ? " · 红线" : ""}
                        </span>
                      </div>
                    </button>
                  );
                })}
              </div>
            </div>
          )}

          <div className="divide-y divide-[#d8dee4]">
          {filteredPrs.length === 0 ? (
            <div className="p-8 text-center text-xs text-[#59636e]">没有符合条件的 PR 样本。</div>
          ) : (
            filteredPrs.map((item) => {
              const selected = item.pr_number === activePr;
              return (
                <button
                  key={item.pr_number}
                  type="button"
                  onClick={() => onChoosePr(item)}
                  className={`flex w-full items-start justify-between gap-3 px-4 py-3 text-left transition ${
                    selected ? "bg-[#ddf4ff]/50" : "hover:bg-[#f6f8fa]"
                  }`}
                >
                  <div className="min-w-0 flex-1">
                    <div className="flex flex-wrap items-center gap-1.5">
                      <span className="font-mono text-xs font-semibold text-[#0969da]">#{item.pr_number}</span>
                      {item.repo && (
                        <span className="rounded bg-[#ddf4ff] px-1.5 py-0.5 font-mono text-[10px] font-medium text-[#0969da]">
                          {shortRepoName(item.repo)}
                        </span>
                      )}
                      {item.cohort && (
                        <span
                          className={`rounded px-1.5 py-0.5 text-[10px] font-medium ${
                            item.cohort.endsWith("_targeted")
                              ? "bg-[#fbefff] text-[#8250df]"
                              : "bg-[#eaeef2] text-[#59636e]"
                          }`}
                        >
                          {cohortLabel(item.cohort)}
                        </span>
                      )}
                      {item.gatekeeper_lift && <GatekeeperPill compact />}
                    </div>
                    <strong className="mt-1 block truncate text-[13px] font-semibold text-[#1f2328]">
                      {item.title}
                    </strong>
                    <small className="mt-0.5 block text-[11px] text-[#59636e]">
                      {item.author ?? "Open-source contributor"} ·{" "}
                      <span className="text-[#1a7f37]">+{item.additions}</span> /{" "}
                      <span className="text-[#cf222e]">−{item.deletions}</span> · {item.finding_count} 命中
                    </small>
                  </div>
                  <div className="flex shrink-0 flex-col items-end gap-1">
                    <span className="font-mono text-sm font-bold text-[#1f2328]">
                      {item.score}
                      <small className="text-[10px] font-normal text-[#59636e]">/100</small>
                    </span>
                    <RiskPill level={item.risk_level} />
                  </div>
                </button>
              );
            })
          )}
          </div>
        </div>
      </section>
    </div>
  );
}
