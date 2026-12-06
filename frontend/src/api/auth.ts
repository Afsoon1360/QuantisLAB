/** Session endpoints and the caller's own identity (011 FR-001 … FR-004). */
import { request, setCsrfToken } from './client';

export interface CurrentUser {
  id: number;
  username: string;
  is_active: boolean;
  roles: string[];
  role_labels: string[];
  capabilities: string[];
  is_admin: boolean;
  last_login: string | null;
}

interface LoginResponse {
  user: CurrentUser;
  csrfToken: string;
}

/** Fetches the masked CSRF token and keeps it in memory for later POSTs. */
export async function ensureCsrfToken(): Promise<string> {
  const payload = await request<{ csrfToken: string }>('/api/auth/csrf/');
  setCsrfToken(payload.csrfToken);
  return payload.csrfToken;
}

export async function signIn(username: string, password: string): Promise<CurrentUser> {
  // The sign-in POST itself is CSRF-protected, so the pre-login token is fetched first.
  await ensureCsrfToken();
  const payload = await request<LoginResponse>('/api/auth/login/', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ username, password }),
  });
  // Signing in rotates the session and the token; the returned one is the valid one.
  setCsrfToken(payload.csrfToken);
  return payload.user;
}

export async function signOut(): Promise<void> {
  await request<unknown>('/api/auth/logout/', { method: 'POST' });
}

export function fetchCurrentUser(): Promise<CurrentUser> {
  return request<CurrentUser>('/api/accounts/me');
}
