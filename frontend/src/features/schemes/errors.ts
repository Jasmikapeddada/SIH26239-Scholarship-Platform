import { ApiError } from '../../api/client';

export interface ApiErrorInfo {
  code: string;
  message: string;
  details: Array<{ field: string; issue: string }>;
}

/** Normalises an unknown thrown value into a display-safe message and field/issue list. */
export function apiErrorInfo(error: unknown): ApiErrorInfo {
  if (error instanceof ApiError) {
    const details = error.details
      .map((detail) => ({
        field: typeof detail.field === 'string' ? detail.field : '',
        issue: typeof detail.issue === 'string' ? detail.issue : '',
      }))
      .filter((detail) => detail.field || detail.issue);
    return { code: error.code, message: error.message, details };
  }
  if (error instanceof Error) {
    return { code: 'ERROR', message: error.message, details: [] };
  }
  return { code: 'ERROR', message: 'Something went wrong. Please try again.', details: [] };
}

/** Parses an unknown JSON value as an object payload (arrays and primitives are rejected). */
export function requireJsonObject(value: unknown): Record<string, unknown> {
  if (value === null || typeof value !== 'object' || Array.isArray(value)) {
    throw new Error('The payload must be a JSON object.');
  }
  return value as Record<string, unknown>;
}

/** One-line message that includes validation details when the server returned them. */
export function apiErrorMessage(error: unknown): string {
  const info = apiErrorInfo(error);
  if (info.details.length === 0) return info.message;
  const joined = info.details
    .map((detail) => (detail.field ? `${detail.field}: ${detail.issue}` : detail.issue))
    .join('; ');
  return `${info.message} — ${joined}`;
}
