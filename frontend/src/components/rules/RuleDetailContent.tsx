"use client";

import { useState, type ReactNode } from "react";
import { ArrowRight, ChevronDown, ChevronRight, ExternalLink, FlaskConical, Info } from "lucide-react";
import {
  BreakingImpactPill,
  DomainIcon,
  PackPill,
  QualityAttrPill,
  SeverityPill,
} from "@/components/shared/Badges";
import { getRuleEmpiricalStats } from "@/lib/evaluation-summary";
import { breakingImpactLabel, packDisplayName, qualityAttrLabel } from "@/lib/formatters";
import {
  basisKindMeta,
  dependencyLevelLabel,
  evidenceTypeLabels,
  parseRuleReference,
  riskNatureLabel,
  targetLayerLabels,
  validationLevelLabel,
} from "@/lib/rule-basis";
import type { AuditConfig, Evidence, PackSummary, Report, RuleCatalogItem } from "@/types/audit";
import { RuleReportEvidence } from "./RuleReportEvidence";
import { guides } from "@/lib/rule-guides";
import { Conditions, Examples, RelatedRules, ReviewSteps, RuleIdentity } from "./RuleGuide";

export type DetailProps = {
  ruleId: string;
  rule?: RuleCatalogItem;
  report: Report | null;
  config: AuditConfig | null;
  onLocate: (ev: Evidence) => void;
  catalogMap: Map<string, RuleCatalogItem>;
  packMap?: Map<string, PackSummary>;
  onSelect: (id: string) => void;
  onOpenEvaluation?: () => void;
};

function Fields({ rows }: { rows: [string, ReactNode][] }) {
  return (
    <dl className="grid gap-2">
      {rows.map(
        ([label, value]) =>
          value && (
            <div key={label} className="grid gap-1 sm:grid-cols-[7em_1fr] sm:gap-3">
              <dt className="text-[#59636e]">{label}</dt>
              <dd className="min-w-0">{value}</dd>
            </div>
          ),
      )}
    </dl>
  );
}

function Fold({ title, children }: { title: string; children: ReactNode }) {
  return (
    <details className="border-t border-[#d8dee4] py-3">
      <summary className="cursor-pointer font-semibold hover:text-[#0969da]">{title}</summary>
      <div className="mt-3 space-y-3">{children}</div>
    </details>
  );
}

export function RuleDetailContent({
  ruleId,
  rule: r,
  report,
  config,
  onLocate,
  compact,
  catalogMap,
  packMap,
  onSelect,
  onOpenEvaluation,
}: DetailProps & { compact?: boolean }) {
  const [empiricalOpen, setEmpiricalOpen] = useState(false);
  const empirical = getRuleEmpiricalStats(ruleId);
  const d = r?.definition;
  const why = r?.rationale;
  const limits = r?.limitations_detail;
  const validation = r?.validation_obligation;
  const references = r?.basis?.references?.length ? r.basis.references : r?.references;
  const trigger = d?.trigger || r?.trigger;
  const evidence = report && (
    <RuleReportEvidence report={report} ruleId={ruleId} rulePack={r?.pack} onLocate={onLocate} />
  );
  const guide = Object.hasOwn(guides, ruleId) ? guides[ruleId] : undefined;
  const related = (guide?.related ?? []).flatMap((id) => catalogMap.get(id) ?? []);
  const coverage = why?.coverage_gap?.split(/(\b[a-z]+\.[a-z_]+\b)/g).map((part, i) => {
    const target = catalogMap.get(part);
    return target && target.rule_id !== ruleId ? (
      <button key={i} className="text-[#0969da] underline" onClick={() => onSelect(part)}>
        {target.name}
      </button>
    ) : (
      part
    );
  });
  const packMeta = r?.pack ? packMap?.get(r.pack) : undefined;
  const packFullLabel = r?.pack
    ? packMeta
      ? `${packMeta.display_name} (${r.pack})`
      : r.pack
    : "";

  return (
    <article className={`space-y-5 leading-6 [overflow-wrap:anywhere] ${compact ? "text-[13px]" : "text-sm"}`}>
      <header>
        {r && (
          <div className="flex flex-wrap items-center gap-1.5 text-xs text-[#526478]">
            <span className="flex items-center gap-1 font-medium text-[#0969da]">
              <DomainIcon domain={r.domain} />
              {r.domain_label}
            </span>
            {r.pack && (
              <PackPill
                pack={r.pack}
                label={packDisplayName(r.pack, packMap)}
                alwaysOn={packMeta?.always_on}
                title={
                  r.requires?.length
                    ? `${packFullLabel} · 前置依赖：${r.requires.join(", ")}`
                    : packFullLabel
                }
              />
            )}
            <QualityAttrPill qualityAttr={r.quality_attr} />
            <BreakingImpactPill impact={r.breaking_impact} />
            <SeverityPill severity={r.severity} />
            {r.gatekeeper && (
              <span className="rounded-full bg-[#cf222e] px-2 py-0.5 font-semibold text-white">红线</span>
            )}
          </div>
        )}
        <h2 className={`mt-2 font-bold text-[#14243a] ${compact ? "text-lg" : "text-xl sm:text-[23px]"}`}>
          {r?.name ?? "规则定义暂不可用"}
        </h2>
        {r ? <RuleIdentity rule={r} /> : <code>{ruleId}</code>}
        {r && (
          <p className="mt-2 text-[15px] leading-6 text-[#35475c]">
            {guide?.summary || why?.observed_problem || trigger}
          </p>
        )}
      </header>

      {compact && evidence}

      {r && guide && (
        <>
          {!compact && <Examples ruleId={ruleId} guide={guide} />}
          <ReviewSteps guide={guide} />
        </>
      )}

      {/* Generic structured fallback driven directly by API metadata for packs without curated local guides */}
      {r && !guide && (
        <div className="space-y-4">
          <section className="rounded-lg border border-[#b6d8fc] bg-[#f3f8ff] px-4 py-3">
            <h3 className="mb-1.5 font-semibold text-[#14243a]">收到告警时的复核建议</h3>
            <p className="m-0 text-[#1f2328]">{r.suggested_action}</p>
            {limits?.manual_review && limits.manual_review !== r.suggested_action && (
              <p className="mt-1.5 mb-0 text-[13px] text-[#45576b]">{limits.manual_review}</p>
            )}
          </section>

          {!compact && (
            <>
              <section className="grid gap-4 md:grid-cols-2">
                <div className="rounded-lg border border-[#d0d7de] bg-[#fbfcfe] p-3.5">
                  <h3 className="mb-1.5 font-semibold text-[#b4232a]">什么改动会触发</h3>
                  {d?.target && (
                    <p className="mb-1.5 text-xs text-[#59636e]">
                      <strong className="text-[#1f2328]">检测对象：</strong>
                      {d.target}
                    </p>
                  )}
                  <p className="m-0 text-[13px] leading-relaxed text-[#35475c]">
                    {trigger || "详见下方技术细节。"}
                  </p>
                </div>

                <div className="rounded-lg border border-[#d0d7de] bg-[#fbfcfe] p-3.5">
                  <h3 className="mb-1.5 font-semibold text-[#1a7f37]">哪些改动不会触发</h3>
                  <p className="m-0 text-[13px] leading-relaxed text-[#35475c]">
                    {d?.non_trigger || "未触及上述变更特征或上下文超出当前静态分析范围时不会触发告警。"}
                  </p>
                </div>
              </section>

              {(why?.why_worth_detecting || why?.expected_consequence) && (
                <section className="rounded-lg border border-[#d8dee4] bg-white p-3.5 text-[13px] leading-relaxed text-[#45576b]">
                  <h3 className="mb-1 text-sm font-semibold text-[#14243a]">设计背景与潜在影响</h3>
                  {why?.why_worth_detecting && <p className="m-0">{why.why_worth_detecting}</p>}
                  {why?.expected_consequence && (
                    <p className="mt-1.5 mb-0 text-[#59636e]">
                      <strong className="text-[#1f2328]">潜在后果：</strong>
                      {why.expected_consequence}
                    </p>
                  )}
                </section>
              )}

              {(limits?.does_not_decide || r.limitations) && (
                <p className="flex items-start gap-2 rounded-md bg-[#f6f8fa] px-3 py-2 text-[13px] text-[#526478]">
                  <Info size={15} className="mt-1 shrink-0" />
                  <span>
                    <strong>还需人工确认　</strong>
                    {limits?.does_not_decide || r.limitations}
                  </span>
                </p>
              )}
            </>
          )}
        </div>
      )}

      {!compact && evidence}

      {!compact && empirical && (
        <section className="overflow-hidden rounded-lg border border-[#d0d7de] bg-[#fbfcfe]">
          <div className="flex flex-wrap items-center justify-between gap-2 px-3.5 py-2.5 text-xs">
            <button
              type="button"
              onClick={() => setEmpiricalOpen((v) => !v)}
              aria-expanded={empiricalOpen}
              className="flex min-w-0 flex-1 flex-wrap items-center gap-x-2 gap-y-1 text-left"
            >
              {empiricalOpen ? (
                <ChevronDown size={14} className="shrink-0 text-[#59636e]" />
              ) : (
                <ChevronRight size={14} className="shrink-0 text-[#59636e]" />
              )}
              <FlaskConical size={14} className="shrink-0 text-[#0969da]" />
              <strong className="font-semibold text-[#14243a]">规则检验记录</strong>
              <span className="font-mono text-[#1a7f37]">
                基准 {empirical.golden_cases.total}/{empirical.golden_cases.total}
              </span>
              {empirical.drf_240 && (
                <span className="font-mono text-[#526478]">
                  · DRF {empirical.drf_240.hit_prs} PR
                </span>
              )}
              {empirical.fastapi_240 && (
                <span className="font-mono text-[#0969da]">
                  · FastAPI {empirical.fastapi_240.hit_prs} PR
                </span>
              )}
              {empirical.history_probe && (
                <span className="font-mono text-[#8250df]">
                  · 历史检索 {empirical.history_probe.tp_commits} 笔
                </span>
              )}
              <span className="text-[#0969da]">{empiricalOpen ? "收起" : "展开明细"}</span>
            </button>
            {onOpenEvaluation && (
              <button
                type="button"
                onClick={onOpenEvaluation}
                className="inline-flex shrink-0 items-center gap-1 font-semibold text-[#0969da] hover:underline"
              >
                完整评测 <ArrowRight size={12} />
              </button>
            )}
          </div>

          {empiricalOpen && (
            <div className="grid gap-2.5 border-t border-[#eaeef2] bg-white p-3.5 text-xs sm:grid-cols-2 lg:grid-cols-4">
              <div className="rounded border border-[#eaeef2] bg-[#fbfcfe] px-3 py-2">
                <div className="text-[#59636e]">基准测试集</div>
                <div className="mt-0.5 font-mono font-semibold text-[#1a7f37]">
                  {empirical.golden_cases.total} 条用例通过
                </div>
                <div className="font-mono text-[11px] text-[#59636e]">
                  {empirical.golden_cases.positive} 正例 / {empirical.golden_cases.negative} 反例 / {empirical.golden_cases.boundary} 边界
                </div>
              </div>

              {empirical.drf_240 && (
                <div className="rounded border border-[#eaeef2] bg-[#fbfcfe] px-3 py-2">
                  <div className="text-[#59636e]">DRF 3 仓（240 PR）</div>
                  <div className="mt-0.5 font-mono font-semibold text-[#14243a]">
                    {empirical.drf_240.hit_prs} PR 命中 · {empirical.drf_240.findings} 处
                  </div>
                  <div className="font-mono text-[11px] text-[#59636e]">
                    命中率 {(empirical.drf_240.hit_rate * 100).toFixed(1)}%
                  </div>
                </div>
              )}

              {empirical.fastapi_240 && (
                <div className="rounded border border-[#eaeef2] bg-[#fbfcfe] px-3 py-2">
                  <div className="text-[#59636e]">FastAPI 3 仓（240 PR）</div>
                  <div className="mt-0.5 font-mono font-semibold text-[#0969da]">
                    {empirical.fastapi_240.hit_prs} PR 命中 · {empirical.fastapi_240.findings} 处
                  </div>
                  <div className="font-mono text-[11px] text-[#59636e]">
                    mealie 独立测试：{empirical.mealie_blind_120?.hit_prs ?? 0} PR
                  </div>
                </div>
              )}

              <div className="rounded border border-[#eaeef2] bg-[#fbfcfe] px-3 py-2">
                <div className="text-[#59636e]">
                  {empirical.history_probe ? "历史提交检索" : "验证状态"}
                </div>
                <div className="mt-0.5 font-mono font-semibold text-[#14243a]">
                  {empirical.history_probe
                    ? `${empirical.history_probe.tp_commits} 笔确认命中`
                    : empirical.lifecycle === "validated"
                      ? "已验证"
                      : "已实现"}
                </div>
                <div className="mt-0.5 flex flex-wrap items-center gap-x-2 gap-y-0.5 font-mono text-[11px] text-[#59636e]">
                  {empirical.history_probe ? (
                    empirical.history_probe.samples?.length ? (
                      empirical.history_probe.samples.slice(0, 2).map((s) => (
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
                    ) : (
                      empirical.history_probe.sample_refs.slice(0, 2).join(", ")
                    )
                  ) : empirical.lifecycle === "validated" ? (
                    "已在真实仓库验证"
                  ) : (
                    "基准通过 · 样本未触发"
                  )}
                </div>
              </div>
            </div>
          )}
        </section>
      )}

      {r && !compact && (
        <>
          {guide && <Conditions guide={guide} />}
          <RelatedRules rules={related} onSelect={onSelect} />
          <div>
            <Fold title="技术细节与引擎实现">
              <Fields
                rows={[
                  ["检测对象", d?.target],
                  ["触发定义", trigger],
                  ["排除条件", d?.non_trigger],
                  ["红线条件", r.gatekeeper_condition],
                  ["适用范围", r.applicable_scope],
                  ["关注问题", why?.observed_problem],
                  ["检测价值", why?.why_worth_detecting],
                  ["潜在影响", why?.expected_consequence],
                  ["覆盖差异", coverage],
                  ["设计考虑", why?.value],
                  ["原始建议", r.suggested_action],
                  ["复核细节", limits?.manual_review],
                ]}
              />
              {!!d?.trigger_features?.length && (
                <>
                  <h4 className="font-semibold">判定特征</h4>
                  <ul className="divide-y divide-[#d8dee4]">
                    {d.trigger_features.map((f, i) => (
                      <li key={i} className="grid gap-1 py-2">
                        <code className="overflow-x-auto text-[13px] whitespace-nowrap text-[#075ebf]">
                          {f.name} {f.operator} {f.threshold != null && JSON.stringify(f.threshold)}
                        </code>
                        <span>
                          {f.source}{" "}
                          <small className="text-[#59636e]">
                            · {f.value_type} · {f.required ? "必需" : "可选"}
                          </small>
                        </span>
                      </li>
                    ))}
                  </ul>
                </>
              )}
              <h4 className="font-semibold">三轴分类与检测机制</h4>
              <Fields
                rows={[
                  ["所属规则包", packFullLabel],
                  ["前置依赖包", r.requires?.length ? r.requires.join("、") : "无"],
                  ["质量属性", r.quality_attr ? `${qualityAttrLabel(r.quality_attr)} (${r.quality_attr})` : ""],
                  ["破坏性影响", r.breaking_impact ? `${breakingImpactLabel(r.breaking_impact)} (${r.breaking_impact})` : ""],
                  ["目标语言", r.language || "python"],
                  ["历史分类", r.rule_family ? `${r.rule_family}（已弃用）` : ""],
                  ["风险性质", riskNatureLabel(r.risk_nature || d?.impact_type)],
                  ["依赖层级", dependencyLevelLabel(r.dependency_level)],
                  ["适用对象", r.applicability?.join("、")],
                  ["分析层", targetLayerLabels(r.target_layer)],
                  ["输入", d?.inputs?.join("、")],
                  ["上下文", d?.context_slice],
                  ["输出", d?.finding],
                  ["证据类型", evidenceTypeLabels(r.evidence_types, r.evidence_type)],
                  ["证据位置", d?.evidence_location?.join("、")],
                  ["维护方", r.owner],
                  ["默认权重", String(r.default_weight)],
                  ["当前配置权重", config && String(config.rule_weights[ruleId] ?? r.default_weight)],
                ]}
              />
              {r.params?.map((p) => (
                <p key={p.name}>
                  {p.label || p.name} · 默认值 {p.default ?? "未指定"} · 范围 {p.min ?? "不限"} 至{" "}
                  {p.max ?? "不限"}
                </p>
              ))}
            </Fold>
            <Fold title="理论与标准依据">
              {(() => {
                const kindInfo = basisKindMeta(r.basis?.kind);
                const parsedRefs = (references ?? []).map(parseRuleReference);
                return (
                  <div className="space-y-3">
                    <div className="rounded-lg border border-[#d8dee4] bg-[#f6f8fa] px-3.5 py-2.5">
                      <div className="flex flex-wrap items-center gap-2">
                        <span className="text-xs font-medium text-[#59636e]">依据来源</span>
                        <span
                          className="rounded-full border border-[#b6d8fc] bg-white px-2.5 py-0.5 text-xs font-semibold text-[#075ebf]"
                          title={r.basis?.kind || undefined}
                        >
                          {kindInfo.label}
                        </span>
                      </div>
                      <p className="mt-1 mb-0 text-xs leading-relaxed text-[#45576b]">
                        {kindInfo.description}
                      </p>
                    </div>

                    {parsedRefs.length > 0 ? (
                      <ul className="space-y-2.5 pl-0 list-none">
                        {parsedRefs.map((item) => (
                          <li
                            key={item.raw}
                            className="rounded-lg border border-[#d8dee4] bg-white p-3"
                          >
                            <div className="flex flex-wrap items-center justify-between gap-2">
                              <div className="flex flex-wrap items-center gap-1.5">
                                <span
                                  className={`rounded-full border px-2 py-0.5 text-[11px] font-semibold ${item.badgeClass}`}
                                >
                                  {item.categoryLabel}
                                </span>
                                <span className="text-xs font-medium text-[#35475c]">
                                  {item.sourceTag}
                                </span>
                              </div>
                              {item.links.length > 0 && (
                                <div className="flex flex-wrap items-center gap-1.5">
                                  {item.links.map((link) => (
                                    <a
                                      key={link.href}
                                      href={link.href}
                                      target="_blank"
                                      rel="noreferrer"
                                      className="inline-flex items-center gap-1 rounded border border-[#d0d7de] bg-[#f6f8fa] px-2 py-0.5 text-[11px] font-medium text-[#0969da] hover:border-[#0969da] hover:bg-[#ddf4ff]/50"
                                    >
                                      {link.label}
                                      <ExternalLink size={11} />
                                    </a>
                                  ))}
                                </div>
                              )}
                            </div>
                            <p className="mt-1.5 mb-0 text-[13px] leading-relaxed text-[#1f2328]">
                              {item.zhSummary}
                            </p>
                            <p className="mt-1 mb-0 font-mono text-[11.5px] leading-snug text-[#59636e]">
                              {item.raw}
                            </p>
                          </li>
                        ))}
                      </ul>
                    ) : (
                      <p className="text-xs text-[#59636e]">暂未提供参考资料。</p>
                    )}

                    <p className="m-0 text-xs text-[#59636e]">
                      注：上述标准与官方文档用于说明规则的设计依据与风险机理，不代表每次静态命中均为确认缺陷。
                    </p>
                  </div>
                );
              })()}
            </Fold>
            <Fold title="能力边界与验证记录">
              <Fields
                rows={[
                  ["可能误报", limits?.false_positive],
                  ["可能漏报", limits?.false_negative],
                  ["动态语言", limits?.dynamic_language],
                  ["无法判定", limits?.does_not_decide || r.limitations],
                ]}
              />
              <h4 className="font-semibold">验证要求</h4>
              <p className="text-xs text-[#59636e]">
                这里记录规则的验证方法和验收标准，不代表本次告警已被人工确认。
              </p>
              {validation ? (
                <Fields
                  rows={[
                    ["验证级别", validationLevelLabel(validation.level)],
                    ["数据集", validation.dataset],
                    ["方法", validation.method],
                    ["判定依据", validation.oracle],
                    ["指标", validation.metrics?.join("、")],
                    ["验收条件", validation.acceptance_criteria],
                    ["待解决问题", validation.unresolved_questions?.join("；")],
                  ]}
                />
              ) : (
                <p>暂未提供验证方案。</p>
              )}
            </Fold>
          </div>
        </>
      )}
    </article>
  );
}
