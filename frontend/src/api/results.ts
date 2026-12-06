import { request } from './client';

// Client for the expert review surface (013). Every number comes from a stored engine
// row; this module never computes or rounds a result.
export { ApiError } from './client';

const API_BASE = '/api/reporting';

export interface ReviewQc {
  id?: number;
  status: string | null;
  label: string;
  qc_kind?: string | null;
  qc_kind_label?: string;
  qc_type?: string;
  rule?: number | null;
  observed?: string | null;
  reference?: string | null;
  criterion?: string | null;
  value?: string | null;
  unit?: string;
  note?: string;
}

export interface ReviewConversion {
  conversion: string;
  conversion_label: string;
  status: string;
  status_label: string;
  rule: number | null;
  rule_set_code: string;
  rule_version: number | null;
  input_value: string | null;
  factor: string | null;
  output_value: string | null;
  reason: string;
}

export interface ReviewTraceStep {
  step_no: number;
  label: string;
  input_value: string | null;
  output_value: string | null;
  detail: Record<string, unknown>;
}

export interface ReviewVersion {
  version_no: number | null;
  status: string | null;
  status_label: string;
  reason: string;
  approved_at: string | null;
}

export interface ReviewRetest {
  required: boolean;
  plan: string;
  available: boolean;
}

export interface ReviewMethod {
  id: number;
  method_code: string;
  version_number: number;
  execution_mode: string;
}

export interface ReviewSource {
  file: number;
  file_name: string;
  sha256: string;
  sheet: string;
  row: number;
  cell: string;
  active_header: string;
  unit: string;
  wavelength: string | null;
}

export interface RunResultRow {
  id: number;
  sample_id: string;
  row_kind: string;
  element: string;
  wavelength: string | null;
  raw_text: string;
  value_state: string;
  raw_value: string | null;
  proposed_value: string | null;
  official_value: string | null;
  unit: string;
  execution_mode: string;
  execution_mode_label: string;
  status: string;
  status_label: string;
  note: string;
  qc: ReviewQc;
  conversions: ReviewConversion[];
  trace: ReviewTraceStep[];
  review: ReviewVersion;
  needs_review: boolean;
  pending_approval: boolean;
  retest: ReviewRetest;
  method: ReviewMethod;
  source: ReviewSource;
}

export interface RunSummary {
  id: number;
  instrument: number;
  instrument_name: string;
  test_type: string;
  run_at: string;
  status: string;
  method_version: number | null;
  file_count: number;
}

export interface RunResultsPayload {
  run: RunSummary;
  count: number;
  filtered_count: number;
  open_count: number;
  pagination: {
    page: number;
    page_size: number;
    total_pages: number;
    has_next: boolean;
    has_previous: boolean;
  };
  results: RunResultRow[];
}

export interface RunEntry {
  id: number;
  instrument: number;
  test_type: number;
  method_version: number | null;
  method_number: number | null;
  run_at: string;
  status: string;
  files: number;
}

export interface RunListPayload {
  count: number;
  runs: RunEntry[];
}

export interface ChangeResultBody {
  value?: string;
  unit?: string;
  reason: string;
  expected_version_no?: number | null;
}

export interface ChangeResultResponse {
  version_no: number;
  status: string;
  status_label: string;
  official_value: string | null;
}

export interface BulkApproveSkipped {
  id: number;
  code: string;
  detail: string;
}

export interface BulkApprovePayload {
  approved: { id: number; version_no: number }[];
  skipped: BulkApproveSkipped[];
  approved_count: number;
  skipped_count: number;
}

export function fetchRuns(): Promise<RunListPayload> {
  return request<RunListPayload>('/api/lab/runs/');
}

export function fetchRunResults(
  runId: number,
  options: { filter?: 'all' | 'needs_review'; page?: number; pageSize?: number; element?: string; sample?: string } = {},
): Promise<RunResultsPayload> {
  const query = new URLSearchParams();
  if (options.filter === 'needs_review') {
    query.set('filter', 'needs_review');
  }
  if (options.page && options.page > 1) {
    query.set('page', String(options.page));
  }
  if (options.pageSize) {
    query.set('page_size', String(options.pageSize));
  }
  if (options.element) {
    query.set('element', options.element);
  }
  if (options.sample) {
    query.set('sample', options.sample);
  }
  const suffix = query.toString();
  return request<RunResultsPayload>(
    `${API_BASE}/runs/${runId}/results/${suffix ? `?${suffix}` : ''}`,
  );
}

export function changeResultVersion(
  resultId: number,
  body: ChangeResultBody,
): Promise<ChangeResultResponse> {
  return request<ChangeResultResponse>(`${API_BASE}/results/${resultId}/review/`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(body),
  });
}

export function approveResultVersion(
  resultId: number,
  versionNo: number,
): Promise<{ version_no: number; status: string }> {
  return request<{ version_no: number; status: string }>(
    `${API_BASE}/results/${resultId}/versions/${versionNo}/approve/`,
    { method: 'POST' },
  );
}

export function bulkApprove(
  ids: number[],
  expected: Record<number, number | null>,
): Promise<BulkApprovePayload> {
  const body: Record<string, unknown> = { ids, confirm: true };
  const locked: Record<string, number> = {};
  for (const [key, value] of Object.entries(expected)) {
    if (value !== null && value !== undefined) {
      locked[key] = value;
    }
  }
  if (Object.keys(locked).length > 0) {
    body.expected = locked;
  }
  return request<BulkApprovePayload>(`${API_BASE}/results/bulk-approve/`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(body),
  });
}
