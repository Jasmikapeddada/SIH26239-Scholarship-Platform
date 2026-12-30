import { useCallback, useEffect, useState } from 'react';
import { Link, useNavigate, useParams } from 'react-router-dom';
import type { AdminScheme, SchemeVersionSummary } from '../../api/types';
import { Button, Callout, Card, DataTable, type Column } from '../../components/ui';
import { listAdminSchemes } from '../../features/schemes/api';
import { SchemeStatusBadge, VersionStatusBadge } from '../../features/schemes/badges';
import { CreateVersionModal } from '../../features/schemes/admin/CreateVersionModal';
import { EditSchemeModal } from '../../features/schemes/admin/MetadataModals';
import { apiErrorMessage } from '../../features/schemes/errors';
import { formatTimestamp, guidelineText } from '../../features/schemes/format';
import { secondaryLinkClass, textLinkClass } from '../../lib/linkStyles';

type State =
  | { kind: 'loading' }
  | { kind: 'ready'; scheme: AdminScheme }
  | { kind: 'error'; status: number; message: string };

function versionCountLabel(version: SchemeVersionSummary): string {
  return `${version.academic_year} · ${version.version_label}`;
}

/** Admin scheme detail (`/admin/schemes/:schemeId`): catalogue metadata and the version list. */
export function AdminSchemeDetailPage() {
  const { schemeId } = useParams<{ schemeId: string }>();
  const navigate = useNavigate();
  const [state, setState] = useState<State>({ kind: 'loading' });
  const [editing, setEditing] = useState(false);
  const [creating, setCreating] = useState(false);

  const load = useCallback(async () => {
    if (!schemeId) {
      setState({ kind: 'error', status: 404, message: 'Scheme not found.' });
      return;
    }
    try {
      const page = await listAdminSchemes();
      const scheme = page.items.find((item) => item.id === schemeId);
      if (!scheme) {
        setState({ kind: 'error', status: 404, message: 'Scheme not found in the catalogue.' });
        return;
      }
      setState({ kind: 'ready', scheme });
    } catch (error) {
      const message = apiErrorMessage(error);
      setState((current) =>
        current.kind === 'ready'
          ? current
          : { kind: 'error', status: 500, message },
      );
    }
  }, [schemeId]);

  useEffect(() => {
    setState({ kind: 'loading' });
    void load();
  }, [load]);

  const columns: Array<Column<SchemeVersionSummary>> = [
    {
      key: 'version',
      header: 'Version',
      render: (version) => (
        <div>
          <p className="font-medium text-ink-900">{versionCountLabel(version)}</p>
          <p className="mt-1 text-xs text-ink-700">
            Created {formatTimestamp(version.created_at)}
          </p>
        </div>
      ),
    },
    {
      key: 'status',
      header: 'Status',
      render: (version) => <VersionStatusBadge status={version.status} />,
    },
    {
      key: 'guideline',
      header: 'Guideline reference',
      className: 'max-w-xs text-xs',
      render: (version) => guidelineText(version.guideline_title, version.guideline_date),
    },
    {
      key: 'effective',
      header: 'Effective',
      className: 'text-xs',
      render: (version) =>
        version.effective_from || version.effective_to
          ? `${version.effective_from ?? '—'} to ${version.effective_to ?? 'open-ended'}`
          : '—',
    },
    {
      key: 'lifecycle',
      header: 'Lifecycle',
      className: 'text-xs',
      render: (version) => (
        <div className="space-y-0.5">
          <p>Activated: {formatTimestamp(version.activated_at)}</p>
          <p>Retired: {formatTimestamp(version.retired_at)}</p>
        </div>
      ),
    },
    {
      key: 'actions',
      header: 'Actions',
      render: (version) => (
        <Link to={`/admin/schemes/${schemeId}/versions/${version.id}`} className={textLinkClass}>
          {version.status === 'draft' ? 'Edit draft' : 'View'}
          <span className="sr-only"> {versionCountLabel(version)}</span>
        </Link>
      ),
    },
  ];

  return (
    <div className="mx-auto max-w-6xl">
      <Link to="/admin/schemes" className={textLinkClass}>
        ← Scheme catalogue
      </Link>

      <div className="mt-5" aria-live="polite" aria-busy={state.kind === 'loading'}>
        {state.kind === 'loading' && <p className="text-sm text-ink-700">Loading scheme…</p>}

        {state.kind === 'error' && (
          <Callout tone={state.status === 404 ? 'warning' : 'danger'} title="Scheme unavailable">
            <p>{state.message}</p>
            <Link to="/admin/schemes" className={`${secondaryLinkClass} mt-3`}>
              Back to scheme catalogue
            </Link>
          </Callout>
        )}

        {state.kind === 'ready' && (
          <>
            <div className="flex flex-wrap items-start justify-between gap-3">
              <div>
                <p className="text-xs font-semibold uppercase tracking-widest text-primary-700">
                  Admin · scheme configuration
                </p>
                <div className="mt-2 flex flex-wrap items-center gap-3">
                  <h1 className="font-display text-3xl font-semibold text-ink-900">
                    {state.scheme.name}
                  </h1>
                  <SchemeStatusBadge status={state.scheme.status} />
                </div>
                <p className="mt-1 text-sm text-ink-700">
                  {state.scheme.short_name} ·{' '}
                  <span className="font-mono">{state.scheme.code}</span>
                </p>
              </div>
              <Button variant="secondary" onClick={() => setEditing(true)}>
                Edit catalogue details
              </Button>
            </div>

            <Callout tone="prototype" title="Prototype scheme administration" className="mt-6">
              Changes are audited and apply to this academic prototype only. Seeded configurations
              cite the research sources; entries without verified official guidelines stay
              research-pending and cannot be published to students.
            </Callout>

            <Card title="Catalogue details" className="mt-6">
              <dl className="grid gap-4 text-sm sm:grid-cols-2">
                <div className="sm:col-span-2">
                  <dt className="text-xs font-semibold uppercase tracking-wide text-ink-700">
                    Description
                  </dt>
                  <dd className="mt-1 leading-relaxed text-ink-900">
                    {state.scheme.description || 'No description recorded.'}
                  </dd>
                </div>
                <div>
                  <dt className="text-xs font-semibold uppercase tracking-wide text-ink-700">
                    Ministry
                  </dt>
                  <dd className="mt-1 font-medium text-ink-900">{state.scheme.ministry}</dd>
                </div>
                <div>
                  <dt className="text-xs font-semibold uppercase tracking-wide text-ink-700">
                    Academic level
                  </dt>
                  <dd className="mt-1 font-medium text-ink-900">
                    {state.scheme.academic_level ?? '—'}
                  </dd>
                </div>
                <div>
                  <dt className="text-xs font-semibold uppercase tracking-wide text-ink-700">
                    Scheme type
                  </dt>
                  <dd className="mt-1 font-medium text-ink-900">
                    {state.scheme.scheme_type ?? '—'}
                  </dd>
                </div>
                <div>
                  <dt className="text-xs font-semibold uppercase tracking-wide text-ink-700">
                    Display order
                  </dt>
                  <dd className="mt-1 font-medium text-ink-900">{state.scheme.display_order}</dd>
                </div>
                <div>
                  <dt className="text-xs font-semibold uppercase tracking-wide text-ink-700">
                    Catalogue guideline reference
                  </dt>
                  <dd className="mt-1 font-medium text-ink-900">
                    {guidelineText(state.scheme.guideline_title, state.scheme.guideline_date)}
                  </dd>
                </div>
                <div>
                  <dt className="text-xs font-semibold uppercase tracking-wide text-ink-700">
                    Last updated
                  </dt>
                  <dd className="mt-1 font-medium text-ink-900">
                    {formatTimestamp(state.scheme.updated_at)}
                  </dd>
                </div>
                {state.scheme.catalogue_note && (
                  <div className="sm:col-span-2">
                    <dt className="text-xs font-semibold uppercase tracking-wide text-ink-700">
                      Catalogue note
                    </dt>
                    <dd className="mt-1 leading-relaxed text-ink-900">
                      {state.scheme.catalogue_note}
                    </dd>
                  </div>
                )}
              </dl>
            </Card>

            <Card
              title="Configuration versions"
              description="Draft versions can be edited freely. Activating a draft validates it and retires any currently active version for the same scheme and academic year. Active and retired versions are read-only snapshots."
              className="mt-6"
              footer={
                <p className="text-xs text-ink-700">
                  {state.scheme.versions.length} version
                  {state.scheme.versions.length === 1 ? '' : 's'} recorded.
                </p>
              }
            >
              <div className="mb-4 flex flex-wrap items-center justify-between gap-3">
                <p className="text-sm text-ink-700">
                  Create a draft by cloning an existing version, or start from an empty draft to
                  configure a newly sourced scheme.
                </p>
                <Button onClick={() => setCreating(true)}>Create draft version</Button>
              </div>
              <DataTable
                caption={`Configuration versions for ${state.scheme.name}`}
                columns={columns}
                rows={state.scheme.versions}
                rowKey={(version) => version.id}
                emptyTitle="No configuration versions yet"
                emptyDescription="Create a draft version to start configuring rules, form fields, documents, benefits and workflow."
              />
            </Card>

            {editing && (
              <EditSchemeModal
                scheme={state.scheme}
                onClose={() => setEditing(false)}
                onSaved={async () => {
                  await load();
                }}
              />
            )}

            {creating && (
              <CreateVersionModal
                scheme={state.scheme}
                onClose={() => setCreating(false)}
                onCreated={(versionId) => {
                  setCreating(false);
                  navigate(`/admin/schemes/${state.scheme.id}/versions/${versionId}`);
                }}
              />
            )}
          </>
        )}
      </div>
    </div>
  );
}
