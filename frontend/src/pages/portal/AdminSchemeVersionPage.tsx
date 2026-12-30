import { useCallback, useEffect, useState } from 'react';
import { Link, useParams } from 'react-router-dom';
import type {
  AdminRule,
  AdminScheme,
  AdminSchemeVersion,
  BenefitComponentRow,
  DocumentRequirementRow,
  FormFieldRow,
} from '../../api/types';
import { Badge, Button, Callout, Modal } from '../../components/ui';
import {
  RESOURCES,
  activateSchemeVersion,
  createConfigRow,
  deactivateConfigRow,
  getSchemeVersion,
  listAdminSchemes,
  replaceWorkflow,
  retireSchemeVersion,
  updateConfigRow,
  type VersionScopedResource,
} from '../../features/schemes/api';
import {
  BenefitsTable,
  DocumentsTable,
  FormFieldsTable,
  RulesTable,
  WorkflowPanels,
} from '../../features/schemes/admin/ConfigTables';
import { EditVersionModal } from '../../features/schemes/admin/MetadataModals';
import { VersionStatusBadge } from '../../features/schemes/badges';
import { JsonEditModal } from '../../features/schemes/JsonEditModal';
import {
  apiErrorInfo,
  apiErrorMessage,
  requireJsonObject,
  type ApiErrorInfo,
} from '../../features/schemes/errors';
import {
  editableBenefit,
  editableDocument,
  editableFormField,
  editableRule,
  editableWorkflow,
  formatTimestamp,
  guidelineText,
  isHttpUrl,
} from '../../features/schemes/format';
import {
  newBenefitTemplate,
  newDocumentTemplate,
  newFormFieldTemplate,
  newRuleTemplate,
} from '../../features/schemes/templates';
import { textLinkClass } from '../../lib/linkStyles';

type TabKey = 'details' | 'rules' | 'form-fields' | 'documents' | 'benefits' | 'workflow';

type PageState =
  | { kind: 'loading' }
  | { kind: 'ready'; version: AdminSchemeVersion }
  | { kind: 'error'; status: number; message: string };

type EditorState =
  | {
      mode: 'create';
      resource: VersionScopedResource;
      title: string;
      description: string;
      initialValue: unknown;
      submitLabel: string;
    }
  | {
      mode: 'edit';
      resource: VersionScopedResource;
      rowId: string;
      title: string;
      description: string;
      initialValue: unknown;
      submitLabel: string;
    }
  | {
      mode: 'workflow';
      title: string;
      description: string;
      initialValue: unknown;
      submitLabel: string;
    };

interface ActionError extends ApiErrorInfo {
  title: string;
}

function errorStatus(error: unknown): number {
  const info = apiErrorInfo(error);
  return info.code === 'NOT_FOUND' ? 404 : 500;
}

/**
 * Admin scheme version workspace (`/admin/schemes/:schemeId/versions/:versionId`).
 * Tabs cover Details, Rules, Form fields, Documents, Benefits and Workflow. Draft versions are
 * editable; active and retired versions are read-only snapshots.
 */
export function AdminSchemeVersionPage() {
  const { schemeId, versionId } = useParams<{ schemeId: string; versionId: string }>();
  const [page, setPage] = useState<PageState>({ kind: 'loading' });
  const [scheme, setScheme] = useState<AdminScheme | null>(null);
  const [tab, setTab] = useState<TabKey>('details');
  const [editor, setEditor] = useState<EditorState | null>(null);
  const [editingDetails, setEditingDetails] = useState(false);
  const [confirm, setConfirm] = useState<'activate' | 'retire' | null>(null);
  const [confirmBusy, setConfirmBusy] = useState(false);
  const [togglingId, setTogglingId] = useState<string | null>(null);
  const [actionError, setActionError] = useState<ActionError | null>(null);
  const [flash, setFlash] = useState<string | null>(null);

  const reloadScheme = useCallback(async (id: string | undefined) => {
    try {
      const pageData = await listAdminSchemes();
      setScheme(pageData.items.find((item) => item.id === id) ?? null);
    } catch {
      // The scheme summary is supplementary on this page; version data remains usable.
    }
  }, []);

  useEffect(() => {
    let cancelled = false;
    setPage({ kind: 'loading' });
    setScheme(null);
    setTab('details');
    setEditor(null);
    setEditingDetails(false);
    setConfirm(null);
    setActionError(null);
    setFlash(null);
    if (!versionId) {
      setPage({ kind: 'error', status: 404, message: 'Scheme version not found.' });
      return undefined;
    }
    getSchemeVersion(versionId)
      .then((version) => {
        if (!cancelled) setPage({ kind: 'ready', version });
      })
      .catch((error: unknown) => {
        if (!cancelled) {
          setPage({ kind: 'error', status: errorStatus(error), message: apiErrorMessage(error) });
        }
      });
    void reloadScheme(schemeId);
    return () => {
      cancelled = true;
    };
  }, [versionId, schemeId, reloadScheme]);

  const reload = useCallback(async () => {
    if (!versionId) return;
    try {
      const version = await getSchemeVersion(versionId);
      setPage({ kind: 'ready', version });
    } catch (error) {
      setActionError({ title: 'Version could not be refreshed', ...apiErrorInfo(error) });
    }
  }, [versionId]);

  async function handleActivate() {
    if (!versionId) return;
    setConfirmBusy(true);
    setActionError(null);
    setFlash(null);
    try {
      const updated = await activateSchemeVersion(versionId);
      setConfirm(null);
      setPage({ kind: 'ready', version: updated });
      setFlash(
        `Version ${updated.academic_year} · ${updated.version_label} is now active and published.`,
      );
      await reloadScheme(updated.scheme_id);
    } catch (error) {
      setConfirm(null);
      setActionError({ title: 'Activation blocked', ...apiErrorInfo(error) });
    } finally {
      setConfirmBusy(false);
    }
  }

  async function handleRetire() {
    if (!versionId) return;
    setConfirmBusy(true);
    setActionError(null);
    setFlash(null);
    try {
      const updated = await retireSchemeVersion(versionId);
      setConfirm(null);
      setPage({ kind: 'ready', version: updated });
      setFlash(`Version ${updated.academic_year} · ${updated.version_label} has been retired.`);
      await reloadScheme(updated.scheme_id);
    } catch (error) {
      setConfirm(null);
      setActionError({ title: 'Retirement failed', ...apiErrorInfo(error) });
    } finally {
      setConfirmBusy(false);
    }
  }

  async function handleToggleRow(
    resource: VersionScopedResource,
    row: { id: string; is_active: boolean },
    label: string,
  ) {
    setTogglingId(row.id);
    setActionError(null);
    setFlash(null);
    try {
      if (row.is_active) {
        await deactivateConfigRow(resource, row.id);
        setFlash(`${label} deactivated.`);
      } else {
        await updateConfigRow(resource, row.id, { is_active: true });
        setFlash(`${label} reactivated.`);
      }
      await reload();
    } catch (error) {
      setActionError({ title: 'Could not update configuration row', ...apiErrorInfo(error) });
    } finally {
      setTogglingId(null);
    }
  }

  async function handleEditorSave(value: unknown, current: EditorState) {
    if (!versionId) return;
    const payload = requireJsonObject(value);
    if (current.mode === 'workflow') {
      await replaceWorkflow(versionId, payload);
      setFlash('Workflow replaced on this draft version.');
    } else if (current.mode === 'create') {
      await createConfigRow(current.resource, versionId, payload);
      setFlash('Configuration row added.');
    } else {
      await updateConfigRow(current.resource, current.rowId, payload);
      setFlash('Configuration row saved.');
    }
    await reload();
  }

  return (
    <div className="mx-auto max-w-6xl">
      <Link to={`/admin/schemes/${schemeId ?? ''}`} className={textLinkClass}>
        ← Scheme versions
      </Link>

      <div className="mt-5" aria-live="polite" aria-busy={page.kind === 'loading'}>
        {page.kind === 'loading' && <p className="text-sm text-ink-700">Loading scheme version…</p>}

        {page.kind === 'error' && (
          <Callout tone={page.status === 404 ? 'warning' : 'danger'} title="Scheme version unavailable">
            <p>{page.message}</p>
          </Callout>
        )}

        {page.kind === 'ready' && (
          <VersionWorkspace
            version={page.version}
            scheme={scheme}
            tab={tab}
            onTabChange={setTab}
            isDraft={page.version.status === 'draft'}
            actionError={actionError}
            flash={flash}
            onDismissError={() => setActionError(null)}
            onEditDetails={() => setEditingDetails(true)}
            onActivate={() => setConfirm('activate')}
            onRetire={() => setConfirm('retire')}
            onEditRule={(rule) =>
              setEditor({
                mode: 'edit',
                resource: RESOURCES.rules,
                rowId: rule.id,
                title: `Edit rule ${rule.rule_code}`,
                description: 'Saved changes are validated against the rules engine configuration schema.',
                initialValue: editableRule(rule),
                submitLabel: 'Save rule',
              })
            }
            onToggleRule={(rule) =>
              void handleToggleRow(RESOURCES.rules, rule, `Rule ${rule.rule_code}`)
            }
            onAddRule={() =>
              setEditor({
                mode: 'create',
                resource: RESOURCES.rules,
                title: 'Add rule',
                description:
                  'Replace the template values with verified rule configuration. The server validates the payload before saving.',
                initialValue: newRuleTemplate(),
                submitLabel: 'Add rule',
              })
            }
            onEditField={(field) =>
              setEditor({
                mode: 'edit',
                resource: RESOURCES.formFields,
                rowId: field.id,
                title: `Edit form field ${field.field_key}`,
                description: 'Saved changes are validated against the form field schema.',
                initialValue: editableFormField(field),
                submitLabel: 'Save form field',
              })
            }
            onToggleField={(field) =>
              void handleToggleRow(RESOURCES.formFields, field, `Form field ${field.field_key}`)
            }
            onAddField={(applicationType) =>
              setEditor({
                mode: 'create',
                resource: RESOURCES.formFields,
                title: `Add form field (${applicationType})`,
                description:
                  'Replace the template values with the field definition. The server validates the payload before saving.',
                initialValue: newFormFieldTemplate(applicationType),
                submitLabel: 'Add form field',
              })
            }
            onEditDocument={(doc) =>
              setEditor({
                mode: 'edit',
                resource: RESOURCES.documents,
                rowId: doc.id,
                title: `Edit document requirement ${doc.slot_key}`,
                description: 'Saved changes are validated against the document requirement schema.',
                initialValue: editableDocument(doc),
                submitLabel: 'Save document requirement',
              })
            }
            onToggleDocument={(doc) =>
              void handleToggleRow(
                RESOURCES.documents,
                doc,
                `Document requirement ${doc.slot_key}`,
              )
            }
            onAddDocument={(applicationType) =>
              setEditor({
                mode: 'create',
                resource: RESOURCES.documents,
                title: `Add document requirement (${applicationType})`,
                description:
                  'Replace the template values with the document slot definition. The server validates the payload before saving.',
                initialValue: newDocumentTemplate(applicationType),
                submitLabel: 'Add document requirement',
              })
            }
            onEditBenefit={(component) =>
              setEditor({
                mode: 'edit',
                resource: RESOURCES.benefits,
                rowId: component.id,
                title: `Edit benefit component ${component.component_key}`,
                description: 'Saved changes are validated against the benefit component schema.',
                initialValue: editableBenefit(component),
                submitLabel: 'Save benefit component',
              })
            }
            onToggleBenefit={(component) =>
              void handleToggleRow(
                RESOURCES.benefits,
                component,
                `Benefit component ${component.component_key}`,
              )
            }
            onAddBenefit={() =>
              setEditor({
                mode: 'create',
                resource: RESOURCES.benefits,
                title: 'Add benefit component',
                description:
                  'Replace the template values with the benefit definition. Non-additive components are display-only and never enter simulated totals.',
                initialValue: newBenefitTemplate(),
                submitLabel: 'Add benefit component',
              })
            }
            onEditWorkflow={(version) =>
              setEditor({
                mode: 'workflow',
                title: 'Edit workflow (JSON)',
                description:
                  'Saving replaces all stages and transitions for this draft version. The server validates stage keys, terminal stages and review transitions.',
                initialValue: editableWorkflow(version),
                submitLabel: 'Replace workflow',
              })
            }
            togglingId={togglingId}
          />
        )}
      </div>

      {page.kind === 'ready' && editingDetails && (
        <EditVersionModal
          version={page.version}
          onClose={() => setEditingDetails(false)}
          onSaved={async () => {
            setFlash('Draft version details saved.');
            await reload();
          }}
        />
      )}

      {page.kind === 'ready' && editor && (
        <JsonEditModal
          title={editor.title}
          description={editor.description}
          initialValue={editor.initialValue}
          submitLabel={editor.submitLabel}
          onClose={() => setEditor(null)}
          onSave={async (value) => {
            await handleEditorSave(value, editor);
          }}
        />
      )}

      {page.kind === 'ready' && confirm === 'activate' && (
        <Modal
          open
          title="Activate version"
          description={`${page.version.academic_year} · ${page.version.version_label}`}
          onClose={() => {
            if (!confirmBusy) setConfirm(null);
          }}
          footer={
            <>
              <Button variant="secondary" onClick={() => setConfirm(null)} disabled={confirmBusy}>
                Cancel
              </Button>
              <Button loading={confirmBusy} onClick={() => void handleActivate()}>
                Activate version
              </Button>
            </>
          }
        >
          <p>
            Activating this draft publishes it on the public catalogue and to students, and retires
            any currently active version for the same scheme and academic year. Validation runs
            first: missing rules, form fields, document requirements, benefit components or an
            invalid workflow block activation and are listed afterwards.
          </p>
        </Modal>
      )}

      {page.kind === 'ready' && confirm === 'retire' && (
        <Modal
          open
          title="Retire version"
          description={`${page.version.academic_year} · ${page.version.version_label}`}
          onClose={() => {
            if (!confirmBusy) setConfirm(null);
          }}
          footer={
            <>
              <Button variant="secondary" onClick={() => setConfirm(null)} disabled={confirmBusy}>
                Cancel
              </Button>
              <Button variant="danger" loading={confirmBusy} onClick={() => void handleRetire()}>
                Retire version
              </Button>
            </>
          }
        >
          <p>
            Retiring this active version removes it from the public catalogue and from student
            discovery. Retired versions stay in history, cannot be edited or reactivated, and
            cannot be undone. Create and activate a new draft version to publish changes.
          </p>
        </Modal>
      )}
    </div>
  );
}

/* --------------------------------------------------------------------------------------- */

interface VersionWorkspaceProps {
  version: AdminSchemeVersion;
  scheme: AdminScheme | null;
  tab: TabKey;
  onTabChange: (tab: TabKey) => void;
  isDraft: boolean;
  actionError: ActionError | null;
  flash: string | null;
  onDismissError: () => void;
  onEditDetails: () => void;
  onActivate: () => void;
  onRetire: () => void;
  onEditRule: (rule: AdminRule) => void;
  onToggleRule: (rule: AdminRule) => void;
  onAddRule: () => void;
  onEditField: (field: FormFieldRow) => void;
  onToggleField: (field: FormFieldRow) => void;
  onAddField: (applicationType: 'fresh' | 'renewal') => void;
  onEditDocument: (doc: DocumentRequirementRow) => void;
  onToggleDocument: (doc: DocumentRequirementRow) => void;
  onAddDocument: (applicationType: 'fresh' | 'renewal') => void;
  onEditBenefit: (component: BenefitComponentRow) => void;
  onToggleBenefit: (component: BenefitComponentRow) => void;
  onAddBenefit: () => void;
  onEditWorkflow: (version: AdminSchemeVersion) => void;
  togglingId: string | null;
}

function VersionWorkspace({
  version,
  scheme,
  tab,
  onTabChange,
  isDraft,
  actionError,
  flash,
  onDismissError,
  onEditDetails,
  onActivate,
  onRetire,
  onEditRule,
  onToggleRule,
  onAddRule,
  onEditField,
  onToggleField,
  onAddField,
  onEditDocument,
  onToggleDocument,
  onAddDocument,
  onEditBenefit,
  onToggleBenefit,
  onAddBenefit,
  onEditWorkflow,
  togglingId,
}: VersionWorkspaceProps) {
  const tabs: Array<{ key: TabKey; label: string; count?: number }> = [
    { key: 'details', label: 'Details' },
    { key: 'rules', label: 'Rules', count: version.rules.length },
    { key: 'form-fields', label: 'Form fields', count: version.form_fields.length },
    { key: 'documents', label: 'Documents', count: version.document_requirements.length },
    { key: 'benefits', label: 'Benefits', count: version.benefit_components.length },
    { key: 'workflow', label: 'Workflow', count: version.counts.workflow_stages },
  ];
  const schemeLinkId = version.scheme_id;
  const schemeName = scheme?.name ?? version.scheme_code;

  return (
    <>
      <div className="flex flex-wrap items-start justify-between gap-4">
        <div>
          <p className="text-xs font-semibold uppercase tracking-widest text-primary-700">
            Admin · scheme version
          </p>
          <div className="mt-2 flex flex-wrap items-center gap-3">
            <h1 className="font-display text-3xl font-semibold text-ink-900">
              {version.academic_year} · {version.version_label}
            </h1>
            <VersionStatusBadge status={version.status} />
          </div>
          <p className="mt-1 text-sm text-ink-700">
            <Link to={`/admin/schemes/${schemeLinkId}`} className={textLinkClass}>
              {schemeName}
            </Link>{' '}
            · <span className="font-mono">{version.scheme_code}</span> · Version ID{' '}
            <span className="font-mono">{version.id}</span>
          </p>
        </div>
        <div className="flex flex-wrap items-center gap-2">
          {isDraft && (
            <>
              <Button variant="secondary" onClick={onEditDetails}>
                Edit draft details
              </Button>
              <Button onClick={onActivate}>Activate version</Button>
            </>
          )}
          {version.status === 'active' && (
            <Button variant="danger" onClick={onRetire}>
              Retire version
            </Button>
          )}
        </div>
      </div>

      {isDraft && (
        <Callout tone="info" title="Draft — editable" className="mt-5">
          Rows on this draft can be added, edited, deactivated or reactivated. Activate the version
          when the configuration is complete; validation errors are listed here if anything blocks
          publication.
        </Callout>
      )}
      {version.status === 'active' && (
        <Callout tone="info" title="Active — read-only snapshot" className="mt-5">
          Active versions are immutable. To change configuration, go to{' '}
          <Link to={`/admin/schemes/${schemeLinkId}`} className={textLinkClass}>
            {schemeName}
          </Link>{' '}
          and create a new draft cloned from this version.
        </Callout>
      )}
      {version.status === 'retired' && (
        <Callout tone="warning" title="Retired — read-only history" className="mt-5">
          Retired versions are archived snapshots and cannot be edited or reactivated. Create a new
          draft version to publish changes.
        </Callout>
      )}

      <div aria-live="polite" className="mt-5 space-y-3">
        {actionError && (
          <Callout tone="danger" title={actionError.title}>
            <p>{actionError.message}</p>
            {actionError.details.length > 0 && (
              <ul className="mt-2 list-disc space-y-1 pl-5 text-xs">
                {actionError.details.map((detail, index) => (
                  <li key={`${detail.field}-${index}`}>
                    {detail.field ? (
                      <>
                        <span className="font-mono">{detail.field}</span>: {detail.issue}
                      </>
                    ) : (
                      detail.issue
                    )}
                  </li>
                ))}
              </ul>
            )}
            <div className="mt-2">
              <button type="button" onClick={onDismissError} className={textLinkClass}>
                Dismiss
              </button>
            </div>
          </Callout>
        )}
        {flash && (
          <Callout tone="info" title="Saved">
            <p>{flash}</p>
          </Callout>
        )}
      </div>

      <div
        role="tablist"
        aria-label="Scheme version configuration"
        className="mt-6 flex flex-wrap gap-1 border-b border-line"
      >
        {tabs.map((item) => {
          const selected = tab === item.key;
          return (
            <button
              key={item.key}
              id={`version-tab-${item.key}`}
              type="button"
              role="tab"
              aria-selected={selected}
              aria-controls={`version-panel-${item.key}`}
              onClick={() => onTabChange(item.key)}
              className={
                selected
                  ? '-mb-px rounded-t-md border border-b-surface border-line bg-surface px-3 py-2 text-sm font-semibold text-primary-700'
                  : '-mb-px rounded-t-md border border-transparent px-3 py-2 text-sm text-ink-700 hover:bg-surface'
              }
            >
              {item.label}
              {item.count !== undefined && (
                <span className="ml-1.5 rounded-full bg-canvas px-1.5 py-0.5 text-xs font-medium text-ink-700">
                  {item.count}
                </span>
              )}
            </button>
          );
        })}
      </div>

      <div
        id={`version-panel-${tab}`}
        role="tabpanel"
        aria-labelledby={`version-tab-${tab}`}
        className="mt-5"
      >
        {tab === 'details' && <DetailsPanel version={version} />}

        {tab === 'rules' && (
          <div className="space-y-4">
            {isDraft && (
              <div className="flex justify-end">
                <Button size="sm" onClick={onAddRule}>
                  Add rule
                </Button>
              </div>
            )}
            <RulesTable
              rules={version.rules}
              canEdit={isDraft}
              onEdit={onEditRule}
              onToggle={onToggleRule}
              togglingId={togglingId}
            />
          </div>
        )}

        {tab === 'form-fields' && (
          <div className="space-y-4">
            {isDraft && (
              <div className="flex flex-wrap justify-end gap-2">
                <Button size="sm" variant="secondary" onClick={() => onAddField('fresh')}>
                  Add fresh form field
                </Button>
                <Button size="sm" variant="secondary" onClick={() => onAddField('renewal')}>
                  Add renewal form field
                </Button>
              </div>
            )}
            <FormFieldsTable
              fields={version.form_fields}
              canEdit={isDraft}
              onEdit={onEditField}
              onToggle={onToggleField}
              togglingId={togglingId}
            />
          </div>
        )}

        {tab === 'documents' && (
          <div className="space-y-4">
            {isDraft && (
              <div className="flex flex-wrap justify-end gap-2">
                <Button size="sm" variant="secondary" onClick={() => onAddDocument('fresh')}>
                  Add fresh document requirement
                </Button>
                <Button size="sm" variant="secondary" onClick={() => onAddDocument('renewal')}>
                  Add renewal document requirement
                </Button>
              </div>
            )}
            <DocumentsTable
              documents={version.document_requirements}
              canEdit={isDraft}
              onEdit={onEditDocument}
              onToggle={onToggleDocument}
              togglingId={togglingId}
            />
          </div>
        )}

        {tab === 'benefits' && (
          <div className="space-y-4">
            <Callout tone="info" title="Simulated amounts only">
              Only additive fixed-rate components enter the simulated benefit total. Reference-only,
              percentage-tier and fee-cap components are displayed for transparency but excluded
              from totals. No real payment is ever made.
            </Callout>
            {isDraft && (
              <div className="flex justify-end">
                <Button size="sm" onClick={onAddBenefit}>
                  Add benefit component
                </Button>
              </div>
            )}
            <BenefitsTable
              components={version.benefit_components}
              canEdit={isDraft}
              onEdit={onEditBenefit}
              onToggle={onToggleBenefit}
              togglingId={togglingId}
            />
          </div>
        )}

        {tab === 'workflow' && (
          <WorkflowPanels
            workflow={version.workflow}
            canEdit={isDraft}
            onEdit={() => onEditWorkflow(version)}
          />
        )}
      </div>
    </>
  );
}

/* --------------------------------------------------------------------------------------- */

function DetailsPanel({ version }: { version: AdminSchemeVersion }) {
  return (
    <div className="grid gap-5 lg:grid-cols-[minmax(0,2fr)_minmax(0,1fr)]">
      <section className="rounded-xl border border-line bg-surface shadow-card">
        <header className="flex flex-wrap items-center justify-between gap-2 border-b border-line px-5 py-4">
          <h2 className="text-base font-semibold text-ink-900">Version details</h2>
          <VersionStatusBadge status={version.status} />
        </header>
        <div className="px-5 py-4">
          <dl className="grid gap-4 text-sm sm:grid-cols-2">
            <div>
              <dt className="text-xs font-semibold uppercase tracking-wide text-ink-700">
                Academic year
              </dt>
              <dd className="mt-1 font-medium text-ink-900">{version.academic_year}</dd>
            </div>
            <div>
              <dt className="text-xs font-semibold uppercase tracking-wide text-ink-700">
                Version label
              </dt>
              <dd className="mt-1 font-medium text-ink-900">{version.version_label}</dd>
            </div>
            <div className="sm:col-span-2">
              <dt className="text-xs font-semibold uppercase tracking-wide text-ink-700">
                Guideline reference
              </dt>
              <dd className="mt-1 font-medium text-ink-900">
                {guidelineText(version.guideline_title, version.guideline_date)}
              </dd>
              {version.guideline_url && (
                <dd className="mt-1 text-xs">
                  {isHttpUrl(version.guideline_url) ? (
                    <a
                      href={version.guideline_url}
                      target="_blank"
                      rel="noreferrer"
                      className={textLinkClass}
                    >
                      {version.guideline_url}
                    </a>
                  ) : (
                    <span className="font-mono break-all">{version.guideline_url}</span>
                  )}
                </dd>
              )}
            </div>
            <div>
              <dt className="text-xs font-semibold uppercase tracking-wide text-ink-700">
                Effective from
              </dt>
              <dd className="mt-1 font-medium text-ink-900">{version.effective_from ?? '—'}</dd>
            </div>
            <div>
              <dt className="text-xs font-semibold uppercase tracking-wide text-ink-700">
                Effective to
              </dt>
              <dd className="mt-1 font-medium text-ink-900">
                {version.effective_to ?? 'Open-ended'}
              </dd>
            </div>
            <div className="sm:col-span-2">
              <dt className="text-xs font-semibold uppercase tracking-wide text-ink-700">
                Source notes
              </dt>
              <dd className="mt-1 whitespace-pre-line leading-relaxed text-ink-900">
                {version.source_notes ?? 'No source notes recorded for this version.'}
              </dd>
            </div>
            <div>
              <dt className="text-xs font-semibold uppercase tracking-wide text-ink-700">
                Created
              </dt>
              <dd className="mt-1 font-medium text-ink-900">
                {formatTimestamp(version.created_at)}
              </dd>
            </div>
            <div>
              <dt className="text-xs font-semibold uppercase tracking-wide text-ink-700">
                Activated
              </dt>
              <dd className="mt-1 font-medium text-ink-900">
                {formatTimestamp(version.activated_at)}
              </dd>
            </div>
            <div>
              <dt className="text-xs font-semibold uppercase tracking-wide text-ink-700">
                Retired
              </dt>
              <dd className="mt-1 font-medium text-ink-900">
                {formatTimestamp(version.retired_at)}
              </dd>
            </div>
          </dl>
        </div>
      </section>

      <section className="rounded-xl border border-line bg-surface shadow-card">
        <header className="border-b border-line px-5 py-4">
          <h2 className="text-base font-semibold text-ink-900">Configuration summary</h2>
        </header>
        <div className="px-5 py-4">
          <dl className="space-y-3 text-sm">
            {[
              { label: 'Rules', value: version.counts.rules },
              { label: 'Form fields', value: version.counts.form_fields },
              { label: 'Document requirements', value: version.counts.document_requirements },
              { label: 'Benefit components', value: version.counts.benefit_components },
              { label: 'Workflow stages', value: version.counts.workflow_stages },
              { label: 'Workflow transitions', value: version.counts.workflow_transitions },
            ].map((item) => (
              <div key={item.label} className="flex items-center justify-between gap-3">
                <dt className="text-ink-700">{item.label}</dt>
                <dd>
                  <Badge tone={item.value > 0 ? 'info' : 'warning'}>{item.value}</Badge>
                </dd>
              </div>
            ))}
          </dl>
          <p className="mt-4 text-xs leading-relaxed text-ink-700">
            Activation requires at least one active rule and both eligibility and renewal rule sets,
            fresh and renewal form fields, document requirements covering fresh and renewal
            applications, at least one benefit component and a valid workflow.
          </p>
        </div>
      </section>
    </div>
  );
}
