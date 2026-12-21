"use client";

import {
  AlertCircle,
  Code2,
  Database,
  GitPullRequest,
  LockKeyhole,
  Network,
  Settings2,
  ShieldAlert,
} from "lucide-react";
import { riskLabel, severityLabel } from "@/lib/formatters";

export function DomainIcon({ domain, size = 15 }: { domain: string; size?: number }) {
  if (domain === "api") return <Network size={size} />;
  if (domain === "auth") return <LockKeyhole size={size} />;
  if (domain === "data") return <Database size={size} />;
  if (domain === "config") return <Settings2 size={size} />;
  if (domain === "code") return <Code2 size={size} />;
  if (domain === "workflow") return <GitPullRequest size={size} />;
  return <AlertCircle size={size} />;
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
          : stateKey === "disabled"
            ? "未启用：当前审查策略未启用该规则"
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
