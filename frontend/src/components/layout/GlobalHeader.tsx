"use client";

import { BookOpen, Compass, FlaskConical, Gauge, GitPullRequest, ShieldCheck } from "lucide-react";
import type { Report, TopView } from "@/types/audit";

type Props = {
  activeView: TopView;
  ruleCount: number | null;
  report: Report | null;
  onSelectView: (view: TopView) => void;
};

const NAV_ITEMS: { id: TopView; label: string; icon: typeof Compass }[] = [
  { id: "intro", label: "系统介绍", icon: Compass },
  { id: "kb", label: "规则知识库", icon: BookOpen },
  { id: "scoring", label: "评分模型与策略", icon: Gauge },
  { id: "evaluation", label: "实证验证", icon: FlaskConical },
  { id: "workbench", label: "代码审查工作台", icon: GitPullRequest },
];

function riskDotColor(level: string): string {
  if (level === "high") return "bg-[#cf222e]";
  if (level === "medium") return "bg-[#bf8700]";
  return "bg-[#1a7f37]";
}

export function GlobalHeader({ activeView, ruleCount, report, onSelectView }: Props) {
  const activeContextLabel = report
    ? report.pr_number
      ? `#${report.pr_number}`
      : `${report.base_ref ?? "base"} → ${report.head_ref ?? "head"}`
    : null;

  return (
    <header className="sticky top-0 z-40 border-b border-[#d0d7de] bg-white">
      <div className="mx-auto flex max-w-[1440px] flex-wrap items-center justify-between gap-x-3 px-4 py-2 lg:grid lg:h-14 lg:grid-cols-[1fr_auto_164px] lg:px-6 lg:py-0">
        {/* Left: Unified System Branding */}
        <button
          type="button"
          onClick={() => onSelectView("intro")}
          className="flex min-w-0 flex-1 items-center gap-2.5 text-left lg:flex-initial lg:justify-self-start"
          title="返回系统介绍首页"
        >
          <span className="flex h-8 w-8 shrink-0 items-center justify-center rounded-md bg-[#14243a] text-white">
            <ShieldCheck size={17} />
          </span>
          <div className="flex min-w-0 items-center gap-2">
            <strong className="truncate text-[14px] font-semibold tracking-tight text-[#1f2328]">
              后端代码变更风险分析与审查系统
            </strong>
            <span className="hidden items-center gap-1 rounded border border-[#d0d7de] bg-[#f6f8fa] px-1.5 py-0.5 font-mono text-[10.5px] font-medium text-[#59636e] xl:inline-flex">
              Prisk-System
              <span className="rounded bg-[#ddf4ff] px-1 py-0.2 font-semibold text-[#0969da]">v2.1</span>
            </span>
          </div>
        </button>

        {/* Center: Five-Module Primary Navigation */}
        <nav
          className="order-last mt-2 flex w-full items-center justify-between gap-0.5 overflow-x-auto lg:order-none lg:mt-0 lg:w-auto lg:justify-self-center"
          aria-label="系统主导航"
        >
          {NAV_ITEMS.map(({ id, label, icon: Icon }) => {
            const isActive = activeView === id;
            return (
              <button
                key={id}
                type="button"
                onClick={() => onSelectView(id)}
                aria-current={isActive ? "page" : undefined}
                className={`inline-flex shrink-0 items-center gap-1.5 rounded-md px-1.5 py-2 text-[13px] sm:px-2.5 sm:text-[13.5px] transition ${
                  isActive
                    ? "bg-[#ddf4ff] font-semibold text-[#0969da]"
                    : "font-medium text-[#59636e] hover:bg-[#f6f8fa] hover:text-[#1f2328]"
                }`}
              >
                <Icon className="hidden sm:block" size={15} />
                <span className="max-sm:text-[12px]">{label}</span>
                {id === "kb" && ruleCount != null && (
                  <span
                    className={`hidden rounded-full px-1.5 sm:block py-0.2 font-mono text-[10.5px] font-semibold ${
                      isActive ? "bg-white text-[#0969da]" : "bg-[#eaeef2] text-[#59636e]"
                    }`}
                  >
                    {ruleCount}
                  </span>
                )}
              </button>
            );
          })}
        </nav>

        {/* Right: Active Workbench Status Shortcut (fixed slot on lg+ to prevent nav shift) */}
        <div className="flex shrink-0 items-center justify-end lg:w-[164px] lg:justify-self-end">
          {activeContextLabel && report && activeView !== "workbench" && (
            <button
              type="button"
              onClick={() => onSelectView("workbench")}
              className="inline-flex max-w-[160px] shrink-0 items-center gap-1.5 rounded-full border border-[#d0d7de] bg-[#f6f8fa] px-2.5 py-1 text-[12px] hover:border-[#0969da]"
              title="查看当前正在审查的分支或 PR"
            >
              <span className={`h-2 w-2 shrink-0 rounded-full ${riskDotColor(report.risk_level)}`} />
              <span className="truncate font-mono">{activeContextLabel}</span>
              <span className="shrink-0">继续审查</span>
            </button>
          )}
        </div>
      </div>
    </header>
  );
}
