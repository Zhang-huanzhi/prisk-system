import type {
  AuditConfig,
  PresetItem,
  Project,
  Report,
  RuleCatalogItem,
  SampleDataset,
} from "@/types/audit";

const API_V1_BASE = "/api/v1";

async function parseError(response: Response, fallback: string): Promise<string> {
  try {
    const payload = await response.json();
    if (typeof payload?.error === "string") return payload.error;
    if (typeof payload?.error?.message === "string") return payload.error.message;
    if (typeof payload?.detail === "string") return payload.detail;
    if (typeof payload?.detail?.message === "string") return payload.detail.message;
  } catch {
    // ignore json parse failure
  }
  return fallback;
}

export async function fetchPresets(): Promise<{ default_preset: string; presets: PresetItem[] }> {
  const res = await fetch(`${API_V1_BASE}/config/presets`);
  if (!res.ok) throw new Error(await parseError(res, "无法加载评分预设"));
  return res.json();
}

export async function fetchRuleCatalog(): Promise<{
  count: number;
  domains: Record<string, string>;
  rules: RuleCatalogItem[];
}> {
  const res = await fetch(`${API_V1_BASE}/rules/catalog`);
  if (!res.ok) throw new Error(await parseError(res, "无法加载规则目录"));
  return res.json();
}

export async function fetchSamples(preset?: string): Promise<SampleDataset> {
  const url = preset
    ? `${API_V1_BASE}/samples?preset=${encodeURIComponent(preset)}`
    : `${API_V1_BASE}/samples`;
  const res = await fetch(url);
  if (!res.ok) throw new Error(await parseError(res, "无法加载冻结 NetBox 样本"));
  return res.json();
}

export async function fetchSampleReport(prNumber: number, preset?: string): Promise<Report> {
  const url = preset
    ? `${API_V1_BASE}/samples/${prNumber}?preset=${encodeURIComponent(preset)}`
    : `${API_V1_BASE}/samples/${prNumber}`;
  const res = await fetch(url);
  if (!res.ok) throw new Error(await parseError(res, `无法载入 PR #${prNumber}`));
  return res.json();
}

export async function analyzeSample(prNumber: number, config: AuditConfig): Promise<Report> {
  const res = await fetch(`${API_V1_BASE}/samples/${prNumber}/analyze`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ config }),
  });
  if (!res.ok) throw new Error(await parseError(res, "样本重算失败"));
  return res.json();
}

export async function loadProjectApi(path: string): Promise<Project> {
  const res = await fetch(`${API_V1_BASE}/projects/load`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ path }),
  });
  if (!res.ok) throw new Error(await parseError(res, "项目加载失败"));
  const data = await res.json();
  return data.project as Project;
}

export async function refreshBranchesApi(projectId: string): Promise<Project> {
  const res = await fetch(`${API_V1_BASE}/projects/${encodeURIComponent(projectId)}/branches`);
  if (!res.ok) throw new Error(await parseError(res, "刷新分支列表失败"));
  const data = await res.json();
  return data.project as Project;
}

export async function analyzeBranchApi(params: {
  project_id: string;
  base_ref: string;
  head_ref: string;
  config?: AuditConfig;
  refresh?: boolean;
}): Promise<Report> {
  const res = await fetch(`${API_V1_BASE}/analysis/branches`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(params),
  });
  if (!res.ok) throw new Error(await parseError(res, "分支分析失败"));
  return res.json();
}

export async function exportReportApi(format: "md" | "json", report: Report): Promise<string> {
  const res = await fetch(`${API_V1_BASE}/reports/export`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ format, report }),
  });
  if (!res.ok) throw new Error(await parseError(res, "报告导出失败"));
  return res.text();
}
