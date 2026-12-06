import { request } from './client';

// The shared client owns session credentials and the CSRF header (011 T003).
export { ApiError } from './client';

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
  /** Server-side filter the dashboard card applied, or null for the full list. */
  filter: string | null;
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

export async function uploadFile(file: File, confirmDuplicate = false): Promise<UploadResult> {
  const form = new FormData();
  form.append('file', file);
  if (confirmDuplicate) {
    form.append('confirm_duplicate', 'true');
  }
  return request<UploadResult>(`${API_BASE}/files`, { method: 'POST', body: form });
}

export function fetchFiles(filter?: string): Promise<FileListPayload> {
  const suffix = filter ? `?filter=${encodeURIComponent(filter)}` : '';
  return request<FileListPayload>(`${API_BASE}/files${suffix}`);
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
