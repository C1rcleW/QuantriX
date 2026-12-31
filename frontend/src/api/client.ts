/** API client for Quantrix backend.

  All calls go to the local backend (proxied by Vite in dev,
  or served by the Electron main process in production).
*/

const BASE = "/api";

function validationItemText(item: unknown): string | null {
  if (typeof item === "string") return item;
  if (item !== null && typeof item === "object" && "msg" in item) {
    const msg = item.msg;
    return typeof msg === "string" ? msg : null;
  }
  return null;
}

async function raiseForStatus(res: Response, fallback: string): Promise<never> {
  let detail = fallback;
  try {
    const body = await res.json();
    if (typeof body.detail === "string") {
      detail = body.detail;
    } else if (Array.isArray(body.detail)) {
      const parts: string[] = [];
      for (const item of body.detail) {
        const text = validationItemText(item);
        if (text) parts.push(text);
      }
      if (parts.length > 0) detail = parts.join("; ");
    }
  } catch { /* use fallback */ }
  throw new Error(detail);
}

function isAbortError(error: unknown): boolean {
  return error instanceof DOMException && error.name === "AbortError";
}

export { isAbortError };

export interface VariableSummary {
  name: string;
  label: string;
  display_name: string;
  variable_type: "continuous" | "ordinal" | "nominal" | "string";
  n_valid: number;
  missing_count: number;
  missing_percentage: number;
  n_unique: number | null;
}

export interface ImportResponse {
  dataset_id: string;
  name: string;
  source_format: string;
  n_rows: number;
  n_columns: number;
  variables: VariableSummary[];
}

export interface VariableDetail extends VariableSummary {
  measure_level: string;
  missing_pattern: string;
  is_complete: boolean;
  is_categorical: boolean;
  is_continuous: boolean;
  value_labels: { value: number | string; label: string }[];
  has_more_labels: boolean;
  stats: {
    min: number | null;
    max: number | null;
    mean: number | null;
    std_dev: number | null;
  } | null;
}

export interface DatasetSummary {
  dataset_id: string;
  name: string;
  source_format: string;
  n_rows: number;
  n_columns: number;
  variable_count: number;
}

export interface TableResponse {
  dataset_id: string;
  total_rows: number;
  offset: number;
  limit: number;
  columns: string[];
  rows: (string | null)[][];
}

/** Chart payload produced by the backend (see quantrix/viz/charts.py). */
export interface ChartSpec {
  chart_type: "histogram" | "bar" | "grouped_bar" | "scatter" | "scatter_with_line" | "box";
  title: string;
  x_label: string;
  y_label?: string;
  data?: Record<string, unknown>[] | string[];
  density?: { x: number; density: number }[];
  line?: { x: number; y: number }[];
  ci_upper?: number[];
  ci_lower?: number[];
  series?: { name: string; data: number[] }[];
  categories?: string[];
}

/** Upload a file and get the parsed dataset. */
export async function importFile(
  file: File,
  signal?: AbortSignal
): Promise<ImportResponse> {
  const form = new FormData();
  form.append("file", file);

  const res = await fetch(`${BASE}/data/import`, {
    method: "POST",
    body: form,
    signal,
  });

  if (!res.ok) await raiseForStatus(res, "Import failed");

  return res.json();
}

/** Get dataset summary. */
export async function getDataset(
  datasetId: string
): Promise<DatasetSummary> {
  const res = await fetch(`${BASE}/data/${datasetId}`);
  if (!res.ok) await raiseForStatus(res, "Dataset not found");
  return res.json();
}

/** Get all variables for a dataset. */
export async function getVariables(
  datasetId: string
): Promise<{ dataset_id: string; variables: VariableDetail[] }> {
  const res = await fetch(`${BASE}/data/${datasetId}/variables`);
  if (!res.ok) await raiseForStatus(res, "Variables not found");
  return res.json();
}

/** Get paginated data table. */
export async function getTable(
  datasetId: string,
  offset = 0,
  limit = 100
): Promise<TableResponse> {
  const res = await fetch(
    `${BASE}/data/${datasetId}/table?offset=${offset}&limit=${limit}`
  );
  if (!res.ok) await raiseForStatus(res, "Table not found");
  return res.json();
}

// ── Analysis endpoints ────────────────────────────

export interface PlanRecommendation {
  rank: number;
  method_name: string;
  display_name?: string;
  method_family: string;
  confidence: number;
  rationale: string;
  assumptions: string[];
  alternative_methods: string[];
  matched_variables: { dependent: string | null; independents: string[] };
}

export interface AnalysisPlan {
  question: string;
  question_type: string;
  design: string;
  recommendations: PlanRecommendation[];
  notes?: string[];
}

export interface SafetyReport {
  method_name: string;
  is_clean: boolean;
  has_errors: boolean;
  has_warnings: boolean;
  errors: { rule: string; severity: string; message: string; suggestion: string }[];
  warnings: { rule: string; severity: string; message: string; suggestion: string }[];
  info: { rule: string; severity?: string; message: string }[];
}

export interface Interpretation {
  method_name: string;
  summary: string;
  detailed: string;
  key_findings: string[];
  limitations: string[];
}

export interface TableData {
  title?: string;
  columns?: string[];
  rows?: unknown[][];
  notes?: string;
}

export interface AnalysisExecutionResult {
  method_name?: string;
  method_family?: string;
  n_samples?: number;
  statistics?: Record<string, unknown>;
  effect_sizes?: Record<string, unknown>;
  tables?: TableData[];
  dv_label?: string;
  iv_label?: string;
  group_labels?: string[];
  sig_text?: string;
  effect_size_text?: string;
  errors?: string[];
  misc?: Record<string, unknown>;
  charts?: ChartSpec[];
  safety_report?: SafetyReport;
}

export interface ReportResult {
  title: string;
  format: string;
  markdown: string;
  html: string;
  section_count: number;
}

export interface ReportRequestInput {
  title?: string;
  dataset_id: string;
  method_name: string;
  dependent: string | null;
  independents: string[];
  format?: "apa";
}

/** Get analysis plan from a research question. */
export async function getAnalysisPlan(
  datasetId: string,
  question: string,
  signal?: AbortSignal
): Promise<AnalysisPlan> {
  const res = await fetch(`${BASE}/analysis/plan`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ dataset_id: datasetId, question }),
    signal,
  });
  if (!res.ok) await raiseForStatus(res, "Plan failed");
  return res.json();
}

/** Get analysis plan from explicit goal + variable selections. */
export async function getAnalysisPlanStructured(
  datasetId: string,
  goal: string,
  dependent: string | null,
  independents: string[],
  signal?: AbortSignal
): Promise<AnalysisPlan> {
  const res = await fetch(`${BASE}/analysis/plan-structured`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ dataset_id: datasetId, goal, dependent, independents }),
    signal,
  });
  if (!res.ok) await raiseForStatus(res, "Plan failed");
  return res.json();
}

/** Run safety check for a method + variables. */
export async function runSafetyCheck(
  datasetId: string,
  methodName: string,
  dependent: string | null,
  independents: string[],
  signal?: AbortSignal
): Promise<SafetyReport> {
  const res = await fetch(`${BASE}/safety/check`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({
      dataset_id: datasetId,
      method_name: methodName,
      dependent,
      independents,
    }),
    signal,
  });
  if (!res.ok) await raiseForStatus(res, "Safety check failed");
  return res.json();
}

/** Get natural-language interpretation of results. */
export async function getInterpretation(
  methodName: string,
  statistics: Record<string, unknown>,
  safetyWarnings?: { severity: string; message: string; suggestion?: string }[],
  signal?: AbortSignal
): Promise<Interpretation> {
  const res = await fetch(`${BASE}/chat/interpret`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({
      method_name: methodName,
      statistics,
      safety_warnings: safetyWarnings,
    }),
    signal,
  });
  if (!res.ok) await raiseForStatus(res, "Interpretation failed");
  return res.json();
}

/** Generate a report server-side from the dataset + executed method. */
export async function generateReport(
  payload: ReportRequestInput,
  signal?: AbortSignal
): Promise<ReportResult> {
  const res = await fetch(`${BASE}/report/generate`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
    signal,
  });
  if (!res.ok) await raiseForStatus(res, "Report generation failed");
  return res.json();
}

/** Execute a statistical analysis and get real results. */
export async function executeAnalysis(
  datasetId: string,
  methodName: string,
  dependent: string | null,
  independents: string[],
  signal?: AbortSignal
): Promise<AnalysisExecutionResult> {
  const res = await fetch(`${BASE}/analysis/execute`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ dataset_id: datasetId, method_name: methodName, dependent, independents }),
    signal,
  });
  if (!res.ok) {
    await raiseForStatus(res, "Analysis execution failed");
  }
  const data = (await res.json()) as AnalysisExecutionResult;
  if (data.errors?.length) throw new Error(data.errors.join("; "));
  return data;
}
