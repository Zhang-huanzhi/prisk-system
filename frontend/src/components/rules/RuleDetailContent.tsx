import type { ReactNode } from "react";
import { DomainIcon, SeverityPill } from "@/components/shared/Badges";
import type { AuditConfig, Evidence, Report, RuleCatalogItem } from "@/types/audit";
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
  onSelect: (id: string) => void;
};

function Fields({ rows }: { rows: [string, ReactNode][] }) {
  return <dl className="grid gap-2">
    {rows.map(([label, value]) => value && <div key={label} className="grid gap-1 sm:grid-cols-[6em_1fr] sm:gap-3">
      <dt className="text-[#59636e]">{label}</dt><dd className="min-w-0">{value}</dd>
    </div>)}
  </dl>;
}

function Fold({ title, children }: { title: string; children: ReactNode }) {
  return <details className="border-t border-[#d8dee4] py-3">
    <summary className="cursor-pointer font-semibold hover:text-[#0969da]">{title}</summary>
    <div className="mt-3 space-y-3">{children}</div>
  </details>;
}

export function RuleDetailContent({ ruleId, rule: r, report, config, onLocate, compact, catalogMap, onSelect }: DetailProps & { compact?: boolean }) {
  const d = r?.definition;
  const why = r?.rationale;
  const limits = r?.limitations_detail;
  const validation = r?.validation_obligation;
  const references = r?.basis?.references?.length ? r.basis.references : r?.references;
  const trigger = d?.trigger || r?.trigger;
  const evidence = report && <RuleReportEvidence report={report} ruleId={ruleId} onLocate={onLocate} />;
  const guide = Object.hasOwn(guides, ruleId) ? guides[ruleId] : undefined;
  const related = (guide?.related ?? []).flatMap(id => catalogMap.get(id) ?? []);
  const coverage = why?.coverage_gap?.split(/(\b[a-z]+\.[a-z_]+\b)/g).map((part, i) => {
    const target = catalogMap.get(part);
    return target && target.rule_id !== ruleId
      ? <button key={i} className="text-[#0969da] underline" onClick={() => onSelect(part)}>{target.name}</button>
      : part;
  });
  return (
    <article className={`space-y-5 leading-6 [overflow-wrap:anywhere] ${compact ? "text-[13px]" : "text-sm"}`}>
      <header>
        {r && <div className="flex flex-wrap items-center gap-2 text-xs text-[#526478]">
          <span className="flex items-center gap-1 text-[#0969da]"><DomainIcon domain={r.domain} />{r.domain_label}</span>
          <SeverityPill severity={r.severity} />
          {r.gatekeeper && <span className="rounded-full bg-[#cf222e] px-2 py-0.5 font-semibold text-white">红线</span>}
        </div>}
        <h2 className={`mt-2 font-bold text-[#14243a] ${compact ? "text-lg" : "text-xl sm:text-[23px]"}`}>{r?.name ?? "规则定义暂不可用"}</h2>
        {r ? <RuleIdentity rule={r} /> : <code>{ruleId}</code>}
        {r && <p className="mt-2 text-[15px] leading-6 text-[#35475c]">{guide?.summary || why?.observed_problem || trigger}</p>}
      </header>
      {compact && evidence}
      {r && guide && <>
        {!compact && <Examples ruleId={ruleId} guide={guide} />}
        <ReviewSteps guide={guide} />
      </>}
      {r && !guide && <p>{r.suggested_action}</p>}
      {!compact && evidence}
      {r && !compact && <>
        {guide && <Conditions guide={guide} />}
        <RelatedRules rules={related} onSelect={onSelect} />
        <div>
          <Fold title="技术细节与引擎实现">
            <Fields rows={[
              ["检测对象", d?.target], ["触发定义", trigger], ["排除条件", d?.non_trigger],
              ["红线条件", r.gatekeeper_condition], ["适用范围", r.applicable_scope],
              ["关注问题", why?.observed_problem], ["检测价值", why?.why_worth_detecting],
              ["潜在影响", why?.expected_consequence], ["覆盖差异", coverage], ["设计考虑", why?.value],
              ["原始建议", r.suggested_action], ["复核细节", limits?.manual_review],
            ]} />
            {!!d?.trigger_features?.length && <>
              <h4 className="font-semibold">判定特征</h4>
              <ul className="divide-y divide-[#d8dee4]">
                {d.trigger_features.map((f, i) => <li key={i} className="grid gap-1 py-2">
                  <code className="overflow-x-auto text-[13px] whitespace-nowrap text-[#075ebf]">
                    {f.name} {f.operator} {f.threshold != null && JSON.stringify(f.threshold)}
                  </code>
                  <span>{f.source} <small className="text-[#59636e]">· {f.value_type} · {f.required ? "必需" : "可选"}</small></span>
                </li>)}
              </ul>
            </>}
            <h4 className="font-semibold">检测机制与证据</h4>
            <Fields rows={[
              ["规则类别", r.rule_family], ["风险性质", r.risk_nature || d?.impact_type], ["依赖层级", r.dependency_level],
              ["适用对象", r.applicability?.join("、")], ["分析层", r.target_layer?.join("、")],
              ["输入", d?.inputs?.join("、")], ["上下文", d?.context_slice], ["输出", d?.finding],
              ["证据类型", r.evidence_types?.join("、") || r.evidence_type], ["证据位置", d?.evidence_location?.join("、")],
              ["维护方", r.owner], ["默认权重", String(r.default_weight)],
              ["当前配置权重", config && String(config.rule_weights[ruleId] ?? r.default_weight)],
            ]} />
            {r.params?.map(p => <p key={p.name}>{p.label || p.name} · 默认值 {p.default ?? "未指定"} · 范围 {p.min ?? "不限"} 至 {p.max ?? "不限"}</p>)}
          </Fold>
          <Fold title="理论与标准依据">
            <p>{r.basis?.kind || "依据类别暂未提供"}</p>
            {references?.length ? <ul className="list-disc pl-5">{references.map(ref => <li key={ref}>
              {/^https?:\/\//i.test(ref) ? <a className="text-[#0969da] underline" href={ref} target="_blank" rel="noreferrer">{ref}</a> : ref}
            </li>)}</ul> : <p>暂未提供参考资料。</p>}
          </Fold>
          <Fold title="能力边界与验证记录">
            <Fields rows={[["可能误报", limits?.false_positive], ["可能漏报", limits?.false_negative],
              ["动态语言", limits?.dynamic_language], ["无法判定", limits?.does_not_decide || r.limitations]]} />
            <h4 className="font-semibold">验证要求</h4>
            <p className="text-xs text-[#59636e]">这里记录规则的验证方法和验收标准，不代表本次告警已被人工确认。</p>
            {validation ? <Fields rows={[
              ["验证级别", validation.level], ["数据集", validation.dataset], ["方法", validation.method],
              ["判定依据", validation.oracle], ["指标", validation.metrics?.join("、")], ["验收条件", validation.acceptance_criteria],
              ["待解决问题", validation.unresolved_questions?.join("；")],
            ]} /> : <p>暂未提供验证方案。</p>}
          </Fold>
        </div>
      </>}
    </article>
  );
}
