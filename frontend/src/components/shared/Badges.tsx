"use client";

import {
  AlertCircle,
  Code2,
  Database,
  GitPullRequest,
  LockKeyhole,
  Network,
  Package,
  Settings2,
  ShieldAlert,
} from "lucide-react";
import {
  breakingImpactLabel,
  qualityAttrLabel,
  riskLabel,
  severityLabel,
} from "@/lib/formatters";

export function DomainIcon({ domain, size = 15 }: { domain: string; size?: number }) {
  if (domain === "api") return <Network size={size} />;
  if (domain === "auth") return <LockKeyhole size={size} />;
  if (domain === "data") return <Database size={size} />;
  if (domain === "config") return <Settings2 size={size} />;
  if (domain === "code") return <Code2 size={size} />;
  if (domain === "workflow") return <GitPullRequest size={size} />;
  return <AlertCircle size={size} />;
}

export function PackPill({
  pack,
  label,
  alwaysOn = false,
  compact = false,
  title,
}: {
  pack: string;
  label?: string;
  alwaysOn?: boolean;
  compact?: boolean;
  title?: string;
}) {
  const isBase = alwaysOn || pack === "python" || pack === "workflow";
  const tone = isBase
    ? "border-[#d0d7de] bg-[#f6f8fa] text-[#45576b]"
    : "border-[#b6d8fc] bg-[#edf6ff] text-[#075ebf]";
  return (
    <span
      title={title ?? (label && label !== pack ? `${label} (${pack})` : pack)}
      className={`inline-flex items-center gap-1 rounded-full border font-medium whitespace-nowrap ${
        compact ? "px-1.5 py-0.2 font-mono text-[10.5px] leading-4" : "px-2 py-0.5 text-[11px] leading-4"
      } ${tone}`}
    >
      {!compact && <Package size={11} className="shrink-0" />}
      <span>{compact ? pack : label || pack}</span>
    </span>
  );
}

export function QualityAttrPill({ qualityAttr }: { qualityAttr?: string | null }) {
  if (!qualityAttr) return null;
  const tone =
    qualityAttr === "security"
      ? "border-[#ffc1c0] bg-[#fff1f0] text-[#b4232a]"
      : qualityAttr === "compatibility"
        ? "border-[#d8b9ff] bg-[#fbefff] text-[#8250df]"
        : qualityAttr === "reliability"
          ? "border-[#e5c56b] bg-[#fff8c5]/80 text-[#7d5500]"
          : qualityAttr === "maintainability"
            ? "border-[#b6d8fc] bg-[#eff8ff] text-[#0969da]"
            : "border-[#d0d7de] bg-[#f6f8fa] text-[#526478]";
  return (
    <span
      title={`横切质量属性：${qualityAttrLabel(qualityAttr)} (${qualityAttr})`}
      className={`inline-flex items-center rounded-full border px-2 py-0.5 text-[11px] font-medium leading-4 whitespace-nowrap ${tone}`}
    >
      {qualityAttrLabel(qualityAttr)}
    </span>
  );
}

export function BreakingImpactPill({
  impact,
  showNone = false,
}: {
  impact?: string | null;
  showNone?: boolean;
}) {
  if (!impact || (impact === "none" && !showNone)) return null;
  const tone =
    impact === "breaking"
      ? "border-[#ff8182] bg-[#ffebe9] text-[#cf222e]"
      : impact === "contract_change"
        ? "border-[#80ccff] bg-[#ddf4ff] text-[#0969da]"
        : "border-[#d0d7de] bg-[#f6f8fa] text-[#59636e]";
  return (
    <span
      title={`破坏性影响：${breakingImpactLabel(impact)} (${impact})`}
      className={`inline-flex items-center rounded-full border px-2 py-0.5 text-[11px] font-semibold leading-4 whitespace-nowrap ${tone}`}
    >
      {breakingImpactLabel(impact)}
    </span>
  );
}

export function RiskPill({ level, score }: { level: string; score?: number }) {
  const tone =
    level === "high"
      ? "bg-[#ffebe9] text-[#cf222e] border-[#ff8182]"
      : level === "medium"
        ? "bg-[#fff8c5] text-[#9a6700] border-[#d4a72c]"
        : "bg-[#dafbe1] text-[#1a7f37] border-[#4ac26b]";
  return (
    <span className={`inline-flex items-center gap-1 rounded-full border px-2.5 py-0.5 text-xs font-semibold leading-5 whitespace-nowrap ${tone}`}>
      {riskLabel(level)}
      {typeof score === "number" ? ` · ${score}/100` : ""}
    </span>
  );
}

export function SeverityPill({ severity }: { severity: string }) {
  const norm = severity.toLowerCase();
  const tone =
    norm === "critical" || norm === "high"
      ? "bg-[#ffebe9] text-[#cf222e] border-[#ff8182]"
      : norm === "medium"
        ? "bg-[#fff8c5] text-[#9a6700] border-[#d4a72c]"
        : "bg-[#f6f8fa] text-[#59636e] border-[#d0d7de]";
  return (
    <span className={`inline-flex items-center rounded-full border px-2 py-0.5 text-[11px] font-semibold leading-4 whitespace-nowrap ${tone}`}>
      {severityLabel(severity)}
    </span>
  );
}

export function OutcomePill({
  stateKey,
  label,
  variant,
}: {
  stateKey: string;
  label: string;
  variant?: "boundary" | "not_applicable";
}) {
  const tone =
    stateKey === "Hit"
      ? "bg-[#ffebe9] text-[#cf222e] border-[#ff8182]"
      : stateKey === "NotFound"
        ? "bg-[#dafbe1] text-[#1a7f37] border-[#4ac26b]"
        : stateKey === "Unanalyzed"
          ? variant === "not_applicable"
            ? "bg-[#f6f8fa] text-[#526478] border-[#d0d7de]"
            : "bg-[#fff8c5]/80 text-[#7d5500] border-[#d4a72c]/70"
          : stateKey === "excluded_by_stack"
            ? "border-dashed bg-[#f6f8fa] text-[#6e7781] border-[#c5d0dc]"
            : "bg-[#f6f8fa] text-[#59636e] border-[#d0d7de]";
  const tip =
    stateKey === "Hit"
      ? "命中（Hit）：检测到明确风险特征，生成可定位证据并计入评分"
      : stateKey === "NotFound"
        ? "未发现（NotFound）：在适用上下文内完整执行且未发现风险特征，不构成全局安全证明"
        : stateKey === "Unanalyzed"
          ? variant === "not_applicable"
            ? "无法分析 · 未涉及（Unanalyzed）：本次变更未涉及该规则检查的模块或语法对象，不生成线索也不视作安全证明"
            : "无法分析 · 静态边界（Unanalyzed）：触及第三方基类、动态表达式或解析降级等静态分析边界而保守跳过，需人工确认"
          : stateKey === "excluded_by_stack"
            ? "未适用技术栈（excluded_by_stack）：规则所属规则包未在本次分析激活，不进入 rule_outcomes，不计入 Unanalyzed"
            : stateKey === "disabled"
              ? "未启用：所属规则包已激活，但当前审查策略或预设未启用该规则"
              : undefined;
  return (
    <span
      title={tip}
      className={`inline-flex items-center rounded-full border px-2 py-0.5 text-[11px] font-semibold leading-4 whitespace-nowrap ${tone}`}
    >
      {label}
    </span>
  );
}

export function GatekeeperPill({ compact = false }: { compact?: boolean }) {
  return (
    <span
      title="红线（Gatekeeper）：命中高危结构性风险规则时一票抬升复核等级至「优先复核」，统计分保持不变"
      className="inline-flex items-center gap-1 rounded-full border border-[#cf222e] bg-[#cf222e] px-2.5 py-0.5 text-xs font-semibold leading-5 text-white whitespace-nowrap"
    >
      <ShieldAlert size={12} />
      {compact ? "红线" : "命中红线 · Gatekeeper"}
    </span>
  );
}
