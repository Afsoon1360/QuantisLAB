/** Dilution and retest cycle API (016). The panel only sends stored records. */
import { request } from './client';

export { ApiError } from './client';

const BASE = '/api/retest';

export interface DilutionEntry {
  id: number;
  base_reading_id: number;
  element: string;
  observed_value: string;
  unit: string;
  dilution_factor: string;
  reason: string;
  actor: string | null;
  created_at: string;
  warnings: string[];
}

export interface RetestReadingEntry {
  id: number;
  reading_id: number | null;
  value: string | null;
  unit: string;
  device_label: string;
  method_version_id: number | null;
  recorded_by: string | null;
  created_at: string;
}

export interface RetestRequestEntry {
  id: number;
  base_reading_id: number;
  element: string;
  reason: string;
  status: 'open' | 'received';
  requested_by: string | null;
  created_at: string;
  readings: RetestReadingEntry[];
}

export interface SelectionEntry {
  id: number;
  element: string;
  selected_reading_id: number;
  superseded_reading_id: number | null;
  reason: string;
  actor: string | null;
  created_at: string;
  superseded_at: string | null;
  is_active: boolean;
}

export interface ProvenanceEntry {
  element: string;
  selected_reading_id: number | null;
  selected_row: number | null;
  selection_reason: string;
  dilution_factor: string;
  dilution_unit: string;
  dilution_reason: string;
}

export interface RetestCycle {
  id: number;
  sample: { id: number; code: string };
  method_version_id: number | null;
  status: 'open' | 'closed';
  reason: string;
  opened_by: string | null;
  opened_at: string;
  closed_by: string | null;
  closed_at: string | null;
  close_reason: string;
  dilutions: DilutionEntry[];
  requests: RetestRequestEntry[];
  selections: SelectionEntry[];
  provenance: ProvenanceEntry[];
}

export async function fetchCycles(sampleId: number): Promise<RetestCycle[]> {
  const body = await request<{ count: number; cycles: RetestCycle[] }>(
    `${BASE}/cycles?sample=${sampleId}`,
  );
  return body.cycles;
}

export async function openCycle(
  sampleId: number,
  reason = '',
): Promise<RetestCycle> {
  return request<RetestCycle>(`${BASE}/cycles`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ sample_id: sampleId, reason }),
  });
}

export async function recordDilution(input: {
  cycle_id: number;
  base_reading_id: number;
  element: string;
  observed_value: string;
  unit: string;
  dilution_factor: string;
  reason: string;
}): Promise<DilutionEntry> {
  return request<DilutionEntry>(`${BASE}/dilutions`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(input),
  });
}

export async function requestRetest(input: {
  cycle_id: number;
  base_reading_id: number;
  element: string;
  reason: string;
}): Promise<RetestRequestEntry> {
  return request<RetestRequestEntry>(`${BASE}/requests`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(input),
  });
}

export async function recordRetestReading(input: {
  request_id: number;
  value: string;
  unit: string;
  device_label: string;
}): Promise<RetestReadingEntry> {
  return request<RetestReadingEntry>(`${BASE}/readings`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(input),
  });
}

export async function selectReading(input: {
  cycle_id: number;
  element: string;
  selected_reading_id: number;
  superseded_reading_id?: number | null;
  reason: string;
}): Promise<RetestCycle> {
  return request<RetestCycle>(`${BASE}/select`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(input),
  });
}

export async function closeCycle(cycleId: number, reason: string): Promise<RetestCycle> {
  return request<RetestCycle>(`${BASE}/cycles/${cycleId}/close`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ reason }),
  });
}
