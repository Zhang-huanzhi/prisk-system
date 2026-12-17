"use client";

import { useLayoutEffect, useRef } from "react";
import { ArrowUpRight, X } from "lucide-react";
import { RuleDetailContent, type DetailProps } from "./RuleDetailContent";

export function RuleDetailDrawer({ onClose, onBrowse, ...detail }: DetailProps & {
  onClose: () => void;
  onBrowse: () => void;
}) {
  const ref = useRef<HTMLDialogElement>(null);
  useLayoutEffect(() => {
    const dialog = ref.current!;
    dialog.showModal();
    return () => dialog.close();
  }, []);

  return (
    <dialog ref={ref} aria-label="规则卡片" onCancel={onClose}
      onClick={event => { if (event.target === event.currentTarget) onClose(); }}
      className="fixed inset-y-0 right-0 left-auto m-0 h-dvh max-h-none w-full max-w-[500px] bg-white text-[#1f2328] shadow-xl backdrop:bg-[#1f2328]/40">
      <div className="flex h-full flex-col">
        <header className="flex items-center justify-between border-b border-[#d0d7de] bg-[#f6f8fa] px-5 py-3">
          <button onClick={onBrowse} className="flex items-center gap-1 text-sm font-semibold text-[#0969da] hover:underline">
            在知识库中查看 <ArrowUpRight size={16} />
          </button>
          <button onClick={onClose} className="primer-icon-btn" aria-label="关闭规则卡片"><X size={16} /></button>
        </header>
        <div className="min-h-0 flex-1 overflow-y-auto p-5">
          <RuleDetailContent {...detail} compact />
        </div>
      </div>
    </dialog>
  );
}
