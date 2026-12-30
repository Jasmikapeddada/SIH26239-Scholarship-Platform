/**
 * Typed API client for the SIH26239 backend (/api/v1).
 *
 * - Sends credentials so the HttpOnly refresh cookie flows on /auth/refresh and /auth/logout.
 * - Keeps the short-lived access token in memory only (never localStorage/sessionStorage).
 * - Adds `X-Requested-With: fetch` (CSRF header required on cookie-authenticated POSTs).
 * - On a 401 from a protected endpoint it refreshes once (deduplicated) and retries the request once.
 */

import type { AuthResponse } from './types';

export interface ApiErrorDetail {
  field?: string;
  issue?: string;
  [key: string]: unknown;
}

interface ErrorEnvelope {
  error?: {
    code?: string;
    message?: string;
    details?: ApiErrorDetail[];
    request_id?: string | null;
  };
}

export class ApiError extends Error {
  readonly status: number;
  readonly code: string;
  readonly details: ApiErrorDetail[];
  readonly requestId?: string;

  constructor(
    status: number,
    code: string,
    message: string,
    details: ApiErrorDetail[] = [],
    requestId?: string,
  ) {
    super(message);
    this.name = 'ApiError';
    this.status = status;
    this.code = code;
    this.details = details;
    this.requestId = requestId;
  }
}

const API_BASE_URL = import.meta.env.VITE_API_BASE_URL ?? '/api/v1';

export const CSRF_HEADER_NAME = 'X-Requested-With';
export const CSRF_HEADER_VALUE = 'fetch';

/** Auth endpoints that must surface their own 401 instead of triggering a silent refresh. */
const NO_REFRESH_PATHS = [
  '/auth/login',
  '/auth/register',
  '/auth/refresh',
  '/auth/logout',
  '/auth/forgot-password',
  '/auth/reset-password',
];

export interface RequestOptions extends Omit<RequestInit, 'body'> {
  body?: unknown;
  /** Skip the one-time transparent token refresh + retry on 401. */
  skipAuthRefresh?: boolean;
  /** Return the response body as a Blob (files). Errors are still parsed as JSON. */
  asBlob?: boolean;
}

interface AuthBridge {
  onExpired?: (() => void) | null;
}

let accessToken: string | null = null;
let activeRefresh: Promise<AuthResponse | null> | null = null;
let expiredListener: (() => void) | null = null;

export function setAccessToken(token: string | null): void {
  accessToken = token;
}

export function getAccessToken(): string | null {
  return accessToken;
}

/** Lets the auth provider react when a protected request fails after a refresh attempt. */
export function configureAuthBridge(bridge: AuthBridge): void {
  expiredListener = bridge.onExpired ?? null;
}

/** Test helper: clear module-level session state between tests. */
export function resetAuthState(): void {
  accessToken = null;
  activeRefresh = null;
  expiredListener = null;
}

function isRefreshExempt(path: string): boolean {
  return NO_REFRESH_PATHS.some((prefix) => path === prefix || path.startsWith(`${prefix}?`));
}

async function request<T>(path: string, options: RequestOptions = {}, isRetry = false): Promise<T> {
  const { body, headers, skipAuthRefresh = false, asBlob = false, ...rest } = options;
  const isFormData = typeof FormData !== 'undefined' && body instanceof FormData;
  const finalHeaders = new Headers(headers);
  finalHeaders.set('Accept', 'application/json');
  if (!finalHeaders.has(CSRF_HEADER_NAME)) {
    finalHeaders.set(CSRF_HEADER_NAME, CSRF_HEADER_VALUE);
  }
  if (accessToken && !finalHeaders.has('Authorization')) {
    finalHeaders.set('Authorization', `Bearer ${accessToken}`);
  }
  if (body !== undefined && !isFormData) {
    finalHeaders.set('Content-Type', 'application/json');
  }

  let response: Response;
  try {
    response = await fetch(`${API_BASE_URL}${path}`, {
      ...rest,
      credentials: 'include',
      headers: finalHeaders,
      body:
        body === undefined ? undefined : isFormData ? (body as FormData) : JSON.stringify(body),
    });
  } catch {
    throw new ApiError(0, 'NETWORK_ERROR', 'Could not reach the server. Please try again.');
  }

  if (response.status === 204) {
    return undefined as T;
  }

  if (asBlob && response.ok) {
    return (await response.blob()) as T;
  }

  let payload: unknown = null;
  const contentType = response.headers.get('content-type') ?? '';
  if (contentType.includes('application/json')) {
    payload = await response.json().catch(() => null);
  }

  if (!response.ok) {
    const envelope = (payload ?? {}) as ErrorEnvelope;
    const error = envelope.error;
    if (
      response.status === 401 &&
      !skipAuthRefresh &&
      !isRetry &&
      !isRefreshExempt(path)
    ) {
      const refreshed = await refreshSession();
      if (refreshed) {
        return request<T>(path, options, true);
      }
      expiredListener?.();
    }
    throw new ApiError(
      response.status,
      error?.code ?? 'HTTP_ERROR',
      error?.message ?? 'Request failed.',
      error?.details ?? [],
      error?.request_id ?? response.headers.get('X-Request-ID') ?? undefined,
    );
  }

  return payload as T;
}

/**
 * Exchange the HttpOnly refresh cookie for a new access token.
 * Concurrent callers share one in-flight request; resolves `null` when the session is absent/expired.
 */
export function refreshSession(): Promise<AuthResponse | null> {
  if (activeRefresh) {
    return activeRefresh;
  }
  const pending: Promise<AuthResponse | null> = request<AuthResponse>('/auth/refresh', {
    method: 'POST',
    skipAuthRefresh: true,
  })
    .then((session) => {
      if (!session || typeof session.access_token !== 'string') {
        accessToken = null;
        return null;
      }
      accessToken = session.access_token;
      return session;
    })
    .catch(() => {
      accessToken = null;
      return null;
    })
    .finally(() => {
      if (activeRefresh === pending) {
        activeRefresh = null;
      }
    });
  activeRefresh = pending;
  return pending;
}

export const api = {
  get: <T>(path: string, options?: RequestOptions) =>
    request<T>(path, { ...options, method: 'GET' }),
  post: <T>(path: string, body?: unknown, options?: RequestOptions) =>
    request<T>(path, { ...options, method: 'POST', body }),
  put: <T>(path: string, body?: unknown, options?: RequestOptions) =>
    request<T>(path, { ...options, method: 'PUT', body }),
  patch: <T>(path: string, body?: unknown, options?: RequestOptions) =>
    request<T>(path, { ...options, method: 'PATCH', body }),
  delete: <T>(path: string, options?: RequestOptions) =>
    request<T>(path, { ...options, method: 'DELETE' }),
};
