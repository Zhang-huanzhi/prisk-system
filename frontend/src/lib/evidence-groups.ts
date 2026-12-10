import type { Evidence, Finding, Report, RuleCatalogItem } from "@/types/audit";

export type EvidenceEntry = {
  finding: Finding;
  findingIndex: number;
  evidence: Evidence;
  evidenceIndex: number;
  resolvedPath: string;
  firstLine: number | null;
};

export type FileEvidenceGroup = {
  path: string;
  entries: EvidenceEntry[];
  firstLine: number | null;
  lastLine: number | null;
};

export type RuleFindingGroup = {
  ruleId: string;
  severity: string;
  gatekeeper: boolean;
  message: string;
  suggestedAction: string;
  totalFindings: number;
  totalEvidence: number;
  fileCount: number;
  files: FileEvidenceGroup[];
  firstEvidence: Evidence | null;
};

export type MatchedEvidencePair = {
  finding: Finding;
  evidence: Evidence;
};

export type InlineRuleGroup = {
  ruleId: string;
  finding: Finding;
  items: MatchedEvidencePair[];
};

export type FileRuleSummaryChip = {
  ruleId: string;
  severity: string;
  count: number;
  gatekeeper: boolean;
};

function severityRank(severity: string): number {
  const norm = severity.toLowerCase();
  if (norm === "critical") return 4;
  if (norm === "high") return 3;
  if (norm === "medium") return 2;
  if (norm === "low") return 1;
  return 0;
}

export function resolveEvidencePath(report: Report, rawPath?: string | null): string {
  if (!rawPath) return "本次变更";
  const matched = report.files.find(
    (file) => file.path === rawPath || file.new_path === rawPath || file.old_path === rawPath,
  );
  return matched?.path ?? rawPath;
}

function buildFileGroups(entries: EvidenceEntry[]): FileEvidenceGroup[] {
  const byFile = new Map<string, EvidenceEntry[]>();
  for (const entry of entries) {
    const bucket = byFile.get(entry.resolvedPath) ?? [];
    bucket.push(entry);
    byFile.set(entry.resolvedPath, bucket);
  }

  return Array.from(byFile.entries())
    .map(([path, list]) => {
      const sorted = [...list].sort((a, b) => {
        if (a.firstLine === null && b.firstLine === null) return a.findingIndex - b.findingIndex;
        if (a.firstLine === null) return 1;
        if (b.firstLine === null) return -1;
        return a.firstLine - b.firstLine;
      });
      const numericLines = sorted
        .flatMap((item) => item.evidence.lines ?? [])
        .filter((line): line is number => typeof line === "number");
      return {
        path,
        entries: sorted,
        firstLine: numericLines.length > 0 ? Math.min(...numericLines) : null,
        lastLine: numericLines.length > 0 ? Math.max(...numericLines) : null,
      };
    })
    .sort((a, b) => b.entries.length - a.entries.length || a.path.localeCompare(b.path));
}

/**
 * Group repeated findings of the same rule into a two-level Rule -> File -> Evidence hierarchy.
 * Keeps Gatekeeper and high-severity rules surfaced at the top while preventing single noisy
 * rules from flooding Overview, Sidebar, and Rules views on large PRs.
 */
export function groupFindingsByRuleAndFile(
  report: Report,
  catalogMap?: Map<string, RuleCatalogItem>,
): RuleFindingGroup[] {
  type Bucket = {
    ruleId: string;
    severity: string;
    gatekeeper: boolean;
    message: string;
    suggestedAction: string;
    firstOrder: number;
    findingIndices: Set<number>;
    entries: EvidenceEntry[];
  };

  const map = new Map<string, Bucket>();

  report.findings.forEach((finding, findingIndex) => {
    const meta = catalogMap?.get(finding.rule_id);
    let bucket = map.get(finding.rule_id);
    if (!bucket) {
      bucket = {
        ruleId: finding.rule_id,
        severity: finding.severity,
        gatekeeper: Boolean(meta?.gatekeeper),
        message: finding.message,
        suggestedAction: finding.suggested_action,
        firstOrder: findingIndex,
        findingIndices: new Set<number>(),
        entries: [],
      };
      map.set(finding.rule_id, bucket);
    } else if (severityRank(finding.severity) > severityRank(bucket.severity)) {
      bucket.severity = finding.severity;
    }

    bucket.findingIndices.add(findingIndex);
    (finding.evidence ?? []).forEach((ev, evidenceIndex) => {
      const resolvedPath = resolveEvidencePath(report, ev.path);
      const lines = ev.lines ?? [];
      bucket.entries.push({
        finding,
        findingIndex,
        evidence: { ...ev, path: resolvedPath },
        evidenceIndex,
        resolvedPath,
        firstLine: typeof lines[0] === "number" ? lines[0] : null,
      });
    });
  });

  return Array.from(map.values())
    .map((bucket) => {
      const files = buildFileGroups(bucket.entries);
      return {
        ruleId: bucket.ruleId,
        severity: bucket.severity,
        gatekeeper: bucket.gatekeeper,
        message: bucket.message,
        suggestedAction: bucket.suggestedAction,
        totalFindings: bucket.findingIndices.size,
        totalEvidence: bucket.entries.length,
        fileCount: files.length,
        files,
        firstEvidence: files[0]?.entries[0]?.evidence ?? null,
        _order: bucket.firstOrder,
      };
    })
    .sort((a, b) => {
      if (a.gatekeeper !== b.gatekeeper) return a.gatekeeper ? -1 : 1;
      const sevDiff = severityRank(b.severity) - severityRank(a.severity);
      if (sevDiff !== 0) return sevDiff;
      const evDiff = b.totalEvidence - a.totalEvidence;
      if (evDiff !== 0) return evDiff;
      return a._order - b._order;
    })
    .map((item) => ({
      ruleId: item.ruleId,
      severity: item.severity,
      gatekeeper: item.gatekeeper,
      message: item.message,
      suggestedAction: item.suggestedAction,
      totalFindings: item.totalFindings,
      totalEvidence: item.totalEvidence,
      fileCount: item.fileCount,
      files: item.files,
      firstEvidence: item.firstEvidence,
    }));
}

/**
 * Group all evidence entries for a single rule by file (used in RuleDetailDrawer).
 */
export function groupEvidenceForRule(report: Report, ruleId: string): FileEvidenceGroup[] {
  const entries: EvidenceEntry[] = [];
  report.findings.forEach((finding, findingIndex) => {
    if (finding.rule_id !== ruleId) return;
    (finding.evidence ?? []).forEach((ev, evidenceIndex) => {
      const resolvedPath = resolveEvidencePath(report, ev.path);
      const lines = ev.lines ?? [];
      entries.push({
        finding,
        findingIndex,
        evidence: { ...ev, path: resolvedPath },
        evidenceIndex,
        resolvedPath,
        firstLine: typeof lines[0] === "number" ? lines[0] : null,
      });
    });
  });
  return buildFileGroups(entries);
}

/**
 * Group repeated hits of the same rule on the same diff line or file-level banner
 * into compact collapsible inline cards.
 */
export function groupInlineEvidencePairs(pairs: MatchedEvidencePair[]): InlineRuleGroup[] {
  const map = new Map<string, InlineRuleGroup>();
  for (const pair of pairs) {
    const existing = map.get(pair.finding.rule_id);
    if (existing) {
      existing.items.push(pair);
    } else {
      map.set(pair.finding.rule_id, {
        ruleId: pair.finding.rule_id,
        finding: pair.finding,
        items: [pair],
      });
    }
  }
  return Array.from(map.values());
}

/**
 * Summarize all findings attached to one file into rule chips for the DiffFileCard top strip.
 */
export function summarizeFileFindingsByRule(
  pairs: MatchedEvidencePair[],
  catalogMap?: Map<string, RuleCatalogItem>,
): FileRuleSummaryChip[] {
  const map = new Map<string, FileRuleSummaryChip>();
  for (const pair of pairs) {
    const id = pair.finding.rule_id;
    const existing = map.get(id);
    if (existing) {
      existing.count += 1;
    } else {
      map.set(id, {
        ruleId: id,
        severity: pair.finding.severity,
        count: 1,
        gatekeeper: Boolean(catalogMap?.get(id)?.gatekeeper),
      });
    }
  }
  return Array.from(map.values()).sort((a, b) => {
    if (a.gatekeeper !== b.gatekeeper) return a.gatekeeper ? -1 : 1;
    return b.count - a.count || severityRank(b.severity) - severityRank(a.severity);
  });
}
