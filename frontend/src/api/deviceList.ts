import { request } from './client';

// Instrument list and labels (018). The file is built on the server; the page only
// chooses the filters and shows the warning that came with the file.
export { ApiError } from './client';

export type DeviceListFormat = 'csv' | 'xlsx';

export interface DeviceListTemplateEntry {
  id: number;
  code: string;
  version_number: number;
  columns: string[];
  column_labels: string[];
  status: string;
  status_label: string;
  is_general: boolean;
  note: string;
  created_by: string | null;
  created_at: string;
  approved_by: string | null;
  approved_at: string | null;
}

export interface TemplateListPayload {
  count: number;
  general_columns: string[];
  general_labels: string[];
  allowed_fields: Record<string, string>;
  active_template: number | null;
  warning: string;
  templates: DeviceListTemplateEntry[];
}

export interface DeviceListExportEntry {
  id: number;
  format: string;
  template_version: number | null;
  row_count: number;
  excluded_voided: number;
  file_name: string;
  file_sha256: string;
  filters: Record<string, unknown>;
  created_by: string | null;
  created_at: string;
}

const BASE = '/api/samples/samples/device-list';

export function deviceListUrl(params: {
  file_format: DeviceListFormat;
  month?: string;
  status?: string;
  include_voided?: boolean;
}): string {
  const search = new URLSearchParams({ file_format: params.file_format });
  if (params.month) {
    search.set('month', params.month);
  }
  if (params.status) {
    search.set('status', params.status);
  }
  if (params.include_voided) {
    search.set('include_voided', '1');
  }
  return `${BASE}/?${search.toString()}`;
}

export function labelUrl(sampleId: number): string {
  return `/api/samples/samples/${sampleId}/label.svg`;
}

export function fetchTemplates(): Promise<TemplateListPayload> {
  return request(`${BASE}/templates/`);
}

export function createTemplate(columns: string[], note = ''): Promise<DeviceListTemplateEntry> {
  return request(`${BASE}/templates/`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ columns, note }),
  });
}

export function approveTemplate(id: number): Promise<DeviceListTemplateEntry> {
  return request(`${BASE}/templates/${id}/approve/`, { method: 'POST' });
}

export function fetchExports(): Promise<{
  count: number;
  exports: DeviceListExportEntry[];
}> {
  return request(`${BASE}/exports/`);
}
