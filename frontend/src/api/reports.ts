import { request } from './client';

// Report list and issuing client (014). The download stays a server route so the
// session, the permission check and the download event are all enforced there.
export { ApiError } from './client';


export type ReportKind = 'customer' | 'internal';

export interface ReportEntry {
  id: number;
  report_number: string;
  revision: number;
  kind: ReportKind;
  kind_label: string;
  status: string;
  status_label: string;
  file_sha256: string;
  result_set: number;
  result_set_label: string;
  issued_by: string | null;
  created_at: string;
  download_url: string;
}

export interface ReportListPayload {
  count: number;
  reports: ReportEntry[];
}

export interface ResultSetEntry {
  id: number;
  label: string;
  source_file: number;
  created_at: string;
  approved_versions: number;
}

export interface ResultSetListPayload {
  count: number;
  result_sets: ResultSetEntry[];
}

export interface IssuedReport {
  id: number;
  report_number: string;
  revision: number;
  kind: ReportKind;
  file_sha256: string;
}

// 021: the official PDF of one issued report version. The file itself is built and
// stored on the server, so the page only asks for it and follows the download route.
export interface PdfEntry {
  id: number;
  report: number;
  report_number: string;
  revision: number;
  file_name: string;
  file_sha256: string;
  page_count: number;
  is_official: boolean;
  label: string;
  issued_by: string | null;
  created_at: string;
  download_url: string;
}

export interface PdfListPayload {
  count: number;
  items: PdfEntry[];
}

export function fetchReportPdfs(reportId: number): Promise<PdfListPayload> {
  return request<PdfListPayload>(`/api/reporting/reports/${reportId}/pdf/`);
}

export function createReportPdf(reportId: number): Promise<PdfEntry> {
  return request<PdfEntry>(`/api/reporting/reports/${reportId}/pdf/`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({}),
  });
}

export function fetchReports(): Promise<ReportListPayload> {
  return request<ReportListPayload>('/api/reports/');
}

export function fetchResultSets(): Promise<ResultSetListPayload> {
  return request<ResultSetListPayload>('/api/reporting/result-sets/');
}

export function issueReport(body: {
  result_set: number;
  kind: ReportKind;
  report_number?: string;
}): Promise<IssuedReport> {
  return request<IssuedReport>('/api/reports/', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(body),
  });
}
