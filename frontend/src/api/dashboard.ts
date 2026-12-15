import { request } from './client';

// Client for the first dashboard (014). Every number is a server-side count; this
// module never aggregates or invents a chart point.
export { ApiError } from './client';

export interface DashboardCard {
  key: string;
  label: string;
  value: number;
  unit: string;
  href: string;
  note: string;
}

export interface DashboardCounts {
  files: number;
  parse_errors: number;
  unmapped_files: number;
  qc_accepted: number;
  qc_rejected: number;
  results_needing_review: number;
  files_without_method: number;
}

export interface DashboardSummary {
  generated_at: string;
  cards: DashboardCard[];
  counts: DashboardCounts;
  pending: {
    files_without_method: number;
    unapproved_mappings: number;
    results_needing_review: number;
  };
}

export interface PendingItem {
  id: number;
  title: string;
  subtitle: string;
  meta: string;
  href: string;
}

export interface PendingQueue {
  key: string;
  label: string;
  href: string;
  count: number;
  truncated: boolean;
  items: PendingItem[];
}

export interface PendingPayload {
  generated_at: string;
  queues: PendingQueue[];
  counts: Record<string, number>;
}

export interface QcTrendPoint {
  id: number;
  element: string;
  qc_kind: string;
  qc_kind_label: string;
  status: string;
  status_label: string;
  observed: string | null;
  reference: string | null;
  criterion: string | null;
  value: string | null;
  unit: string;
  file: number;
  created_at: string;
}

export interface QcTrendPayload {
  element: string | null;
  elements: string[];
  count: number;
  points: QcTrendPoint[];
}

export interface QcEvaluationRow extends QcTrendPoint {
  file_name: string;
}

export interface QcEvaluationPayload {
  count: number;
  limit: number;
  truncated: boolean;
  evaluations: QcEvaluationRow[];
}

export function fetchDashboardSummary(): Promise<DashboardSummary> {
  return request<DashboardSummary>('/api/dashboard/summary/');
}

export function fetchPendingQueues(): Promise<PendingPayload> {
  return request<PendingPayload>('/api/dashboard/pending/');
}

export function fetchQcTrend(element?: string): Promise<QcTrendPayload> {
  const suffix = element ? `?element=${encodeURIComponent(element)}` : '';
  return request<QcTrendPayload>(`/api/dashboard/qc-trend/${suffix}`);
}

export interface OpsCard {
  key: string;
  label: string;
  value: number | string;
  unit: string;
  href: string;
  note: string;
}

export interface OpsItem {
  title: string;
  subtitle: string;
  meta: string;
  href: string;
}

export interface OpsPayload {
  generated_at: string;
  cards: OpsCard[];
  items: OpsItem[];
  counts: Record<string, number | string | null>;
}

export type OpsSection =
  | 'reception'
  | 'management'
  | 'instruments'
  | 'reports'
  | 'data-quality';

export function fetchOpsDashboard(section: OpsSection): Promise<OpsPayload> {
  return request<OpsPayload>(`/api/dashboard/${section}/`);
}

export function fetchQcEvaluations(
  options: { status?: string; element?: string } = {},
): Promise<QcEvaluationPayload> {
  const query = new URLSearchParams();
  if (options.status) {
    query.set('status', options.status);
  }
  if (options.element) {
    query.set('element', options.element);
  }
  const suffix = query.toString();
  return request<QcEvaluationPayload>(
    `/api/dashboard/qc-evaluations/${suffix ? `?${suffix}` : ''}`,
  );
}
