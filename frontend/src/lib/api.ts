import type {
  ApiErrorResponse,
  AuditConfig,
  AuditConfigRequest,
  BranchAnalysisRequest,
  BranchReport,
  PresetsResponse,
  Project,
  ProjectBranchesResponse,
  ProjectLoadRequest,
  ProjectLoadResponse,
  Report,
  ReportExportRequest,
  RuleCatalogResponse,
  RuleDetailResponse,
  SampleAnalyzeRequest,
  SampleDataset,
  SampleReport,
} from "@/types/audit";

const API_V1_BASE = "/api/v1";

function isFullAuditConfig(config: AuditConfig | AuditConfigRequest): config is AuditConfig {
  return (
    Array.isArray(config.enabled_rules) &&
    config.rule_weights != null &&
    config.thresholds != null
  );
}

function toAuditConfigRequest(config: AuditConfig | AuditConfigRequest): AuditConfigRequest {
  if (!isFullAuditConfig(config)) {
    return config;
  }
  const rawThresholds: Record<string, Record<string, unknown>> = {};
  const srcThresholds = config.rule_thresholds ?? {};
  for (const [key, val] of Object.entries(srcThresholds)) {
    if (val && typeof val === "object") {
      rawThresholds[key] = val as Record<string, unknown>;
    }
  }
  const payload: AuditConfigRequest = {
    preset: config.preset ?? null,
    enabled_rules: config.enabled_rules,
    rule_weights: config.rule_weights,
    thresholds: config.thresholds,
    rule_thresholds: rawThresholds,
  };
  if (config.packsOverride != null) {
    payload.packs = config.packsOverride;
  }
  return payload;
}

async function parseError(response: Response, fallback: string): Promise<string> {
  try {
    const payload = (await response.json()) as Partial<ApiErrorResponse> & {
      detail?: string | { message?: string };
    };
    if (typeof payload?.error?.message === "string" && payload.error.message.trim()) {
      const details = payload.error.details ?? [];
      if (details.length > 0 && details[0]?.message && details[0].message !== payload.error.message) {
        const loc = details[0].loc ? `${details[0].loc}: ` : "";
        return `${payload.error.message}（${loc}${details[0].message}）`;
      }
      return payload.error.message;
    }
    if (typeof payload?.detail === "string") return payload.detail;
    if (typeof payload?.detail?.message === "string") return payload.detail.message;
  } catch {
    // ignore json parse failure
  }
  return fallback;
}

export async function fetchPresets(): Promise<PresetsResponse> {
  const res = await fetch(`${API_V1_BASE}/config/presets`);
  if (!res.ok) throw new Error(await parseError(res, "无法加载评分预设"));
  return (await res.json()) as PresetsResponse;
}

export async function fetchRuleCatalog(): Promise<RuleCatalogResponse> {
  const res = await fetch(`${API_V1_BASE}/rules/catalog`);
  if (!res.ok) throw new Error(await parseError(res, "无法加载规则目录"));
  return (await res.json()) as RuleCatalogResponse;
}

export async function fetchRuleDetail(ruleId: string): Promise<RuleDetailResponse> {
  const res = await fetch(`${API_V1_BASE}/rules/${encodeURIComponent(ruleId)}`);
  if (!res.ok) throw new Error(await parseError(res, `无法加载规则详情：${ruleId}`));
  return (await res.json()) as RuleDetailResponse;
}

export async function fetchSamples(preset?: string): Promise<SampleDataset> {
  const url = preset
    ? `${API_V1_BASE}/samples?preset=${encodeURIComponent(preset)}`
    : `${API_V1_BASE}/samples`;
  const res = await fetch(url);
  if (!res.ok) throw new Error(await parseError(res, "无法加载冻结 NetBox 样本"));
  return (await res.json()) as SampleDataset;
}

export async function fetchSampleReport(prNumber: number, preset?: string): Promise<SampleReport> {
  const url = preset
    ? `${API_V1_BASE}/samples/${prNumber}?preset=${encodeURIComponent(preset)}`
    : `${API_V1_BASE}/samples/${prNumber}`;
  const res = await fetch(url);
  if (!res.ok) throw new Error(await parseError(res, `无法载入 PR #${prNumber}`));
  return (await res.json()) as SampleReport;
}

export async function analyzeSample(
  prNumber: number,
  config: AuditConfig | AuditConfigRequest,
): Promise<SampleReport> {
  const body: SampleAnalyzeRequest = { config: toAuditConfigRequest(config) };
  const res = await fetch(`${API_V1_BASE}/samples/${prNumber}/analyze`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body),
  });
  if (!res.ok) throw new Error(await parseError(res, "样本重算失败"));
  return (await res.json()) as SampleReport;
}

export async function loadProjectApi(path: string): Promise<Project> {
  const body: ProjectLoadRequest = { path };
  const res = await fetch(`${API_V1_BASE}/projects/load`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body),
  });
  if (!res.ok) throw new Error(await parseError(res, "项目加载失败"));
  const data = (await res.json()) as ProjectLoadResponse;
  return data.project;
}

export async function refreshBranchesApi(projectId: string): Promise<Project> {
  const res = await fetch(`${API_V1_BASE}/projects/${encodeURIComponent(projectId)}/branches`);
  if (!res.ok) throw new Error(await parseError(res, "刷新分支列表失败"));
  const data = (await res.json()) as ProjectBranchesResponse;
  return data.project;
}

export async function analyzeBranchApi(params: {
  project_id: string;
  base_ref: string;
  head_ref: string;
  config?: AuditConfig | AuditConfigRequest;
  refresh?: boolean;
}): Promise<BranchReport> {
  const body: BranchAnalysisRequest = {
    project_id: params.project_id,
    base_ref: params.base_ref,
    head_ref: params.head_ref,
    config: params.config ? toAuditConfigRequest(params.config) : null,
    refresh: Boolean(params.refresh),
  };
  const res = await fetch(`${API_V1_BASE}/analysis/branches`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body),
  });
  if (!res.ok) throw new Error(await parseError(res, "分支分析失败"));
  return (await res.json()) as BranchReport;
}

export async function exportReportApi(format: "md" | "json", report: Report): Promise<string> {
  const body: ReportExportRequest = {
    format,
    report: report as Record<string, unknown>,
  };
  const res = await fetch(`${API_V1_BASE}/reports/export`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body),
  });
  if (!res.ok) throw new Error(await parseError(res, "报告导出失败"));
  return res.text();
}
