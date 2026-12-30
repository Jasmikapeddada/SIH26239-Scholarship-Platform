import { useCallback, useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import type { AdminScheme } from '../../api/types';
import { Button, Callout, DataTable, type Column } from '../../components/ui';
import { listAdminSchemes } from '../../features/schemes/api';
import { SchemeStatusBadge } from '../../features/schemes/badges';
import { apiErrorMessage } from '../../features/schemes/errors';
import { formatTimestamp, guidelineText } from '../../features/schemes/format';
import { textLinkClass } from '../../lib/linkStyles';

type State =
  | { kind: 'loading' }
  | { kind: 'ready'; schemes: AdminScheme[] }
  | { kind: 'error'; message: string };

const COLUMNS: Array<Column<AdminScheme>> = [
  {
    key: 'scheme',
    header: 'Scheme',
    render: (scheme) => (
      <div>
        <p className="font-medium text-ink-900">{scheme.name}</p>
        <p className="mt-1 text-xs text-ink-700">
          {scheme.short_name} · <span className="font-mono">{scheme.code}</span>
        </p>
      </div>
    ),
  },
  {
    key: 'status',
    header: 'Status',
    render: (scheme) => <SchemeStatusBadge status={scheme.status} />,
  },
  {
    key: 'versions',
    header: 'Versions',
    render: (scheme) => {
      const active = scheme.versions.filter((version) => version.status === 'active').length;
      const drafts = scheme.versions.filter((version) => version.status === 'draft').length;
      const retired = scheme.versions.filter((version) => version.status === 'retired').length;
      return (
        <span className="text-xs">
          {scheme.versions.length} total · {active} active · {drafts} draft · {retired} retired
        </span>
      );
    },
  },
  {
    key: 'guideline',
    header: 'Catalogue guideline reference',
    className: 'max-w-xs text-xs',
    render: (scheme) => guidelineText(scheme.guideline_title, scheme.guideline_date),
  },
  {
    key: 'updated',
    header: 'Updated',
    className: 'text-xs',
    render: (scheme) => formatTimestamp(scheme.updated_at),
  },
  {
    key: 'actions',
    header: 'Actions',
    render: (scheme) => (
      <Link to={`/admin/schemes/${scheme.id}`} className={textLinkClass}>
        Manage
        <span className="sr-only"> {scheme.name}</span>
      </Link>
    ),
  },
];

/** Admin scheme catalogue (`/admin/schemes`). Opens the versioned configuration for each scheme. */
export function AdminSchemesPage() {
  const [state, setState] = useState<State>({ kind: 'loading' });
  const [reloadKey, setReloadKey] = useState(0);
  const reload = useCallback(() => setReloadKey((key) => key + 1), []);

  useEffect(() => {
    let cancelled = false;
    setState({ kind: 'loading' });
    listAdminSchemes()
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
    <div className="mx-auto max-w-6xl">
      <p className="text-xs font-semibold uppercase tracking-widest text-primary-700">Admin portal</p>
      <h1 className="mt-2 font-display text-3xl font-semibold text-ink-900">Scheme catalogue</h1>
      <p className="mt-2 max-w-3xl text-sm leading-relaxed text-ink-700">
        Every scheme carries a catalogue entry and a list of configuration versions. Open a scheme
        to review its versions, create a draft (optionally cloned from an existing version), edit
        draft configuration and activate or retire versions. Only active versions are published on
        the public catalogue and to students.
      </p>

      <div className="mt-6" aria-live="polite" aria-busy={state.kind === 'loading'}>
        {state.kind === 'loading' && <p className="text-sm text-ink-700">Loading schemes…</p>}
        {state.kind === 'error' && (
          <Callout tone="danger" title="Schemes could not be loaded">
            <p>{state.message}</p>
            <Button variant="secondary" size="sm" className="mt-3" onClick={reload}>
              Try again
            </Button>
          </Callout>
        )}
        {state.kind === 'ready' && (
          <DataTable
            caption="Scheme catalogue (admin)"
            columns={COLUMNS}
            rows={state.schemes}
            rowKey={(scheme) => scheme.id}
            emptyTitle="No schemes in the catalogue"
            emptyDescription="Scheme catalogue entries are seeded by the backend. Run the seed command to populate them."
          />
        )}
      </div>
    </div>
  );
}
