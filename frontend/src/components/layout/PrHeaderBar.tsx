"use client";

import {
  ArrowUpRight,
  Code2,
  FileText,
  ShieldAlert,
  SlidersHorizontal,
} from "lucide-react";
import { shortSha } from "@/lib/formatters";
import type { AnalysisMode, Report, TabId } from "@/types/audit";
import { GatekeeperPill, RiskPill } from "@/components/shared/Badges";

type Props = {
  report: Report | null;
  mode: AnalysisMode;
  activeTab: TabId;
  isDirty: boolean;
  onSelectTab: (tab: TabId) => void;
};

const TABS: { id: TabId; label: string; icon: typeof FileText }[] = [
  { id: "overview", label: "审查概览", icon: FileText },
  { id: "code", label: "代码审查", icon: Code2 },
  { id: "rules", label: "规则评估结果", icon: ShieldAlert },
  { id: "policy", label: "评分策略", icon: SlidersHorizontal },
];

export function PrHeaderBar({ report, mode, activeTab, isDirty, onSelectTab }: Props) {
  const showCompactVerdict = Boolean(report && activeTab !== "overview");

  return (
    <div className="border-b border-[#d0d7de] bg-white px-4 pt-4 sm:px-6">
      <div className="flex flex-wrap items-center gap-2.5">
        <h1 className="m-0 text-xl font-semibold tracking-tight text-[#1f2328]">
          {report ? (
            report.pr_number ? (
              <>
                <span className="mr-1.5 font-mono text-[#59636e]">#{report.pr_number}</span>
                {report.title}
              </>
            ) : (
              <span className="inline-flex items-center gap-1.5 font-mono text-[18px]">
                <span className="rounded bg-[#f6f8fa] px-1.5 py-0.5 text-[#1f2328]">{report.base_ref}</span>
                <span className="text-[#59636e]">→</span>
                <span className="rounded bg-[#ddf4ff] px-1.5 py-0.5 text-[#0969da]">{report.head_ref}</span>
              </span>
            )
          ) : (
            "正在载入审查报告…"
          )}
        </h1>

        {showCompactVerdict && report && (
          <>
            <RiskPill level={report.risk_level} score={report.score} />
            {report.score_basis.gatekeeper_lift && <GatekeeperPill compact />}
          </>
        )}
      </div>

      {report && (
        <div className="mt-2 flex flex-wrap items-center gap-x-2.5 gap-y-1 text-xs text-[#59636e]">
          <span className="font-medium text-[#1f2328]">{report.repo}</span>
          <span>·</span>
          <span>{mode === "sample" ? report.author ?? "Open-source contributor" : "本地 Git 三点快照"}</span>
          <span>·</span>
          <span className="font-mono">
            {shortSha(report.base_sha)} → {shortSha(report.head_sha)}
          </span>
          <span>·</span>
          <span>
            {report.summary.files_changed} 文件（
            <span className="font-semibold text-[#1a7f37]">+{report.summary.additions}</span> /{" "}
            <span className="font-semibold text-[#cf222e]">−{report.summary.deletions}</span>）
          </span>
          {report.config_snapshot && (
            <button
              type="button"
              onClick={() => onSelectTab("policy")}
              className="rounded-full border border-[#d0d7de] bg-[#f6f8fa] px-2 py-0.5 text-[11px] font-medium text-[#1f2328] hover:border-[#0969da] hover:text-[#0969da]"
              title="当前生效的审查策略，点击可调整权重与阈值"
            >
              策略：{report.config_snapshot.preset_name}
              {report.config_snapshot.customized ? " · 定制" : ""}
            </button>
          )}
          {mode === "sample" && report.url && (
            <a
              href={report.url}
              target="_blank"
              rel="noreferrer"
              className="inline-flex items-center gap-0.5 font-medium text-[#0969da] hover:underline"
            >
              GitHub 原 PR <ArrowUpRight size={12} />
            </a>
          )}
        </div>
      )}

      {/* GitHub Primer UnderlineNav */}
      <nav className="mt-3 -mb-px flex items-center gap-1 overflow-x-auto" aria-label="审查视图导航">
        {TABS.map(({ id, label, icon: Icon }) => {
          const isActive = activeTab === id;
          return (
            <button
              key={id}
              type="button"
              onClick={() => onSelectTab(id)}
              className={`relative inline-flex shrink-0 items-center gap-1.5 border-b-2 px-3 py-2 text-[13px] font-medium whitespace-nowrap transition ${
                isActive
                  ? "border-[#fd8c73] font-semibold text-[#1f2328]"
                  : "border-transparent text-[#59636e] hover:border-[#d0d7de] hover:text-[#1f2328]"
              }`}
            >
              <Icon size={15} />
              <span>{label}</span>
              {id === "code" && report && (
                <span className="rounded-full bg-[#eaeef2] px-1.5 py-0.2 text-[11px] font-semibold text-[#1f2328]">
                  {report.files.length}
                </span>
              )}
              {id === "rules" && report && (
                <span
                  className={`rounded-full px-1.5 py-0.2 text-[11px] font-semibold ${
                    report.findings.length > 0
                      ? "bg-[#ffebe9] text-[#cf222e]"
                      : "bg-[#eaeef2] text-[#1f2328]"
                  }`}
                >
                  {report.findings.length}
                </span>
              )}
              {id === "policy" && isDirty && (
                <span className="h-2 w-2 rounded-full bg-[#bf8700]" title="有未应用的策略更改" />
              )}
            </button>
          );
        })}
      </nav>
    </div>
  );
}
