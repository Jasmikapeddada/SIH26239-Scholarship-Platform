import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import {
  api,
  ApiError,
  configureAuthBridge,
  getAccessToken,
  refreshSession,
  resetAuthState,
  setAccessToken,
} from './client';
import type { MeResponse } from './types';
import { authFor, makeMe, STUDENT_ME, unauthenticatedRefresh } from '../test/authFixtures';
import { errorResponse, jsonResponse, mockFetch } from '../test/mockApi';

beforeEach(() => {
  resetAuthState();
});

afterEach(() => {
  vi.restoreAllMocks();
  resetAuthState();
});

describe('api client', () => {
  it('sends bearer token, CSRF header and credentials', async () => {
    setAccessToken('access-1');
    const { requests } = mockFetch(() => jsonResponse({ ok: true }));
    await expect(api.get<{ ok: boolean }>('/health')).resolves.toEqual({ ok: true });

    expect(requests).toHaveLength(1);
    expect(requests[0].method).toBe('GET');
    expect(requests[0].headers.get('Authorization')).toBe('Bearer access-1');
    expect(requests[0].headers.get('X-Requested-With')).toBe('fetch');
    expect(requests[0].headers.get('Accept')).toBe('application/json');
    expect(requests[0].credentials).toBe('include');
  });

  it('refreshes once on 401 and retries the original request with the new token', async () => {
    setAccessToken('expired-token');
    let meCalls = 0;
    const { requests } = mockFetch((request) => {
      if (request.path === '/auth/refresh') {
        return jsonResponse(authFor(STUDENT_ME, 'fresh-token'));
      }
      if (request.path === '/auth/me') {
        meCalls += 1;
        if (meCalls === 1) {
          return errorResponse(401, 'UNAUTHENTICATED', 'Access token expired.');
        }
        return jsonResponse(STUDENT_ME);
      }
      return undefined;
    });

    const me = await api.get<MeResponse>('/auth/me');
    expect(me.email).toBe(STUDENT_ME.email);
    expect(requests.map((request) => `${request.method} ${request.path}`)).toEqual([
      'GET /auth/me',
      'POST /auth/refresh',
      'GET /auth/me',
    ]);
    expect(requests[1].headers.get('Authorization')).toBe('Bearer expired-token');
    expect(requests[1].headers.get('X-Requested-With')).toBe('fetch');
    expect(requests[1].credentials).toBe('include');
    expect(requests[2].headers.get('Authorization')).toBe('Bearer fresh-token');
    expect(getAccessToken()).toBe('fresh-token');
  });

  it('deduplicates concurrent refreshes', async () => {
    setAccessToken('stale-token');
    const { requests } = mockFetch((request) => {
      if (request.path === '/auth/refresh') {
        return jsonResponse(authFor(STUDENT_ME, 'shared-fresh-token'));
      }
      if (request.headers.get('Authorization') === 'Bearer shared-fresh-token') {
        return jsonResponse({ path: request.path });
      }
      return errorResponse(401, 'UNAUTHENTICATED', 'Access token expired.');
    });

    const [first, second] = await Promise.all([
      api.get<{ path: string }>('/one'),
      api.get<{ path: string }>('/two'),
    ]);
    expect(first.path).toBe('/one');
    expect(second.path).toBe('/two');
    expect(requests.filter((request) => request.path === '/auth/refresh')).toHaveLength(1);
    expect(requests.filter((request) => request.path === '/one')).toHaveLength(2);
    expect(requests.filter((request) => request.path === '/two')).toHaveLength(2);
  });

  it('notifies the auth bridge when refresh fails and rethrows the original 401', async () => {
    setAccessToken('expired-token');
    const onExpired = vi.fn();
    configureAuthBridge({ onExpired });
    mockFetch((request) => {
      if (request.path === '/auth/refresh') {
        return unauthenticatedRefresh();
      }
      return errorResponse(401, 'UNAUTHENTICATED', 'Access token expired.');
    });

    await expect(api.get('/auth/me')).rejects.toMatchObject({
      name: 'ApiError',
      status: 401,
      code: 'UNAUTHENTICATED',
      message: 'Access token expired.',
    });
    expect(onExpired).toHaveBeenCalledTimes(1);
    expect(getAccessToken()).toBeNull();
  });

  it('does not attempt a refresh for public auth endpoints that return 401', async () => {
    const { requests } = mockFetch((request) => {
      if (request.path === '/auth/login') {
        return errorResponse(401, 'UNAUTHENTICATED', 'Invalid email or password.');
      }
      return undefined;
    });

    await expect(api.post('/auth/login', { email: 'a@example.test', password: 'wrong' })).rejects.toBeInstanceOf(
      ApiError,
    );
    expect(requests.map((request) => request.path)).toEqual(['/auth/login']);
  });

  it('refreshSession resolves null for an absent or expired session', async () => {
    mockFetch(() => unauthenticatedRefresh());
    await expect(refreshSession()).resolves.toBeNull();
    expect(getAccessToken()).toBeNull();
  });

  it('surfaces validation details from the error envelope', async () => {
    mockFetch(() =>
      errorResponse(422, 'VALIDATION_ERROR', 'Request validation failed.', [
        { field: 'password', issue: 'Too weak.' },
      ]),
    );
    const error = await api
      .post('/auth/register', { email: 'new@example.test', password: 'short' })
      .catch((caught: unknown) => caught);
    expect(error).toBeInstanceOf(ApiError);
    const apiError = error as ApiError;
    expect(apiError.status).toBe(422);
    expect(apiError.details).toEqual([{ field: 'password', issue: 'Too weak.' }]);
    expect(apiError.requestId).toBe('test-request-id');
  });

  it('maps network failures to a NETWORK_ERROR ApiError', async () => {
    vi.spyOn(globalThis, 'fetch').mockRejectedValue(new TypeError('network down'));
    await expect(api.get('/health')).rejects.toMatchObject({
      status: 0,
      code: 'NETWORK_ERROR',
    });
  });

  it('omits empty bearer headers when no access token is held', async () => {
    const { requests } = mockFetch(() => jsonResponse(makeMe(['STUDENT'])));
    await api.get('/health');
    expect(requests[0].headers.has('Authorization')).toBe(false);
  });
});
