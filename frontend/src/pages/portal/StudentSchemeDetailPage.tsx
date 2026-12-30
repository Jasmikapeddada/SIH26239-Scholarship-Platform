import { useEffect, useState } from 'react';
import { Link, useParams } from 'react-router-dom';
import type {
  ApplicationType,
  DocumentRequirementRow,
  FormFieldRow,
  PublicMeta,
  PublicSchemeDetail,
  SchemeConfigResponse,
} from '../../api/types';
import { Badge, Button, Callout, Card, DataTable, type Column } from '../../components/ui';
import { getPublicMeta, getPublicScheme, getSchemeConfig } from '../../features/schemes/api';
import { SchemeStatusBadge } from '../../features/schemes/badges';
import { apiErrorInfo } from '../../features/schemes/errors';
import {
  guidelineText,
  isHttpUrl,
  requirementTypeLabel,
} from '../../features/schemes/format';
import {
  EligibilitySummary,
  PublicBenefitsTable,
  WorkflowStagesList,
} from '../../features/schemes/VersionSummarySections';
import { primaryLinkClass, textLinkClass } from '../../lib/linkStyles';

type HeaderState =
  | { kind: 'loading' }
  | { kind: 'ready'; scheme: PublicSchemeDetail; meta: PublicMeta }
  | { kind: 'error'; status: number; message: string };

type ConfigState =
  | { kind: 'idle' }
  | { kind: 'loading' }
  | { kind: 'ready'; config: SchemeConfigResponse }
  | { kind: 'error'; code: string; message: string };

const FIELD_COLUMNS: Array<Column<FormFieldRow>> = [
  {
    key: 'label',
    header: 'Field',
    render: (field) => (
      <div>
        <p className="font-medium text-ink-900">{field.label}</p>
        {field.help_text && <p className="mt-1 text-xs text-ink-700">{field.help_text}</p>}
      </div>
    ),
  },
  {
    key: 'key',
    header: 'Field key',
    render: (field) => <span className="font-mono text-xs">{field.field_key}</span>,
  },
  {
    key: 'input',
    header: 'Input type',
    render: (field) => <span className="text-xs">{field.input_type.replace(/_/g, ' ')}</span>,
  },
  {
    key: 'required',
    header: 'Required',
    render: (field) =>
      field.required ? <Badge tone="info">Required</Badge> : <Badge tone="neutral">Optional</Badge>,
  },
];

const DOCUMENT_COLUMNS: Array<Column<DocumentRequirementRow>> = [
  {
    key: 'document',
    header: 'Document',
    render: (doc) => (
      <div>
        <p className="font-medium text-ink-900">{doc.label}</p>
        {doc.description && <p className="mt-1 text-xs text-ink-700">{doc.description}</p>}
      </div>
    ),
  },
  {
    key: 'slot',
    header: 'Slot key',
    render: (doc) => <span className="font-mono text-xs">{doc.slot_key}</span>,
  },
  {
    key: 'requirement',
    header: 'Requirement',
    render: (doc) => (
      <div>
        <Badge tone={doc.requirement_type === 'mandatory' ? 'info' : 'neutral'}>
          {requirementTypeLabel(doc.requirement_type)}
        </Badge>
        {doc.requirement_type === 'conditional' && (
          <p className="mt-1 text-xs text-ink-700">Applies only when its condition is met.</p>
        )}
      </div>
    ),
  },
  {
    key: 'formats',
    header: 'Accepted formats',
    render: (doc) =>
      doc.accepted_formats.length > 0 ? (
        <span className="text-xs">{doc.accepted_formats.join(', ')}</span>
      ) : (
        '—'
      ),
  },
];

function groupFieldsBySection(fields: FormFieldRow[]): Array<{ section: string; fields: FormFieldRow[] }> {
  const groups = new Map<string, FormFieldRow[]>();
  for (const field of fields) {
    const existing = groups.get(field.section);
    if (existing) existing.push(field);
    else groups.set(field.section, [field]);
  }
  return Array.from(groups.entries()).map(([section, rows]) => ({ section, fields: rows }));
}

/** Authenticated scheme discovery detail (`/student/schemes/:code`), driven by the version config API. */
export function StudentSchemeDetailPage() {
  const { code } = useParams<{ code: string }>();
  const [header, setHeader] = useState<HeaderState>({ kind: 'loading' });
  const [academicYear, setAcademicYear] = useState('');
  const [applicationType, setApplicationType] = useState<ApplicationType>('fresh');
  const [configState, setConfigState] = useState<ConfigState>({ kind: 'idle' });

  useEffect(() => {
    let cancelled = false;
    setHeader({ kind: 'loading' });
    setConfigState({ kind: 'idle' });
    if (!code) {
      setHeader({ kind: 'error', status: 404, message: 'Scheme not found.' });
      return undefined;
    }
    Promise.all([
      getPublicScheme(code),
      getPublicMeta().catch(() => null),
    ])
      .then(([scheme, meta]) => {
        if (cancelled) return;
        setHeader({
          kind: 'ready',
          scheme,
          meta: meta ?? { academic_years: [], states: [], disclaimer: '' },
        });
        const years = (scheme.active_versions ?? []).map((version) => version.academic_year);
        const initialYear = years[0] ?? meta?.academic_years[0] ?? '';
        setAcademicYear(initialYear);
        setApplicationType('fresh');
      })
      .catch((error: unknown) => {
        if (cancelled) return;
        const info = apiErrorInfo(error);
        setHeader({
          kind: 'error',
          status: info.code === 'NOT_FOUND' ? 404 : 500,
          message: info.message,
        });
      });
    return () => {
      cancelled = true;
    };
  }, [code]);

  const schemeIsActive = header.kind === 'ready' && header.scheme.status === 'active';

  useEffect(() => {
    if (!code || !schemeIsActive || !academicYear) {
      setConfigState({ kind: 'idle' });
      return undefined;
    }
    let cancelled = false;
    setConfigState({ kind: 'loading' });
    getSchemeConfig(code, { academic_year: academicYear, application_type: applicationType })
      .then((config) => {
        if (!cancelled) setConfigState({ kind: 'ready', config });
      })
      .catch((error: unknown) => {
        if (cancelled) return;
        const info = apiErrorInfo(error);
        setConfigState({ kind: 'error', code: info.code, message: info.message });
      });
    return () => {
      cancelled = true;
    };
  }, [code, schemeIsActive, academicYear, applicationType]);

  return (
    <div className="mx-auto max-w-5xl">
      <Link to="/student/schemes" className={textLinkClass}>
        ← All schemes
      </Link>

      <div className="mt-6" aria-live="polite" aria-busy={header.kind === 'loading'}>
        {header.kind === 'loading' && <p className="text-sm text-ink-700">Loading scheme…</p>}

        {header.kind === 'error' && (
          <Callout tone={header.status === 404 ? 'warning' : 'danger'} title="Scheme unavailable">
            <p>{header.message}</p>
          </Callout>
        )}

        {header.kind === 'ready' && !schemeIsActive && (
          <div>
            <div className="flex flex-wrap items-center gap-3">
              <h1 className="font-display text-3xl font-semibold text-ink-900">
                {header.scheme.name}
              </h1>
              <SchemeStatusBadge status={header.scheme.status} />
            </div>
            <Callout
              tone="warning"
              title={
                header.scheme.status === 'research_pending'
                  ? 'Research pending — not open for applications'
                  : 'Not open for applications'
              }
              className="mt-6"
            >
              <p>
                {header.scheme.catalogue_note ??
                  'No verified official guideline has been configured for this entry.'}
              </p>
              <p className="mt-2 text-xs">
                No eligibility rules, form fields, benefit rates or document checklist are shown
                because verified guidelines have not been sourced for this scheme.
              </p>
            </Callout>
          </div>
        )}

        {header.kind === 'ready' && schemeIsActive && (
          <ActiveSchemeDiscovery
            code={code ?? header.scheme.code}
            scheme={header.scheme}
            meta={header.meta}
            academicYear={academicYear}
            onAcademicYearChange={setAcademicYear}
            applicationType={applicationType}
            onApplicationTypeChange={setApplicationType}
            configState={configState}
          />
        )}
      </div>
    </div>
  );
}

interface ActiveSchemeDiscoveryProps {
  code: string;
  scheme: PublicSchemeDetail;
  meta: PublicMeta;
  academicYear: string;
  onAcademicYearChange: (year: string) => void;
  applicationType: ApplicationType;
  onApplicationTypeChange: (type: ApplicationType) => void;
  configState: ConfigState;
}

function ActiveSchemeDiscovery({
  code,
  scheme,
  meta,
  academicYear,
  onAcademicYearChange,
  applicationType,
  onApplicationTypeChange,
  configState,
}: ActiveSchemeDiscoveryProps) {
  const yearOptions = Array.from(
    new Set([
      ...(scheme.active_versions ?? []).map((version) => version.academic_year),
      ...meta.academic_years,
      ...(academicYear ? [academicYear] : []),
    ]),
  ).sort((a, b) => b.localeCompare(a));

  const config = configState.kind === 'ready' ? configState.config : null;
  const publicVersion = config
    ? (scheme.active_versions ?? []).find(
        (version) =>
          version.academic_year === config.academic_year &&
          version.version_label === config.version_label,
      ) ?? (scheme.active_versions ?? []).find((version) => version.academic_year === config.academic_year)
    : undefined;

  return (
    <div>
      <div className="flex flex-wrap items-center gap-3">
        <h1 className="font-display text-3xl font-semibold text-ink-900">{scheme.name}</h1>
        <SchemeStatusBadge status={scheme.status} />
      </div>
      {scheme.short_name && (
        <p className="mt-1 text-sm text-ink-700">
          {scheme.short_name} · <span className="font-mono">{code}</span>
        </p>
      )}
      {scheme.description && (
        <p className="mt-3 max-w-3xl text-base leading-relaxed text-ink-700">{scheme.description}</p>
      )}

      <Callout tone="prototype" title="Information only — not an eligibility decision" className="mt-6">
        <p>
          This page shows what the scheme asks for. Authorised officers decide every application and
          no payment is ever made in this prototype.
        </p>
      </Callout>
      <Link
        to={`/student/apply?scheme=${encodeURIComponent(code)}&type=${applicationType}`}
        className={`${primaryLinkClass} mt-4`}
      >
        Check eligibility and apply
      </Link>

      <Card title="View configuration" className="mt-6">
        <div className="flex flex-wrap items-end gap-4">
          <label className="flex min-w-48 flex-col gap-1.5 text-sm font-medium text-ink-900">
            Academic year
            <select
              value={academicYear}
              onChange={(event) => onAcademicYearChange(event.target.value)}
              className="h-10 rounded-md border border-line bg-surface px-3 text-sm text-ink-900 focus:border-primary-600"
            >
              {yearOptions.map((year) => (
                <option key={year} value={year}>
                  {year}
                </option>
              ))}
            </select>
          </label>
          <div className="flex flex-col gap-1.5">
            <span id="application-type-label" className="text-sm font-medium text-ink-900">
              Application type
            </span>
            <div role="group" aria-labelledby="application-type-label" className="flex gap-2">
              {(['fresh', 'renewal'] as ApplicationType[]).map((type) => (
                <Button
                  key={type}
                  size="sm"
                  variant={applicationType === type ? 'primary' : 'secondary'}
                  aria-pressed={applicationType === type}
                  onClick={() => onApplicationTypeChange(type)}
                >
                  {type === 'fresh' ? 'Fresh application' : 'Renewal application'}
                </Button>
              ))}
            </div>
          </div>
        </div>
      </Card>

      <div className="mt-6 space-y-6" aria-live="polite" aria-busy={configState.kind === 'loading'}>
        {configState.kind === 'loading' && (
          <p className="text-sm text-ink-700">Loading scheme configuration…</p>
        )}

        {configState.kind === 'idle' && !academicYear && (
          <Callout tone="warning" title="No active academic year">
            No active configuration year is available for this scheme yet.
          </Callout>
        )}

        {configState.kind === 'error' && (
          <Callout
            tone={configState.code === 'SCHEME_NOT_OPEN' || configState.code === 'NOT_FOUND' ? 'warning' : 'danger'}
            title="Configuration unavailable"
          >
            <p>{configState.message}</p>
          </Callout>
        )}

        {config && (
          <>
            <Card
              title={`${config.academic_year} · ${config.version_label}`}
              description={guidelineText(config.guideline.title, config.guideline.date)}
            >
              <div className="flex flex-wrap items-center gap-2 text-sm text-ink-700">
                <Badge tone="success">Active version</Badge>
                <span>
                  {config.scheme.short_name} · <span className="font-mono">{config.scheme.code}</span>
                </span>
                {isHttpUrl(config.guideline.url) && (
                  <a
                    href={config.guideline.url}
                    target="_blank"
                    rel="noreferrer"
                    className={textLinkClass}
                  >
                    Open guideline source
                  </a>
                )}
              </div>
              <Callout tone="info" title="Guideline currency and provenance" className="mt-4">
                These details come from the versioned scheme configuration. Guideline currency is not
                guaranteed for the current year: verify applicability against the latest official
                notification. Subject to verification against current official notifications.
                {config.source_notes && (
                  <span className="mt-1 block text-xs leading-relaxed text-ink-700">
                    Configuration notes: {config.source_notes}
                  </span>
                )}
              </Callout>
            </Card>

            <Card title="Eligibility summary" description="High-level conditions, without scoring logic.">
              {publicVersion ? (
                <EligibilitySummary rules={publicVersion.eligibility_summary} />
              ) : (
                <p className="text-sm text-ink-700">
                  Eligibility rules for this configuration year are not available in the public summary.
                </p>
              )}
            </Card>

            <Card
              title={`Application form fields — ${applicationType === 'fresh' ? 'fresh' : 'renewal'} (${config.form_fields.length})`}
              description="The questions you will answer when you apply."
            >
              {config.form_fields.length === 0 ? (
                <p className="text-sm text-ink-700">No form fields are configured for this application type.</p>
              ) : (
                <div className="space-y-5">
                  {groupFieldsBySection(config.form_fields).map((group) => (
                    <div key={group.section}>
                      <h3 className="mb-2 text-sm font-semibold text-ink-900">{group.section}</h3>
                      <DataTable
                        caption={`${group.section} fields for ${applicationType} applications`}
                        columns={FIELD_COLUMNS}
                        rows={group.fields}
                        rowKey={(field) => field.id}
                      />
                    </div>
                  ))}
                </div>
              )}
            </Card>

            <Card
              title={`Document checklist (${config.document_requirements.length})`}
              description="Keep these documents ready. Conditional slots apply only when their condition is met."
            >
              <DataTable
                caption={`Document checklist for ${applicationType} applications`}
                columns={DOCUMENT_COLUMNS}
                rows={config.document_requirements}
                rowKey={(doc) => doc.id}
                emptyTitle="No documents listed"
                emptyDescription="No document requirements are configured for this application type."
              />
            </Card>

            <Card title="Benefits (display only)">
              <PublicBenefitsTable benefits={config.benefit_components} />
            </Card>

            <Card title="Review workflow" description="Stages an application passes through after submission.">
              <WorkflowStagesList stages={config.workflow_summary} />
            </Card>
          </>
        )}
      </div>
    </div>
  );
}
