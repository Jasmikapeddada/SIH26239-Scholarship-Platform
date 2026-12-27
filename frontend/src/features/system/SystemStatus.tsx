import { useEffect, useState } from 'react';
import { api, ApiError } from '../../api/client';

interface HealthResponse {
  status: string;
  version: string;
  checks: Record<string, string>;
}

type State =
  | { kind: 'loading' }
  | { kind: 'ok'; health: HealthResponse }
  | { kind: 'error'; message: string };

/** Live readiness readout used during Phase 2 verification of the SPA ↔ API wiring. */
export function SystemStatus() {
  const [state, setState] = useState<State>({ kind: 'loading' });

  useEffect(() => {
    let cancelled = false;
    api
      .get<HealthResponse>('/health')
      .then((health) => {
        if (!cancelled) setState({ kind: 'ok', health });
      })
      .catch((error: unknown) => {
        if (cancelled) return;
        const message =
          error instanceof ApiError ? error.message : 'The status endpoint could not be reached.';
        setState({ kind: 'error', message });
      });
    return () => {
      cancelled = true;
    };
  }, []);

  return (
    <div aria-live="polite" aria-busy={state.kind === 'loading'} className="text-sm">
      {state.kind === 'loading' && <p className="text-ink-700">Checking platform status…</p>}
      {state.kind === 'ok' && (
        <p className="text-success-700">
          Platform status: {state.health.status} · API v{state.health.version} · database{' '}
          {state.health.checks.database ?? 'unknown'} · storage {state.health.checks.storage ?? 'unknown'}
        </p>
      )}
      {state.kind === 'error' && (
        <p className="text-danger-600">Platform status unavailable: {state.message}</p>
      )}
    </div>
  );
}
