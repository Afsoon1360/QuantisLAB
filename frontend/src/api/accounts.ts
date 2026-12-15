import { request } from './client';

export { ApiError } from './client';

export interface AccountUser {
  id: number;
  username: string;
  is_active: boolean;
  roles: string[];
  role_labels: string[];
  capabilities: string[];
  is_admin: boolean;
  last_login: string | null;
  date_joined?: string;
}

export interface UserListPayload {
  count: number;
  users: AccountUser[];
}

export const ROLE_OPTIONS = [
  { value: 'reception', label: 'پذیرش' },
  { value: 'operator', label: 'کارشناس آزمایشگاه' },
  { value: 'technical_manager', label: 'مسئول فنی' },
  { value: 'admin', label: 'مدیر سامانه' },
];

export function fetchUsers(): Promise<UserListPayload> {
  return request<UserListPayload>('/api/accounts/users');
}

export function changeUserRole(
  userId: number,
  body: { role: string; action: 'grant' | 'revoke'; reason: string },
): Promise<{ user: AccountUser; changed: boolean }> {
  return request(`/api/accounts/users/${userId}/roles`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(body),
  });
}
