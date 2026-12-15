/** Rules catalogue API (012): versioned methods, QC rules, corrections, reference data. */
import { request } from './client';

// One error class for the whole SPA.
export { ApiError } from './client';

const BASE = '/api/rules';

export type RuleStatus = 'draft' | 'approved' | 'retired';
export type ExecutionMode = 'off' | 'preview' | 'approved_auto';

export interface MethodWavelength {
  element: string;
  base_wavelength_nm: string;
  unit: string;
  reason: string;
}

export interface MethodVersion {
  id: number;
  method_code: string;
  method_name: string;
  version_number: number;
  status: RuleStatus;
  execution_mode: ExecutionMode;
  is_hypothetical: boolean;
  valid_from: string | null;
  valid_to: string | null;
  note: string;
  created_by: string | null;
  created_at: string;
  approved_by: string | null;
  approved_at: string | null;
  retired_at: string | null;
  source_version_id: number | null;
  wavelengths: MethodWavelength[];
}

export interface QcRuleVersion {
  id: number;
  rule_set_code: string;
  version_number: number;
  status: RuleStatus;
  qc_type: string;
  element: string;
  level_code: string;
  comparison_basis: string;
  unit: string;
  lower_limit: string | null;
  upper_limit: string | null;
  concentration_floor: string | null;
  concentration_floor_limit: string | null;
  method_version_id: number | null;
  is_hypothetical: boolean;
  note: string;
  created_by: string | null;
  created_at: string;
  approved_by: string | null;
  approved_at: string | null;
}

export interface CorrectionRuleVersion {
  id: number;
  rule_set_code: string;
  version_number: number;
  status: RuleStatus;
  correction_type: string;
  unit: string;
  min_observed: string | null;
  max_factor: string | null;
  requires_unit_match: boolean;
  allow_extrapolation: boolean;
  method_version_id: number | null;
  is_hypothetical: boolean;
  note: string;
  approved_at: string | null;
}

export interface ReferenceValueEntry {
  element: string;
  certified_value: string;
  unit: string;
  uncertainty: string | null;
}

export interface ReferenceMaterialEntry {
  id: number;
  code: string;
  name: string;
  kind: string;
  batch: string;
  certificate_ref: string;
  matrix: string;
  is_certified: boolean;
  valid_from: string | null;
  valid_to: string | null;
  note: string;
  values: ReferenceValueEntry[];
}

export interface PreviewConflict {
  rule_set_code: string;
  version_number: number;
  id: number;
}

export interface PreviewResult {
  label: string;
  persisted: false;
  rule_id: number;
  rule_set_code: string;
  version_number: number;
  rule_status: RuleStatus;
  qc_kind: string;
  unit: string;
  value: string;
  criterion: string;
  lower_limit: string | null;
  upper_limit: string | null;
  passed: boolean;
  verdict: string;
  conflicts: PreviewConflict[];
  warnings: string[];
  note: string;
}

export interface PreviewRequest {
  rule_id: number;
  qc_kind: 'recovery' | 'blank' | 'matrix_spike' | 'duplicate' | 'rsd';
  unit?: string;
  observed?: string | null;
  reference?: string | null;
  spiked?: string | null;
  unspiked?: string | null;
  added?: string | null;
  first?: string | null;
  second?: string | null;
  readings?: string[];
  concentration?: string | null;
}

export const QC_TYPE_LABELS: Record<string, string> = {
  crm_recovery: 'بازیابی ماده مرجع',
  duplicate_rsd: 'تکرارپذیری (RSD)',
  internal_standard: 'استاندارد داخلی',
  calibration_check: 'بررسی کالیبراسیون',
  near_loq: 'نزدیک حد تعیین کمی',
};

export const COMPARISON_LABELS: Record<string, string> = {
  percent_of_certified: 'درصد مقدار گواهی‌شده',
  percent_rsd: 'درصد RSD',
  absolute_concentration: 'غلظت مطلق',
  percent_of_initial: 'درصد مقدار آغازین',
};

export const CORRECTION_TYPE_LABELS: Record<string, string> = {
  blank_subtraction: 'کسر شاهد',
  dilution_factor: 'ضریب رقت',
  internal_standard_factor: 'ضریب استاندارد داخلی',
};

export const STATUS_LABELS: Record<RuleStatus, string> = {
  draft: 'پیش‌نویس',
  approved: 'مصوب',
  retired: 'منسوخ',
};

export const EXECUTION_MODE_LABELS: Record<ExecutionMode, string> = {
  off: 'خاموش',
  preview: 'پیش‌نمایش',
  approved_auto: 'خودکار مصوب',
};

interface ListPayload<T> {
  count: number;
  versions: T[];
}

export function fetchMethods(methodCode?: string): Promise<ListPayload<MethodVersion>> {
  const query = methodCode ? `?method_code=${encodeURIComponent(methodCode)}` : '';
  return request<ListPayload<MethodVersion>>(`${BASE}/methods${query}`);
}

export function createMethodDraft(body: Record<string, unknown>): Promise<MethodVersion> {
  return request<MethodVersion>(`${BASE}/methods`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(body),
  });
}

export function patchMethod(id: number, body: Record<string, unknown>): Promise<MethodVersion> {
  return request<MethodVersion>(`${BASE}/methods/${id}`, {
    method: 'PATCH',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(body),
  });
}

export function methodAction(
  id: number,
  action: string,
  body: Record<string, unknown> = {},
): Promise<MethodVersion> {
  return request<MethodVersion>(`${BASE}/methods/${id}/${action}`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(body),
  });
}

export function fetchQcRules(): Promise<ListPayload<QcRuleVersion>> {
  return request<ListPayload<QcRuleVersion>>(`${BASE}/qc`);
}

export function createQcRuleDraft(body: Record<string, unknown>): Promise<QcRuleVersion> {
  return request<QcRuleVersion>(`${BASE}/qc`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(body),
  });
}

export function qcRuleAction(
  id: number,
  action: string,
  body: Record<string, unknown> = {},
): Promise<QcRuleVersion> {
  return request<QcRuleVersion>(`${BASE}/qc/${id}/${action}`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(body),
  });
}

export function fetchCorrectionRules(): Promise<ListPayload<CorrectionRuleVersion>> {
  return request<ListPayload<CorrectionRuleVersion>>(`${BASE}/corrections`);
}

export function createCorrectionRuleDraft(
  body: Record<string, unknown>,
): Promise<CorrectionRuleVersion> {
  return request<CorrectionRuleVersion>(`${BASE}/corrections`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(body),
  });
}

export function correctionRuleAction(
  id: number,
  action: string,
  body: Record<string, unknown> = {},
): Promise<CorrectionRuleVersion> {
  return request<CorrectionRuleVersion>(`${BASE}/corrections/${id}/${action}`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(body),
  });
}

export interface ReferenceMaterialList {
  count: number;
  materials: ReferenceMaterialEntry[];
}

export function fetchReferenceMaterials(): Promise<ReferenceMaterialList> {
  return request<ReferenceMaterialList>(`${BASE}/reference-materials`);
}

export function createReferenceMaterial(
  body: Record<string, unknown>,
): Promise<{ id: number; code: string; name: string }> {
  return request<{ id: number; code: string; name: string }>(`${BASE}/reference-materials`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(body),
  });
}

export function addReferenceValue(
  materialId: number,
  body: Record<string, unknown>,
): Promise<ReferenceValueEntry> {
  return request<ReferenceValueEntry>(`${BASE}/reference-materials/${materialId}/values`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(body),
  });
}

export function previewRule(body: PreviewRequest): Promise<PreviewResult> {
  return request<PreviewResult>(`${BASE}/preview`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(body),
  });
}

/** A material whose validity window has passed is shown with an expiry flag. */
export function isExpired(material: ReferenceMaterialEntry): boolean {
  if (!material.valid_to) {
    return false;
  }
  const today = new Date().toISOString().slice(0, 10);
  return material.valid_to < today;
}
