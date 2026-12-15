import { request } from './client';

// Sample tracking client (017). Search, test requests and status steps all run on the
// server; the page never decides a transition or an element check by itself.
export { ApiError } from './client';

export type SampleStatus =
  | 'accepted'
  | 'queued'
  | 'resulted'
  | 'reviewed'
  | 'reported'
  | 'voided';

export interface SampleEntry {
  id: number;
  reception_number: string;
  project: number;
  project_code: string;
  case: number | null;
  case_code: string | null;
  client_reference: string;
  origin: 'internal' | 'external';
  accepted_at: string;
  jalali_date: string;
  status: SampleStatus;
  status_label: string;
  voided_at: string | null;
  void_reason: string;
  sample_type: string;
  quantity: string | null;
  quantity_unit: string;
  container_count: number | null;
  description: string;
  sample_location: string;
  priority: 'normal' | 'urgent';
  priority_label: string;
  receiver_name: string;
  bringer?: {
    name: string;
    org: string;
    phone: string;
    address: string;
    landline: string;
    national_id: string;
  };
}

export interface SampleSearchHit extends SampleEntry {
  matched_raw_ids: string[];
  mapping_status: 'draft' | 'approved';
  mapping_label: string;
}

export interface TestRequestEntry {
  id: number;
  test_type: number;
  test_type_code: string;
  method_version: number | null;
  method_label: string | null;
  requested_elements: string[];
  element_warning: boolean;
  duplicate_confirmed: boolean;
  status: string;
  status_label: string;
  note: string;
  requested_by: string | null;
  created_at: string;
}

export interface StatusEventEntry {
  id: number;
  from_status: string;
  to_status: string;
  reason: string;
  actor: string | null;
  created_at: string;
}

export interface SampleDetailPayload {
  sample: SampleEntry;
  requests: TestRequestEntry[];
  status_events: StatusEventEntry[];
  next_statuses: SampleStatus[];
  status_labels: Record<string, string>;
}

export interface CasePayload {
  case: {
    id: number;
    code: string;
    title: string;
    project: number;
    project_code: string;
    project_name: string;
  };
  count: number;
  status_counts: Record<string, number>;
  status_labels: Record<string, string>;
  samples: SampleEntry[];
}

export interface ProjectEntry {
  id: number;
  code: string;
  name: string;
}

export interface TestTypeEntry {
  id: number;
  code: string;
  name: string;
}

const BASE = '/api/samples';

export function searchSamples(query: string): Promise<{
  query: string;
  count: number;
  results: SampleSearchHit[];
}> {
  return request(`${BASE}/samples/search/?q=${encodeURIComponent(query)}`);
}

export function fetchSample(id: number): Promise<SampleDetailPayload> {
  return request(`${BASE}/samples/${id}/`);
}

export function fetchCase(id: number): Promise<CasePayload> {
  return request(`${BASE}/cases/${id}/`);
}

export function fetchSampleCase(id: number): Promise<CasePayload> {
  return request(`${BASE}/samples/${id}/case/`);
}

export function fetchProjects(): Promise<{ count: number; projects: ProjectEntry[] }> {
  return request(`${BASE}/projects/`);
}

export function fetchTestTypes(): Promise<{ count: number; test_types: TestTypeEntry[] }> {
  return request(`${BASE}/test-types/`);
}

export function createSample(body: Record<string, unknown>): Promise<SampleEntry> {
  return request(`${BASE}/samples/`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(body),
  });
}

export function createTestRequest(
  sampleId: number,
  body: {
    test_type: number;
    method_version?: number | null;
    requested_elements: string[];
    note?: string;
    confirm_duplicate?: boolean;
  },
): Promise<TestRequestEntry> {
  return request(`${BASE}/samples/${sampleId}/requests/`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(body),
  });
}

export function changeStatus(
  sampleId: number,
  body: { status: string; reason?: string; allow_backward?: boolean },
): Promise<{ id: number; status: SampleStatus; status_label: string }> {
  return request(`${BASE}/samples/${sampleId}/status/`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(body),
  });
}

export function voidSample(
  sampleId: number,
  reason: string,
): Promise<{ id: number; status: SampleStatus; status_label: string }> {
  return request(`${BASE}/samples/${sampleId}/void/`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ reason }),
  });
}
