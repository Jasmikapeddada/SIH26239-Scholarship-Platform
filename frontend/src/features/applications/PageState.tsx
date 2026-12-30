import type { ReactNode } from 'react';
import { Button, Callout } from '../../components/ui';
import type { ApiErrorInfo } from '../schemes/errors';

export function PageTitle({ title, children }: { title: string; children?: ReactNode }) {
  return (
    <header>
      <h1 className="font-display text-3xl font-semibold text-ink-900">{title}</h1>
      {children && <p className="mt-2 max-w-3xl text-sm leading-relaxed text-ink-700">{children}</p>}
    </header>
  );
}

/** Loading text, or an error with a retry button. */
export function PageState({ error, onRetry }: { error: ApiErrorInfo | null; onRetry: () => void }) {
  if (!error) {
    return (
      <p role="status" className="mt-6 text-sm text-ink-700">
        Loading…
      </p>
    );
  }
  return (
    <Callout tone="danger" title="This page could not be loaded" className="mt-6">
      <p>{error.message}</p>
      <Button variant="secondary" size="sm" className="mt-3" onClick={onRetry}>
        Try again
      </Button>
    </Callout>
  );
}
