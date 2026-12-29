"use client";

import { useMemo, useState } from "react";
import { ArrowRight, ExternalLink, RotateCcw, Search, Table2 } from "lucide-react";
import {
  EMPTY_MATRIX_FILTERS,
  filterRuleEmpiricalRows,
  hasRealWorldHit,
  type RuleEmpiricalRow,
  type RuleMatrixFilters,
} from "@/lib/evaluation-types";
import { packDisplayName } from "@/lib/formatters";
import type { PackSummary } from "@/types/audit";
import { PackPill, SeverityPill } from "@/components/shared/Badges";

type Props = {
  rows: RuleEmpiricalRow[];
  packMap: Map<string, PackSummary>;
  onOpenRule: (ruleId: string) => void;
};

const PACK_ORDER = ["python", "workflow", "django", "drf", "fastapi", "pydantic", "sqlalchemy", "alembic"];
const INITIAL_VISIBLE_ROWS = 15;

export function RuleValidationMatrix({ rows, packMap, onOpenRule }: Props) {
  const [filters, setFilters] = useState<RuleMatrixFilters>(EMPTY_MATRIX_FILTERS);
  const [showAllRows, setShowAllRows] = useState(false);

  const filtered = useMemo(() => filterRuleEmpiricalRows(rows, filters), [rows, filters]);
  const hasFilter = Object.values(filters).some(Boolean);
  const visibleRows =
    hasFilter || showAllRows ? filtered : filtered.slice(0, INITIAL_VISIBLE_ROWS);
  const hiddenCount = filtered.length - visibleRows.length;
  const validatedCount = useMemo(() => rows.filter((r) => r.lifecycle === "validated").length, [rows]);
  const implementedCount = rows.length - validatedCount;
  const generalStackCount = useMemo(
    () => rows.filter((r) => r.pack === "python" || r.pack === "workflow").length,
    [rows],
  );
  const drfStackCount = useMemo(
    () => rows.filter((r) => r.pack === "django" || r.pack === "drf").length,
    [rows],
  );
  const fastapiStackCount = useMemo(
    () =>
      rows.filter((r) =>
        ["fastapi", "pydantic", "sqlalchemy", "alembic"].includes(r.pack),
      ).length,
    [rows],
  );
  const realHitCount = useMemo(() => rows.filter((r) => hasRealWorldHit(r)).length, [rows]);
  const goldenOnlyCount = rows.length - realHitCount;

  const isPresetActive = (preset: Partial<RuleMatrixFilters>) =>
    (filters.query === (preset.query ?? "")) &&
    (filters.pack === (preset.pack ?? "")) &&
    (filters.lifecycle === (preset.lifecycle ?? "")) &&
    (filters.evidence === (preset.evidence ?? "")) &&
    ((filters.scope ?? "") === (preset.scope ?? ""));

  const quickPresets: { label: string; filters: RuleMatrixFilters }[] = [
    { label: `全部 (${rows.length})`, filters: EMPTY_MATRIX_FILTERS },
    { label: `通用基础 (${generalStackCount})`, filters: { ...EMPTY_MATRIX_FILTERS, scope: "general_stack" } },
    { label: `Django / DRF (${drfStackCount})`, filters: { ...EMPTY_MATRIX_FILTERS, scope: "drf_stack" } },
    { label: `FastAPI 生态 (${fastapiStackCount})`, filters: { ...EMPTY_MATRIX_FILTERS, scope: "fastapi_stack" } },
    { label: `已验证 (${validatedCount})`, filters: { ...EMPTY_MATRIX_FILTERS, lifecycle: "validated" } },
    { label: `有真实仓命中 (${realHitCount})`, filters: { ...EMPTY_MATRIX_FILTERS, evidence: "real_hit" } },
    { label: `仅基准通过 (${goldenOnlyCount})`, filters: { ...EMPTY_MATRIX_FILTERS, evidence: "golden_only" } },
  ];

  return (
    <section id="eval-rule-matrix" className="overflow-hidden rounded-xl border border-[#d0d7de] bg-white">
      <div className="flex flex-wrap items-center justify-between gap-3 border-b border-[#d0d7de] bg-[#f6f8fa] px-5 py-3.5">
        <div>
          <h2 className="flex items-center gap-2 text-[17px] font-semibold text-[#14243a]">
            <Table2 size={18} className="text-[#0969da]" />
            规则库 {rows.length} 条活跃规则检验矩阵
          </h2>
          <p className="mt-0.5 text-xs text-[#526478]">
            当前共 <strong className="text-[#1a7f37]">{validatedCount} 条已验证</strong>（已在真实仓库中触发或检索确认）·{" "}
            <strong className="text-[#9a6700]">{implementedCount} 条已实现</strong>（基准测试通过，样本中未触发且无误报）。点击任意规则可查看详情。
          </p>
        </div>
        <span className="rounded-full border border-[#d0d7de] bg-white px-2.5 py-1 font-mono text-xs text-[#526478]">
          显示 {filtered.length} / {rows.length}
        </span>
      </div>

      {/* Quick filter chips */}
      <div className="flex flex-wrap items-center gap-1.5 border-b border-[#eaeef2] bg-white px-5 py-2.5 text-xs">
        <span className="mr-1 text-[#59636e]">快捷筛选：</span>
        {quickPresets.map((item) => {
          const active = isPresetActive(item.filters);
          return (
            <button
              key={item.label}
              type="button"
              onClick={() => setFilters(item.filters)}
              className={`rounded-full border px-2.5 py-0.5 font-medium transition ${
                active
                  ? "border-[#0969da] bg-[#ddf4ff] text-[#0969da]"
                  : "border-[#d0d7de] bg-[#f6f8fa] text-[#45576b] hover:border-[#0969da] hover:text-[#0969da]"
              }`}
            >
              {item.label}
            </button>
          );
        })}
      </div>

      {/* Filter bar */}
      <div className="flex flex-wrap items-center gap-2.5 border-b border-[#eaeef2] bg-[#fbfcfe] px-5 py-3">
        <label className="flex min-w-[210px] flex-1 items-center gap-2 rounded-md border border-[#d0d7de] bg-white px-2.5 py-1.5 focus-within:ring-2 focus-within:ring-[#0969da]">
          <Search size={14} className="shrink-0 text-[#59636e]" />
          <input
            type="search"
            aria-label="筛选规则"
            placeholder="搜索规则名、rule_id、规则包或关注域"
            value={filters.query}
            onChange={(e) => setFilters((prev) => ({ ...prev, query: e.target.value }))}
            className="min-w-0 flex-1 text-[13px] outline-none"
          />
        </label>

        <select
          aria-label="按规则包筛选"
          value={filters.pack}
          onChange={(e) => setFilters((prev) => ({ ...prev, pack: e.target.value }))}
          className="rounded-md border border-[#d0d7de] bg-white px-2.5 py-1.5 text-[12.5px] text-[#1f2328]"
        >
          <option value="">全部规则包 (8)</option>
          {PACK_ORDER.map((pid) => (
            <option key={pid} value={pid}>
              {pid} · {packDisplayName(pid, packMap)}
            </option>
          ))}
        </select>

        <select
          aria-label="按验证状态筛选"
          value={filters.lifecycle}
          onChange={(e) => setFilters((prev) => ({ ...prev, lifecycle: e.target.value }))}
          className="rounded-md border border-[#d0d7de] bg-white px-2.5 py-1.5 text-[12.5px] text-[#1f2328]"
        >
          <option value="">全部状态</option>
          <option value="validated">已验证 ({validatedCount})</option>
          <option value="implemented">已实现 ({implementedCount})</option>
        </select>

        <select
          aria-label="按验证来源筛选"
          value={filters.evidence}
          onChange={(e) =>
            setFilters((prev) => ({ ...prev, evidence: e.target.value as RuleMatrixFilters["evidence"] }))
          }
          className="rounded-md border border-[#d0d7de] bg-white px-2.5 py-1.5 text-[12.5px] text-[#1f2328]"
        >
          <option value="">全部验证来源</option>
          <option value="real_hit">有真实仓库命中记录</option>
          <option value="blind_hit">mealie 独立测试命中</option>
          <option value="probe_only">仅历史提交定向检索</option>
          <option value="golden_only">仅基准测试通过（样本未触发）</option>
        </select>

        {hasFilter && (
          <button
            type="button"
            onClick={() => setFilters(EMPTY_MATRIX_FILTERS)}
            className="inline-flex items-center gap-1 rounded-md border border-[#d0d7de] bg-white px-2.5 py-1.5 text-xs font-medium text-[#526478] hover:bg-[#f6f8fa] hover:text-[#1f2328]"
          >
            <RotateCcw size={12} /> 重置
          </button>
        )}
      </div>

      {/* Table */}
      <div className="overflow-x-auto">
        <table className="w-full min-w-[920px] text-left text-[12.5px]">
          <thead className="border-b border-[#dbe4ee] bg-[#fbfcfe] text-[#526478]">
            <tr>
              <th className="px-5 py-2.5 font-semibold">规则名称与 ID</th>
              <th className="px-3 py-2.5 font-semibold">规则包</th>
              <th className="px-3 py-2.5 font-semibold">级别 / 状态</th>
              <th className="px-3 py-2.5 font-semibold">基准测试用例</th>
              <th className="px-3 py-2.5 font-semibold">DRF 240 PR</th>
              <th className="px-3 py-2.5 font-semibold">FastAPI 240 PR</th>
              <th className="px-3 py-2.5 font-semibold">mealie 独立测试</th>
              <th className="px-3 py-2.5 font-semibold">历史提交检索</th>
              <th className="px-4 py-2.5 text-right font-semibold">详情</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-[#eaeef2]">
            {visibleRows.map((row) => (
              <tr key={row.rule_id} className="hover:bg-[#f6f8fa]">
                <td className="px-5 py-2.5">
                  <div className="flex items-center gap-1.5">
                    <button
                      type="button"
                      onClick={() => onOpenRule(row.rule_id)}
                      className="text-left font-semibold text-[#14243a] hover:text-[#0969da] hover:underline"
                    >
                      {row.name}
                    </button>
                    {row.gatekeeper && (
                      <span className="rounded-full bg-[#cf222e] px-1.5 py-0.2 text-[10px] font-semibold text-white">
                        红线
                      </span>
                    )}
                  </div>
                  <div className="font-mono text-[11px] text-[#59636e]">{row.rule_id}</div>
                </td>
                <td className="px-3 py-2.5 whitespace-nowrap">
                  <PackPill
                    pack={row.pack}
                    label={packDisplayName(row.pack, packMap)}
                    alwaysOn={row.pack === "python" || row.pack === "workflow"}
                  />
                </td>
                <td className="px-3 py-2.5 whitespace-nowrap">
                  <div className="flex items-center gap-1.5">
                    <SeverityPill severity={row.severity} />
                    <span
                      title={row.lifecycle}
                      className={`rounded-full px-2 py-0.5 text-[11px] font-semibold ${
                        row.lifecycle === "validated"
                          ? "bg-[#dafbe1] text-[#1a7f37]"
                          : "bg-[#fff8c5] text-[#804d00]"
                      }`}
                    >
                      {row.lifecycle === "validated" ? "已验证" : "已实现"}
                    </span>
                  </div>
                </td>
                <td className="px-3 py-2.5 font-mono whitespace-nowrap text-[#1f2328]">
                  {row.golden_cases.total}{" "}
                  <span className="text-[11px] text-[#59636e]">
                    ({row.golden_cases.positive}+/{row.golden_cases.negative}-/{row.golden_cases.boundary}边)
                  </span>
                </td>
                <td className="px-3 py-2.5 font-mono whitespace-nowrap">
                  {row.drf_240 ? (
                    row.drf_240.hit_prs > 0 ? (
                      <span className="font-semibold text-[#14243a]">
                        {row.drf_240.hit_prs} PR{" "}
                        <span className="font-normal text-[#59636e]">({row.drf_240.findings})</span>
                      </span>
                    ) : (
                      <span className="text-[#8c959f]">0</span>
                    )
                  ) : (
                    <span className="text-[#8c959f]">—</span>
                  )}
                </td>
                <td className="px-3 py-2.5 font-mono whitespace-nowrap">
                  {row.fastapi_240 ? (
                    row.fastapi_240.hit_prs > 0 ? (
                      <span className="font-semibold text-[#0969da]">
                        {row.fastapi_240.hit_prs} PR{" "}
                        <span className="font-normal text-[#59636e]">({row.fastapi_240.findings})</span>
                      </span>
                    ) : (
                      <span className="text-[#8c959f]">0</span>
                    )
                  ) : (
                    <span className="text-[#8c959f]">—</span>
                  )}
                </td>
                <td className="px-3 py-2.5 font-mono whitespace-nowrap">
                  {row.mealie_blind_120 ? (
                    row.mealie_blind_120.hit_prs > 0 ? (
                      <span className="font-semibold text-[#1a7f37]">
                        {row.mealie_blind_120.hit_prs} PR{" "}
                        <span className="font-normal text-[#59636e]">({row.mealie_blind_120.findings})</span>
                      </span>
                    ) : (
                      <span className="text-[#8c959f]">0</span>
                    )
                  ) : (
                    <span className="text-[#8c959f]">—</span>
                  )}
                </td>
                <td className="px-3 py-2.5 whitespace-nowrap">
                  {row.history_probe ? (
                    <div>
                      <span className="font-mono font-semibold text-[#8250df]">
                        {row.history_probe.tp_commits} 笔确认命中
                      </span>
                      <div className="mt-0.5 flex flex-wrap items-center gap-x-2 gap-y-0.5 font-mono text-[10.5px]">
                        {row.history_probe.samples?.length
                          ? row.history_probe.samples.slice(0, 2).map((s) => (
                              <a
                                key={s.commit_sha}
                                href={s.url}
                                target="_blank"
                                rel="noreferrer"
                                title={s.subject ? `${s.repo}@${s.commit_sha.slice(0, 8)} · ${s.subject}` : s.label}
                                className="inline-flex items-center gap-0.5 text-[#0969da] hover:underline"
                              >
                                {s.label}
                                <ExternalLink size={10} />
                              </a>
                            ))
                          : (
                            <span className="text-[#59636e]">
                              {row.history_probe.sample_refs.slice(0, 2).join(", ")}
                            </span>
                          )}
                      </div>
                    </div>
                  ) : (
                    <span className="font-mono text-[#8c959f]">—</span>
                  )}
                </td>
                <td className="px-4 py-2.5 text-right whitespace-nowrap">
                  <button
                    type="button"
                    onClick={() => onOpenRule(row.rule_id)}
                    className="inline-flex items-center gap-1 text-xs font-semibold text-[#0969da] hover:underline"
                  >
                    详情 <ArrowRight size={12} />
                  </button>
                </td>
              </tr>
            ))}
            {filtered.length === 0 && (
              <tr>
                <td colSpan={9} className="px-5 py-10 text-center text-sm text-[#59636e]">
                  没有符合当前筛选条件的规则，请调整搜索词或重置筛选。
                </td>
              </tr>
            )}
          </tbody>
        </table>
      </div>

      {!hasFilter && filtered.length > INITIAL_VISIBLE_ROWS && (
        <div className="border-t border-[#eaeef2] bg-[#f6f8fa]/70 px-5 py-2.5 text-center">
          <button
            type="button"
            onClick={() => setShowAllRows((v) => !v)}
            className="text-xs font-semibold text-[#0969da] hover:underline"
          >
            {showAllRows
              ? `收起至前 ${INITIAL_VISIBLE_ROWS} 条`
              : `展开其余 ${hiddenCount} 条规则（共 ${filtered.length} 条）`}
          </button>
        </div>
      )}
    </section>
  );
}
