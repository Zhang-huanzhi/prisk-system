"use client";

import { useEffect, useId, useRef, useState } from "react";
import { CircleHelp } from "lucide-react";

export type TermKey = "gatekeeper" | "unanalyzed" | "not_found" | "hit" | "anchor_k" | "rerun_tier";

const TERM_GLOSSARY: Record<TermKey, { term: string; description: string }> = {
  gatekeeper: {
    term: "红线（Gatekeeper）",
    description:
      "高危破坏性结构规则（涵盖 Django / Alembic 破坏性迁移、DRF 权限策略降级与全局安全配置弱化、FastAPI 鉴权依赖移除等）满足触发条件时，直接一票抬升至「优先复核」，统计分本身保持不变。",
  },
  unanalyzed: {
    term: "无法分析（Unanalyzed）",
    description:
      "三态原则下的保守终态，包含两类正常情形：① 本次变更未涉及该规则检查的模块或语法对象；② 触及第三方基类、动态语法或解析降级等静态分析边界。引擎不靠命名猜测，也不将未分析粉饰为代码安全。",
  },
  not_found: {
    term: "未发现（NotFound）",
    description:
      "规则在适用上下文内完整执行且未检测到对应风险特征；仅表示当前规则未命中，不构成全局代码安全证明。",
  },
  hit: {
    term: "命中（Hit）",
    description:
      "检测到符合规则定义的静态风险特征，生成可定位证据并按规则去重计入复核优先级评分。",
  },
  anchor_k: {
    term: "指数饱和锚点 k=12",
    description:
      "评分公式 S = min(100, round(100 × (1 − e^(−W/12)))) 中的饱和常数。累计去重权重 W=12 时约对应 63 分，W 越大增速越平缓，可抑制单 PR 刷分并保持多策略基准稳定。",
  },
  rerun_tier: {
    term: "缓存重跑层级（Tier 0/1/2）",
    description:
      "Tier 2 仅重算评分（调整权重或阈值）；Tier 1 复用 AST 快照重算规则（启停规则或调整规则参数）；Tier 0 为完整提取 Diff 与 AST 的全量分析。",
  },
};

type Props = {
  termKey: TermKey;
  label?: string;
  align?: "left" | "right";
};

export function TermHint({ termKey, label, align = "left" }: Props) {
  const [open, setOpen] = useState(false);
  const rootRef = useRef<HTMLSpanElement>(null);
  const popoverId = useId();
  const entry = TERM_GLOSSARY[termKey];

  useEffect(() => {
    if (!open) return;
    const onPointerDown = (event: MouseEvent) => {
      if (rootRef.current && !rootRef.current.contains(event.target as Node)) {
        setOpen(false);
      }
    };
    const onKeyDown = (event: KeyboardEvent) => {
      if (event.key === "Escape") setOpen(false);
    };
    document.addEventListener("mousedown", onPointerDown);
    document.addEventListener("keydown", onKeyDown);
    return () => {
      document.removeEventListener("mousedown", onPointerDown);
      document.removeEventListener("keydown", onKeyDown);
    };
  }, [open]);

  return (
    <span ref={rootRef} className="relative inline-flex items-center align-middle">
      <button
        type="button"
        onClick={(e) => {
          e.stopPropagation();
          setOpen((v) => !v);
        }}
        aria-expanded={open}
        aria-controls={popoverId}
        aria-label={`解释术语：${entry.term}`}
        title={`${entry.term}：${entry.description}`}
        className="inline-flex items-center gap-0.5 rounded px-0.5 text-[#59636e] transition hover:text-[#0969da] focus:outline-none focus:ring-2 focus:ring-[#0969da]/30"
      >
        {label && <span className="underline decoration-dotted underline-offset-2">{label}</span>}
        <CircleHelp size={13} className="shrink-0" />
      </button>

      {open && (
        <span
          id={popoverId}
          role="tooltip"
          className={`absolute top-full z-40 mt-1.5 w-64 rounded-lg border border-[#d0d7de] bg-[#1f2328] p-2.5 text-left text-[11.5px] leading-relaxed font-normal text-white shadow-lg ${
            align === "right" ? "right-0" : "left-0"
          }`}
        >
          <strong className="mb-0.5 block font-semibold text-[#79c0ff]">{entry.term}</strong>
          <span className="block text-white/90">{entry.description}</span>
        </span>
      )}
    </span>
  );
}
