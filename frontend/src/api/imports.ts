const API_BASE = '/api/imports';

export type ValueState =
  | 'numeric'
  | 'zero'
  | 'negative'
  | 'text'
  | 'empty'
  | 'less_than'
  | 'greater_than'
  | 'parse_error';

export interface PreviewValue {
  element: string;
  wavelength_nm: string | null;
  unit: string;
  active_header: string;
  raw_text: string;
  numeric_value: string | null;
  value_state: ValueState;
  source_cell: string;
}

export interface PreviewReading {
  id: number;
  sheet: string;
  row_number: number;
  raw_sample_id: string;
  read_at_text: string;
  kind: string;
  device_fields: Record<string, string>;
  values: PreviewValue[];
}

export interface PreviewIssue {
  severity: 'info' | 'warning' | 'error';
  code: string;
  sheet: string;
  cell: string;
  message: string;
}

export interface PreviewPagination {
  page: number;
  page_size: number;
  total_readings: number;
  total_pages: number;
  has_next: boolean;
  has_previous: boolean;
}

export interface SheetSummary {
  name: string;
  present: boolean;
  status: 'populated' | 'empty' | 'missing';
  row_count: number;
}

export interface PreviewPayload {
  id: number;
  original_filename: string;
  sha256: string;
  parse_status: string;
  parser_version: string;
  notice: string;
  reading_count: number;
  value_count: number;
  value_state_counts: Record<string, number>;
  element_counts: Record<string, number>;
  sheets: SheetSummary[];
  pagination: PreviewPagination;
  issues: PreviewIssue[];
  readings: PreviewReading[];
}

export interface UploadResult {
  id: number;
  original_filename: string;
  sha256: string;
  parse_status: string;
  parser_version: string;
  duplicate_of: number | null;
  sheets: SheetSummary[];
  reading_count: number;
  value_count: number;
  issue_count: number;
}

export interface FileListEntry {
  id: number;
  original_filename: string;
  sha256: string;
  parse_status: string;
  parse_status_label: string;
  parser_version: string;
  uploaded_at: string;
  reading_count: number;
  value_count: number;
  issue_count: number;
  sheets: SheetSummary[];
}

export interface FileListPayload {
  count: number;
  limit: number;
  files: FileListEntry[];
}

export interface StatusTransition {
  at: string;
  actor: string | null;
  from_status: string;
  from_label: string;
  to_status: string;
  to_label: string;
  reason: string;
}

export interface StatusHistoryPayload {
  id: number;
  original_filename: string;
  parse_status: string;
  parse_status_label: string;
  uploaded_at: string;
  transitions: StatusTransition[];
}

export interface IdentifierMapping {
  id: number;
  status: 'draft' | 'approved';
  sample_code: string;
  reason: string;
  approved_at: string | null;
}

export interface IdentifierEntry {
  raw_text: string;
  reading_count: number;
  sheets: string[];
  mapping: IdentifierMapping | null;
  conflict_sample_codes: string[];
}

export interface IdentifiersPayload {
  id: number;
  parse_status: string;
  ready_for_qc: boolean;
  identifier_count: number;
  unmapped_count: number;
  /** Raw texts still without an approved mapping (the server lists them by value). */
  unmapped: string[];
  identifiers: IdentifierEntry[];
}

export class ApiError extends Error {
  readonly status: number;
  readonly code: string;
  readonly payload: Record<string, unknown>;

  constructor(status: number, code: string, message: string, payload: Record<string, unknown>) {
    super(message);
    this.name = 'ApiError';
    this.status = status;
    this.code = code;
    this.payload = payload;
  }
}

function readCookie(name: string): string {
  const prefix = `${name}=`;
  const row = document.cookie.split('; ').find((item) => item.startsWith(prefix));
  return row ? row.slice(prefix.length) : '';
}

async function parseBody(response: Response): Promise<Record<string, unknown>> {
  const text = await response.text();
  if (!text) {
    return {};
  }
  try {
    const parsed: unknown = JSON.parse(text);
    return parsed && typeof parsed === 'object' ? (parsed as Record<string, unknown>) : {};
  } catch {
    return {};
  }
}

async function request<T>(url: string, init: RequestInit = {}): Promise<T> {
  const headers = new Headers(init.headers);
  headers.set('Accept', 'application/json');
  if (init.method && init.method !== 'GET') {
    headers.set('X-CSRFToken', readCookie('csrftoken'));
  }

  let response: Response;
  try {
    response = await fetch(url, { credentials: 'include', ...init, headers });
  } catch {
    // A missing network or a stopped backend is reported as a clear Persian message; no
    // sample data is substituted for it.
    throw new ApiError(0, 'network_error', 'ارتباط با سرور برقرار نشد.', {});
  }
  const body = await parseBody(response);

  if (!response.ok) {
    const code = typeof body.code === 'string' ? body.code : `http_${response.status}`;
    const detail =
      typeof body.detail === 'string'
        ? body.detail
        : response.status === 403
          ? 'دسترسی به این بخش فقط برای کاربران واردشده مجاز است.'
          : 'درخواست انجام نشد.';
    throw new ApiError(response.status, code, detail, body);
  }
  return body as T;
}

export async function uploadFile(file: File, confirmDuplicate = false): Promise<UploadResult> {
  const form = new FormData();
  form.append('file', file);
  if (confirmDuplicate) {
    form.append('confirm_duplicate', 'true');
  }
  return request<UploadResult>(`${API_BASE}/files`, { method: 'POST', body: form });
}

export function fetchFiles(): Promise<FileListPayload> {
  return request<FileListPayload>(`${API_BASE}/files`);
}

export function fetchPreview(id: number, page: number, pageSize: number): Promise<PreviewPayload> {
  const query = new URLSearchParams({ page: String(page), page_size: String(pageSize) });
  return request<PreviewPayload>(`${API_BASE}/files/${id}/preview?${query.toString()}`);
}

export function fetchStatusHistory(id: number): Promise<StatusHistoryPayload> {
  return request<StatusHistoryPayload>(`${API_BASE}/files/${id}/status-history`);
}

export function fetchIdentifiers(id: number): Promise<IdentifiersPayload> {
  return request<IdentifiersPayload>(`${API_BASE}/files/${id}/identifiers`);
}
