"use client";

import { useState, type ReactNode } from "react";
import { ChevronDown, ChevronRight } from "lucide-react";

type Tone = "default" | "warning" | "info";

type Props = {
  title: string;
  summary?: ReactNode;
  badge?: ReactNode;
  icon?: ReactNode;
  tone?: Tone;
  defaultOpen?: boolean;
  compact?: boolean;
  className?: string;
  children: ReactNode;
};

const TONE_STYLES: Record<Tone, { wrapper: string; header: string; border: string }> = {
  default: {
    wrapper: "border-[#d0d7de] bg-white",
    header: "bg-[#f6f8fa] hover:bg-[#eef2f6] text-[#1f2328]",
    border: "border-[#d8dee4]",
  },
  warning: {
    wrapper: "border-[#d4a72c]/75 bg-white",
    header: "bg-[#fff8c5]/55 hover:bg-[#fff8c5]/85 text-[#6a4c00]",
    border: "border-[#d4a72c]/50",
  },
  info: {
    wrapper: "border-[#b6d8fc] bg-white",
    header: "bg-[#f3f8ff] hover:bg-[#e7f2ff] text-[#14243a]",
    border: "border-[#b6d8fc]/70",
  },
};

/**
 * Reusable progressive-disclosure container: shows a concise one-line summary
 * by default and reveals full tables, prose, or audit details on click.
 */
export function DisclosureSection({
  title,
  summary,
  badge,
  icon,
  tone = "default",
  defaultOpen = false,
  compact = false,
  className = "",
  children,
}: Props) {
  const [open, setOpen] = useState(defaultOpen);
  const styles = TONE_STYLES[tone];

  return (
    <section className={`overflow-hidden rounded-lg border ${styles.wrapper} ${className}`}>
      <button
        type="button"
        onClick={() => setOpen((v) => !v)}
        aria-expanded={open}
        className={`flex w-full flex-wrap items-center justify-between gap-2 text-left transition ${styles.header} ${
          compact ? "px-3 py-2 text-xs" : "px-4 py-3 text-[13px]"
        }`}
      >
        <span className="flex min-w-0 items-center gap-2">
          {open ? (
            <ChevronDown size={compact ? 14 : 15} className="shrink-0 opacity-75" />
          ) : (
            <ChevronRight size={compact ? 14 : 15} className="shrink-0 opacity-75" />
          )}
          {icon && <span className="shrink-0">{icon}</span>}
          <span className="font-semibold">{title}</span>
          {badge}
        </span>

        <span className="flex min-w-0 items-center gap-2 text-xs text-[#59636e]">
          {summary && <span className="truncate">{summary}</span>}
          <span className="shrink-0 font-medium text-[#0969da]">
            {open ? "收起" : "展开"}
          </span>
        </span>
      </button>

      {open && (
        <div
          className={`border-t ${styles.border} ${
            compact ? "p-3" : "p-4 sm:p-5"
          }`}
        >
          {children}
        </div>
      )}
    </section>
  );
}
