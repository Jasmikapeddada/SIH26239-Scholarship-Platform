import { useEffect, useState } from 'react';
import type { PublicSchemeSummary } from '../../api/types';
import { Button, Callout } from '../../components/ui';
import { listPublicSchemes } from '../../features/schemes/api';
import { apiErrorMessage } from '../../features/schemes/errors';
import { SchemeCardGrid } from '../../features/schemes/SchemeCardGrid';

type State =
  | { kind: 'loading' }
  | { kind: 'ready'; schemes: PublicSchemeSummary[] }
  | { kind: 'error'; message: string };

/** Authenticated scheme discovery (`/student/schemes`). Pending entries are shown but not actionable. */
export function StudentSchemesPage() {
  const [state, setState] = useState<State>({ kind: 'loading' });
  const [reloadKey, setReloadKey] = useState(0);

  useEffect(() => {
    let cancelled = false;
    setState({ kind: 'loading' });
    listPublicSchemes()
      .then((page) => {
        if (!cancelled) setState({ kind: 'ready', schemes: page.items });
      })
      .catch((error: unknown) => {
        if (!cancelled) setState({ kind: 'error', message: apiErrorMessage(error) });
      });
    return () => {
      cancelled = true;
    };
  }, [reloadKey]);

  return (
    <div className="mx-auto max-w-5xl">
      <p className="text-xs font-semibold uppercase tracking-widest text-primary-700">Student portal</p>
      <h1 className="mt-2 font-display text-3xl font-semibold text-ink-900">Schemes</h1>
      <p className="mt-2 max-w-3xl text-sm leading-relaxed text-ink-700">
        Browse the scholarship schemes available in this prototype. Active schemes open a read-only
        view of the seeded configuration, including form fields, document checklist and display-only
        benefits. Research-pending entries are shown for transparency and cannot be selected.
      </p>

      <div className="mt-6" aria-live="polite" aria-busy={state.kind === 'loading'}>
        {state.kind === 'loading' && <p className="text-sm text-ink-700">Loading schemes…</p>}
        {state.kind === 'error' && (
          <Callout tone="danger" title="Schemes could not be loaded">
            <p>{state.message}</p>
            <Button
              variant="secondary"
              size="sm"
              className="mt-3"
              onClick={() => setReloadKey((key) => key + 1)}
            >
              Try again
            </Button>
          </Callout>
        )}
        {state.kind === 'ready' && (
          <SchemeCardGrid schemes={state.schemes} detailBase="/student/schemes" pendingLinkable={false} />
        )}
      </div>

      <Callout tone="info" title="What happens next" className="mt-6">
        Open an active scheme and choose “Check eligibility and apply”. Nothing in this prototype is
        a government decision, and no payment is ever made.
      </Callout>
    </div>
  );
}
