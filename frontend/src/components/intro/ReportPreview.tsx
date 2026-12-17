import { ArrowUpRight, FileCode2, GitPullRequest, ShieldAlert } from "lucide-react";
import type { Evidence, Report } from "@/types/audit";
import { riskLabel, shortRepoName } from "@/lib/formatters";
import type { RuleFindingGroup } from "@/lib/evidence-groups";

type Props = {
  report: Report;
  group?: RuleFindingGroup;
  ruleName: string;
  onOpen: (evidence?: Evidence) => void;
};

export function reportLabel(report: Report) {
  return report.pr_number
    ? `${shortRepoName(report.repo)} #${report.pr_number}`
    : `${report.base_ref} → ${report.head_ref}`;
}

export function ReportPreview({ report, group, ruleName, onOpen }: Props) {
  const evidence = group?.firstEvidence;
  const file = report.files.find(item => item.path && item.path === evidence?.path);
  const line = evidence?.lines?.[0];
  // Keep each excerpt inside one hunk. Prefer the target line over a deleted line with the same number.
  const rows = file?.hunks?.find(hunk => hunk.lines?.some(row => line != null && row.new_line === line))?.lines
    ?? file?.hunks?.find(hunk => hunk.lines?.some(row => line != null && row.old_line === line))?.lines ?? [];
  const index = rows.findIndex(row => row.new_line === line);
  const start = index >= 0 ? index : rows.findIndex(row => row.old_line === line);
  const snippet = start >= 0 ? rows.slice(start, start + 4) : [];
  const indent = Math.min(...snippet.filter(row => row.text.trim()).map(row => row.text.search(/\S/)));
  const riskColor = report.risk_level === "high" ? "text-[#ff958c]" :
    report.risk_level === "medium" ? "text-[#f6ce71]" : "text-[#79dda1]";

  return (
    <article aria-label="审查报告预览" className="min-w-0 overflow-hidden rounded-2xl border border-[#2e4056] bg-[#101b2b] text-white shadow-[0_16px_38px_-18px_#20395570]">
      <div className="flex items-center gap-2 border-b border-white/10 bg-white/[.04] px-5 py-3.5">
        <GitPullRequest size={17} className="shrink-0 text-[#82caff]" />
        <strong className="truncate font-mono text-[14px]">{reportLabel(report)}</strong>
        <span className="ml-auto shrink-0 text-[12px] text-[#b7c5d7]">{report.summary.files_changed} 个文件</span>
        <span className="font-mono text-[12px] text-[#79dda1]">+{report.summary.additions}</span>
        <span className="font-mono text-[12px] text-[#ff958c]">−{report.summary.deletions}</span>
      </div>

      <div className="flex items-center gap-4 px-5 py-4 sm:gap-6">
        <div className="flex shrink-0 items-baseline gap-1">
          <strong className="text-[36px] leading-none tracking-tight tabular-nums">{report.score}</strong>
          <span className="text-[13px] text-[#a5b6ce]">/ 100</span>
        </div>
        <div className="border-l border-white/15 pl-4 sm:pl-6">
          <strong className={`text-[15px] ${riskColor}`}>{riskLabel(report.risk_level)}</strong>
          <p className="mt-0.5 text-[13px] text-[#becde0]">
            命中 {report.score_basis.matched_rule_ids.length} 条规则 · {report.findings.length} 条线索
          </p>
        </div>
      </div>

      {file && (
        <div className="border-y border-white/10 bg-[#0b1421] py-3 font-mono text-[13px]">
          <div className="mb-2 flex items-center gap-2 px-5 text-[12px] text-[#b2c5df]">
            <FileCode2 size={14} className="shrink-0" />
            <span title={file.path ?? ""} className="truncate">{file.path}</span>
          </div>
          <div className="overflow-x-auto">
            {snippet.map((row, i) => (
              <div key={i} className={`flex min-w-max items-center gap-3 border-l-2 px-4 leading-[22px] ${i === 0 ? "border-[#51c78d] bg-[#12332f]" : "border-transparent"}`}>
                <span className="min-w-6 text-right text-[#93a5bf]">{row.new_line ?? row.old_line}</span>
                <span className={row.kind === "delete" ? "text-[#ff958c]" : "text-[#79dda1]"}>
                  {row.kind === "add" ? "+" : row.kind === "delete" ? "−" : " "}
                </span>
                <code className={`whitespace-pre ${i === 0 ? "text-[#92e5b4]" : "text-[#d9e5f5]"}`}>
                  {row.text.slice(indent)}
                </code>
              </div>
            ))}
          </div>
        </div>
      )}

      <button type="button" onClick={() => onOpen(file && evidence ? evidence : undefined)}
        className="flex w-full items-center gap-2 px-5 py-4 text-left text-[13px] hover:bg-white/5 focus-visible:outline-offset-[-3px]">
        {group && <ShieldAlert size={16} className={`shrink-0 ${riskColor}`} />}
        <span className="truncate">{group ? ruleName : "未发现风险线索，请核对分析范围"}</span>
        <span className="ml-auto inline-flex shrink-0 items-center gap-1 text-[#88caff]">
          {file ? "定位代码" : "查看报告"} <ArrowUpRight size={15} />
        </span>
      </button>
    </article>
  );
}
