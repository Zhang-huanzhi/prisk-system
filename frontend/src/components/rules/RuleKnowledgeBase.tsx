"use client";

import { useLayoutEffect, useRef } from "react";
import { ArrowLeft, ArrowRight, Search } from "lucide-react";
import type { WorkbenchState } from "@/hooks/useWorkbench";
import {
  BREAKING_IMPACT_ORDER,
  breakingImpactLabel,
  DOMAIN_LABELS,
  DOMAIN_ORDER,
  packDisplayName,
  QUALITY_ATTR_ORDER,
  qualityAttrLabel,
  severityLabel,
} from "@/lib/formatters";
import { emptyFilters, filterRules, originFor, selectRule, type RuleFilters } from "@/lib/rule-browser";
import { DomainIcon, PackPill } from "@/components/shared/Badges";
import { RuleDetailContent } from "./RuleDetailContent";
import { guides } from "@/lib/rule-guides";
import { stages } from "./RuleGuide";

function RuleCatalogSidebar({ wb }: { wb: WorkbenchState }) {
  const { catalog, packs, packMap, filters, kbRule, lastKbRule, browseRules, directoryScrollRef } = wb;
  const packIds = packs.length > 0
    ? packs.map((p) => p.pack_id)
    : [...new Set(catalog.map((r) => r.pack).filter(Boolean))];
  const domains = DOMAIN_ORDER.filter((d) => catalog.some((r) => r.domain === d));
  const qualityAttrs = QUALITY_ATTR_ORDER.filter((q) => catalog.some((r) => r.quality_attr === q));
  const breakingImpacts = BREAKING_IMPACT_ORDER.filter((b) =>
    catalog.some((r) => r.breaking_impact === b),
  );
  const matches = filterRules(catalog, filters, guides, packMap);
  const selected = selectRule(matches, kbRule ?? lastKbRule);
  const list = useRef<HTMLDivElement>(null);

  const hasSecondaryFilter = Boolean(filters.severity || filters.lifecycle || filters.gate);
  const hasAnyFilter = Object.values(filters).some(Boolean);

  useLayoutEffect(() => {
    const el = list.current!;
    if (!el.clientHeight) return;
    el.scrollTop = directoryScrollRef.current;
    const current = el.querySelector<HTMLElement>('[aria-current="true"]');
    if (current && (kbRule || lastKbRule)) {
      const delta = current.getBoundingClientRect().top - el.getBoundingClientRect().top;
      if (delta < 0 || delta + current.offsetHeight > el.clientHeight) el.scrollTop += delta;
    }
  }, [directoryScrollRef, kbRule, lastKbRule]);

  function update(next: RuleFilters) {
    const rule = selectRule(filterRules(catalog, next, guides, packMap), kbRule);
    if (list.current) list.current.scrollTop = 0;
    browseRules(kbRule ? rule?.rule_id ?? null : null, next, true);
    if (window.matchMedia("(min-width: 1024px)").matches) window.scrollTo(0, 0);
  }
  function dropdown(
    field: keyof RuleFilters,
    label: string,
    values: string[],
    format: (value: string) => string,
    extraClass = "",
  ) {
    return (
      <select
        aria-label={label}
        value={filters[field]}
        onChange={(e) => update({ ...filters, [field]: e.target.value })}
        className={`w-full min-w-0 rounded-md border border-[#d0d7de] bg-white px-2 py-1.5 text-[12.5px] text-[#1f2328] ${extraClass}`}
      >
        <option value="">{label}</option>
        {values.map((value) => (
          <option key={value} value={value}>
            {format(value)}
          </option>
        ))}
      </select>
    );
  }
  return (
    <aside
      aria-label="规则目录"
      className={`h-[calc(100dvh-9rem)] min-h-[420px] flex-col overflow-hidden rounded-xl border border-[#d0d7de] bg-white lg:sticky lg:top-20 lg:flex lg:h-[calc(100dvh-11rem)] ${kbRule ? "hidden" : "flex"}`}
    >
      <div className="space-y-2.5 border-b border-[#d8dee4] p-3.5">
        <label className="flex items-center gap-2 rounded-md border border-[#d0d7de] px-2.5 py-1.5 focus-within:ring-2 focus-within:ring-[#0969da]">
          <Search size={15} className="shrink-0 text-[#59636e]" />
          <input
            type="search"
            aria-label="搜索规则"
            placeholder="搜索规则、规则包、质量属性或 ID"
            value={filters.query}
            onChange={(e) => update({ ...filters, query: e.target.value })}
            className="min-w-0 flex-1 text-sm outline-none"
          />
        </label>
        <div className="grid grid-cols-2 gap-2">
          {dropdown("pack", "全部规则包", packIds, (key) => {
            const meta = packMap.get(key);
            return meta ? `${meta.pack_id} · ${meta.display_name}` : key;
          })}
          {dropdown("domain", "全部关注域", domains, (key) => DOMAIN_LABELS[key] ?? key)}
        </div>
        <div className="grid grid-cols-2 gap-2">
          {dropdown("quality_attr", "全部质量属性", qualityAttrs, qualityAttrLabel)}
          {dropdown("breaking_impact", "全部破坏影响", breakingImpacts, breakingImpactLabel)}
        </div>
        <details className="group text-[12.5px]">
          <summary className="cursor-pointer text-[#526478] hover:text-[#0969da]">
            更多筛选{hasSecondaryFilter ? " · 已启用" : ""}
          </summary>
          <div className="mt-2 grid grid-cols-2 gap-2">
            {dropdown("severity", "全部严重度", [...new Set(catalog.map((r) => r.severity))], severityLabel)}
            {dropdown("lifecycle", "验证状态", [...new Set(catalog.map((r) => r.lifecycle))], (key) => stages[key] ?? key)}
            {dropdown(
              "gate",
              "是否为红线",
              ["yes", "no"],
              (key) => (key === "yes" ? "仅红线规则 (Gatekeeper)" : "普通规则"),
              "col-span-2",
            )}
          </div>
        </details>
        <div className="flex items-center justify-between text-[12.5px] text-[#59636e]">
          <span role="status">
            匹配 <strong className="font-semibold text-[#1f2328]">{matches.length}</strong> / {catalog.length} 条
          </span>
          <button
            type="button"
            disabled={!hasAnyFilter}
            onClick={() => update(emptyFilters)}
            className="text-[#0969da] hover:underline disabled:cursor-default disabled:text-[#8c959f] disabled:no-underline"
          >
            重置筛选
          </button>
        </div>
      </div>
      <div
        ref={list}
        onScroll={(e) => {
          if (e.currentTarget.clientHeight) directoryScrollRef.current = e.currentTarget.scrollTop;
        }}
        className="min-h-0 flex-1 overflow-y-auto overscroll-contain"
      >
        {domains.map((key) => {
          const group = matches.filter((r) => r.domain === key);
          return (
            group.length > 0 && (
              <section key={key}>
                <h2 className="flex items-center gap-2 border-y border-[#eaeef2] bg-[#f6f8fa] px-4 py-2 text-xs font-semibold text-[#526478]">
                  <DomainIcon domain={key} />
                  {DOMAIN_LABELS[key] ?? key}
                  <span className="ml-auto">{group.length}</span>
                </h2>
                {group.map((r) => (
                  <button
                    key={r.rule_id}
                    aria-current={selected === r}
                    onClick={() => browseRules(r.rule_id, filters)}
                    className={`flex w-full items-center gap-2 border-l-[3px] px-3 py-2.5 text-left text-sm ${selected === r ? "border-[#0969da] bg-[#ddf4ff] text-[#075ebf]" : "border-transparent hover:bg-[#f6f8fa]"}`}
                  >
                    <span className={`min-w-0 flex-1 truncate ${selected === r ? "font-semibold" : ""}`}>
                      {r.name}
                    </span>
                    <span className="ml-auto flex shrink-0 items-center gap-1 text-xs">
                      {r.gatekeeper && <span className="font-semibold text-[#b4232a]">红线</span>}
                      {r.pack && (
                        <PackPill
                          pack={r.pack}
                          label={packDisplayName(r.pack, packMap)}
                          alwaysOn={packMap.get(r.pack)?.always_on}
                          compact
                        />
                      )}
                      <span className="rounded bg-[#f1f3f5] px-1.5 py-0.5 text-[11px] text-[#526478]">
                        {severityLabel(r.severity)}
                      </span>
                    </span>
                  </button>
                ))}
              </section>
            )
          );
        })}
        {!matches.length && (
          <p className="p-5 text-sm text-[#59636e]">没有匹配的规则，请调整或重置筛选条件。</p>
        )}
      </div>
    </aside>
  );
}

export function RuleKnowledgeBase({ wb }: { wb: WorkbenchState }) {
  const { catalog, packs, packMap, kbRule, filters, browseRules, initializing } = wb;
  const rule = selectRule(filterRules(catalog, filters, guides, packMap), kbRule ?? wb.lastKbRule);
  const missing = kbRule && !wb.catalogMap.has(kbRule);
  const report = wb.busy || wb.projectBusy ? null : wb.report;
  const origin = rule && originFor(report, rule.rule_id, wb.origin);
  const link = "inline-flex items-center gap-1 text-sm font-semibold text-[#0969da] hover:underline";
  const packCount = packs.length || new Set(catalog.map((r) => r.pack).filter(Boolean)).size;
  return (
    <main className="mx-auto w-full max-w-[1440px] px-4 py-5 sm:px-7">
      <header className="mb-5 flex flex-wrap items-center justify-between gap-2">
        <div>
          <h1 className="text-2xl font-bold text-[#14243a]">规则知识库</h1>
          <p className="mt-1 text-sm text-[#526478]">
            按规则包、关注域、质量属性与破坏性影响三轴正交查阅检测条件与复核建议。
            {!!catalog.length && (
              <span>
                {" "}
                共 {packCount} 个规则包 · {new Set(catalog.map((r) => r.domain)).size} 个关注域 · {catalog.length} 条规则
              </span>
            )}
          </p>
        </div>
        <div className="flex flex-wrap items-center gap-4">
          <button className={link} onClick={() => wb.openView("evaluation")}>
            查看实证验证 <ArrowRight size={16} />
          </button>
          <button className={link} onClick={() => wb.openView("scoring")}>
            了解评分策略 <ArrowRight size={16} />
          </button>
        </div>
      </header>
      {initializing ? (
        <p role="status">正在加载规则目录…</p>
      ) : wb.unavailable.includes("规则目录") ? (
        <p>规则目录加载失败，请检查服务后刷新。</p>
      ) : !catalog.length ? (
        <p>目录中暂无规则。</p>
      ) : (
        <div className="grid items-start gap-5 lg:grid-cols-[340px_minmax(0,1fr)]">
          <RuleCatalogSidebar wb={wb} />
          <div
            key={rule?.rule_id}
            className={`min-w-0 rounded-xl border border-[#d0d7de] bg-white p-5 sm:p-7 lg:block ${kbRule ? "" : "hidden"}`}
          >
            <button
              className={`${link} mb-4 lg:hidden`}
              onClick={() => {
                browseRules(null, filters, true);
                window.scrollTo(0, 0);
              }}
            >
              <ArrowLeft size={16} />
              规则目录
            </button>
            {missing ? (
              <div role="alert">
                链接中的规则不存在。
                <button className={link} onClick={() => browseRules(null, emptyFilters, true)}>
                  返回全部规则
                </button>
              </div>
            ) : rule ? (
              <>
                {origin && (
                  <button className={`${link} mb-4`} onClick={() => wb.locateEvidence(origin)}>
                    <ArrowLeft size={16} />
                    返回原证据 {origin.lines?.length ? `L${origin.lines[0]}` : ""}
                  </button>
                )}
                <RuleDetailContent
                  catalogMap={wb.catalogMap}
                  packMap={packMap}
                  onSelect={(id) => browseRules(id, emptyFilters)}
                  onOpenEvaluation={() => wb.openView("evaluation")}
                  ruleId={rule.rule_id}
                  rule={rule}
                  report={report}
                  config={wb.draftConfig}
                  onLocate={wb.locateEvidence}
                />
              </>
            ) : (
              <p className="py-16 text-center text-sm text-[#59636e]">请在目录中调整筛选条件。</p>
            )}
          </div>
        </div>
      )}
    </main>
  );
}
