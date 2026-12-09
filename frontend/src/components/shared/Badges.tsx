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

export function OutcomePill({ stateKey, label }: { stateKey: string; label: string }) {
  const tone =
    stateKey === "Hit"
      ? "bg-[#ffebe9] text-[#cf222e] border-[#ff8182]"
      : stateKey === "NotFound"
        ? "bg-[#dafbe1] text-[#1a7f37] border-[#4ac26b]"
        : stateKey === "Unanalyzed"
          ? "bg-[#fff8c5] text-[#9a6700] border-[#d4a72c]"
          : "bg-[#f6f8fa] text-[#59636e] border-[#d0d7de]";
  return (
    <span className={`inline-flex items-center rounded-full border px-2 py-0.5 text-[11px] font-semibold leading-4 whitespace-nowrap ${tone}`}>
      {label}
    </span>
  );
}

export function GatekeeperPill({ compact = false }: { compact?: boolean }) {
  return (
    <span className="inline-flex items-center gap-1 rounded-full border border-[#cf222e] bg-[#cf222e] px-2.5 py-0.5 text-xs font-semibold leading-5 text-white whitespace-nowrap">
      <ShieldAlert size={12} />
      {compact ? "Gatekeeper" : "一票抬升"}
    </span>
  );
}
