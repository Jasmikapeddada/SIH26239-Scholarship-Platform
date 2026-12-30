import { vi } from 'vitest';

export interface RecordedRequest {
  url: string;
  path: string;
  method: string;
  headers: Headers;
  credentials: RequestCredentials | undefined;
  body: unknown;
}

export function jsonResponse(body: unknown, status = 200): Response {
  return new Response(JSON.stringify(body), {
    status,
    headers: { 'Content-Type': 'application/json' },
  });
}

export function errorResponse(
  status: number,
  code: string,
  message: string,
  details: unknown[] = [],
): Response {
  return jsonResponse(
    { error: { code, message, details, request_id: 'test-request-id' } },
    status,
  );
}

export type MockHandler = (request: RecordedRequest) => Response | Promise<Response> | undefined;

/** Spies on global fetch, records requests and routes them through `handler`. */
export function mockFetch(handler: MockHandler) {
  const requests: RecordedRequest[] = [];
  const spy = vi.spyOn(globalThis, 'fetch').mockImplementation(async (input, init) => {
    const rawUrl =
      typeof input === 'string' ? input : input instanceof URL ? input.toString() : input.url;
    const path = rawUrl.replace(/^https?:\/\/[^/]+/, '').replace(/^\/api\/v1/, '');
    const method = (init?.method ?? 'GET').toUpperCase();
    const headers = new Headers(init?.headers);
    let body: unknown;
    if (typeof init?.body === 'string') {
      try {
        body = JSON.parse(init.body);
      } catch {
        body = init.body;
      }
    }
    const request: RecordedRequest = {
      url: rawUrl,
      path,
      method,
      headers,
      credentials: init?.credentials,
      body,
    };
    requests.push(request);
    const response = await handler(request);
    if (response) {
      return response;
    }
    return errorResponse(404, 'NOT_FOUND', `Unmocked request: ${method} ${path}`);
  });
  return { spy, requests };
}
