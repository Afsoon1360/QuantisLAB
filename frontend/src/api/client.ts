/**
 * One API entry point for the SPA (011 FR-001, FR-002).
 *
 * The session is a cookie (HttpOnly), so every call sends credentials. State-changing
 * calls send the CSRF token in the `X-CSRFToken` header; the token is kept in module
 * memory only — never in `localStorage`, a URL or a client-readable cookie
 * (CSRF_COOKIE_HTTPONLY is on server-side).
 */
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

const SAFE_METHODS = new Set(['GET', 'HEAD', 'OPTIONS']);

const STATUS_MESSAGES: Record<number, string> = {
  401: 'نشست شما منقضی شده است؛ دوباره وارد شوید.',
  403: 'دسترسی به این بخش برای نقش شما مجاز نیست.',
  404: 'مورد درخواستی پیدا نشد.',
  500: 'خطایی در سرور رخ داد؛ لطفاً بعداً دوباره تلاش کنید.',
};

let csrfToken = '';

export function setCsrfToken(token: string): void {
  csrfToken = token;
}

export function getCsrfToken(): string {
  return csrfToken;
}

let unauthorizedHandler: (() => void) | null = null;

/** Registers the sign-out reaction to a 401 (expired session) from any call. */
export function setUnauthorizedHandler(handler: (() => void) | null): void {
  unauthorizedHandler = handler;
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

export async function request<T>(url: string, init: RequestInit = {}): Promise<T> {
  const headers = new Headers(init.headers);
  headers.set('Accept', 'application/json');
  const method = (init.method ?? 'GET').toUpperCase();
  if (!SAFE_METHODS.has(method) && csrfToken) {
    headers.set('X-CSRFToken', csrfToken);
  }

  let response: Response;
  try {
    response = await fetch(url, { credentials: 'include', ...init, headers });
  } catch {
    // A stopped backend is reported as a clear Persian message; no sample data is
    // substituted for a real response.
    throw new ApiError(0, 'network_error', 'ارتباط با سرور برقرار نشد.', {});
  }
  const body = await parseBody(response);

  if (!response.ok) {
    if (response.status === 401) {
      unauthorizedHandler?.();
    }
    const code = typeof body.code === 'string' ? body.code : `http_${response.status}`;
    const detail =
      typeof body.detail === 'string'
        ? body.detail
        : (STATUS_MESSAGES[response.status] ?? 'درخواست انجام نشد.');
    throw new ApiError(response.status, code, detail, body);
  }
  return body as T;
}
