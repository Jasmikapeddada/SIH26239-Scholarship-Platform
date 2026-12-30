import { useEffect, useState } from 'react';
import type { PublicSchemeSummary } from '../../api/types';
import { PROTOTYPE_DISCLAIMER } from '../../components/layout/PublicLayout';
import { Button, Callout } from '../../components/ui';
import { listPublicSchemes } from '../../features/schemes/api';
import { apiErrorMessage } from '../../features/schemes/errors';
import { SchemeCardGrid } from '../../features/schemes/SchemeCardGrid';

type State =
  | { kind: 'loading' }
  | { kind: 'ready'; schemes: PublicSchemeSummary[] }
  | { kind: 'error'; message: string };

/** Public scheme catalogue (`/schemes`), driven from the seeded scheme configuration. */
export function SchemeCataloguePage() {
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
    <section className="mx-auto max-w-6xl px-4 py-10 sm:px-6">
      <p className="text-xs font-semibold uppercase tracking-widest text-primary-700">
        Scheme catalogue
      </p>
      <h1 className="mt-2 font-display text-3xl font-semibold text-ink-900 sm:text-4xl">
        Scholarship schemes
      </h1>
      <p className="mt-3 max-w-3xl text-base leading-relaxed text-ink-700">
        The catalogue lists Ministry of Tribal Affairs scholarship and fellowship schemes. Active
        schemes are backed by a seeded, versioned configuration that cites its guideline. Entries
        marked research pending have no verified guidelines yet and are not open for applications.
      </p>

      <div className="mt-8" aria-live="polite" aria-busy={state.kind === 'loading'}>
        {state.kind === 'loading' && (
          <p className="text-sm text-ink-700">Loading scheme catalogue…</p>
        )}
        {state.kind === 'error' && (
          <Callout tone="danger" title="The scheme catalogue could not be loaded">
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
          <>
            <SchemeCardGrid schemes={state.schemes} detailBase="/schemes" />
            <p className="mt-6 text-xs leading-relaxed text-ink-700">{PROTOTYPE_DISCLAIMER}</p>
          </>
        )}
      </div>
    </section>
  );
}
