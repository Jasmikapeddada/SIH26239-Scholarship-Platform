import { useEffect, useState } from 'react';
import { Link, useParams } from 'react-router-dom';
import type { PublicDocumentSummary, PublicSchemeDetail, PublicVersionSummary } from '../../api/types';
import { PROTOTYPE_DISCLAIMER } from '../../components/layout/PublicLayout';
import { Badge, Callout, Card } from '../../components/ui';
import { useAuth } from '../../features/auth/auth-context';
import { getPublicScheme } from '../../features/schemes/api';
import { SchemeStatusBadge } from '../../features/schemes/badges';
import { apiErrorInfo } from '../../features/schemes/errors';
import { guidelineText, isHttpUrl, requirementTypeLabel } from '../../features/schemes/format';
import {
  EligibilitySummary,
  PublicBenefitsTable,
  WorkflowStagesList,
} from '../../features/schemes/VersionSummarySections';
import { primaryLinkClass, secondaryLinkClass, textLinkClass } from '../../lib/linkStyles';

type State =
  | { kind: 'loading' }
  | { kind: 'ready'; scheme: PublicSchemeDetail }
  | { kind: 'error'; status: number; message: string };

function DocumentList({ documents }: { documents: PublicDocumentSummary[] }) {
  if (documents.length === 0) {
    return <p className="text-sm text-ink-700">No documents are listed for this application type.</p>;
  }
  return (
    <ul className="space-y-2">
      {documents.map((doc) => (
        <li key={doc.slot_key} className="rounded-md border border-line bg-canvas px-3 py-2">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <p className="text-sm font-medium text-ink-900">{doc.label}</p>
            <Badge tone={doc.requirement_type === 'mandatory' ? 'info' : 'neutral'}>
              {requirementTypeLabel(doc.requirement_type)}
            </Badge>
          </div>
          <p className="mt-1 font-mono text-xs text-ink-700">{doc.slot_key}</p>
          {doc.description && <p className="mt-1 text-xs leading-relaxed text-ink-700">{doc.description}</p>}
          {doc.accepted_formats.length > 0 && (
            <p className="mt-1 text-xs text-ink-700">
              Accepted formats: {doc.accepted_formats.join(', ')}
            </p>
          )}
        </li>
      ))}
    </ul>
  );
}

function VersionDetail({ version }: { version: PublicVersionSummary }) {
  return (
    <Card
      title={`${version.academic_year} · ${version.version_label}`}
      description={guidelineText(version.guideline_title, version.guideline_date)}
      footer={
        <p className="text-xs text-ink-700">
          Subject to verification against current official notifications. Configuration version ID:{' '}
          <span className="font-mono">{version.id}</span>
        </p>
      }
    >
      <div className="space-y-5">
        <div className="flex flex-wrap items-center gap-2 text-sm text-ink-700">
          <Badge tone="success">Active configuration</Badge>
          {(version.effective_from || version.effective_to) && (
            <span>
              Effective {version.effective_from ?? '—'} to {version.effective_to ?? 'open-ended'}
            </span>
          )}
          {isHttpUrl(version.guideline_url) && (
            <a
              href={version.guideline_url}
              target="_blank"
              rel="noreferrer"
              className={textLinkClass}
            >
              Open guideline source
            </a>
          )}
        </div>

        <Callout tone="info" title="Guideline currency and provenance">
          This summary is generated from the seeded scheme configuration, which cites the guideline
          above. Guideline currency is not guaranteed for the current year: verify applicability
          against the latest official notification before applying.
          {version.source_notes && (
            <span className="mt-1 block text-xs leading-relaxed text-ink-700">
              Configuration notes: {version.source_notes}
            </span>
          )}
        </Callout>

        <section aria-labelledby={`eligibility-${version.id}`}>
          <h3 id={`eligibility-${version.id}`} className="text-base font-semibold text-ink-900">
            Eligibility summary
          </h3>
          <p className="mt-1 text-sm text-ink-700">
            High-level conditions listed for transparency. A preliminary eligibility check is not
            available yet; authorised officers decide every application.
          </p>
          <div className="mt-3">
            <EligibilitySummary rules={version.eligibility_summary} />
          </div>
        </section>

        <section aria-labelledby={`benefits-${version.id}`}>
          <h3 id={`benefits-${version.id}`} className="text-base font-semibold text-ink-900">
            Benefits (display only)
          </h3>
          <div className="mt-3">
            <PublicBenefitsTable benefits={version.benefits_summary} />
          </div>
        </section>

        <section aria-labelledby={`documents-${version.id}`}>
          <h3 id={`documents-${version.id}`} className="text-base font-semibold text-ink-900">
            Document checklist
          </h3>
          <p className="mt-1 text-sm text-ink-700">
            Keep these documents ready. Conditional documents apply only when the stated condition is
            met.
          </p>
          <div className="mt-3 grid gap-5 md:grid-cols-2">
            <div>
              <h4 className="mb-2 text-sm font-semibold text-ink-900">
                Fresh applications ({version.document_checklist.fresh.length})
              </h4>
              <DocumentList documents={version.document_checklist.fresh} />
            </div>
            <div>
              <h4 className="mb-2 text-sm font-semibold text-ink-900">
                Renewal applications ({version.document_checklist.renewal.length})
              </h4>
              <DocumentList documents={version.document_checklist.renewal} />
            </div>
          </div>
        </section>

        <section aria-labelledby={`workflow-${version.id}`}>
          <h3 id={`workflow-${version.id}`} className="text-base font-semibold text-ink-900">
            Review workflow
          </h3>
          <div className="mt-3">
            <WorkflowStagesList stages={version.workflow_summary} />
          </div>
        </section>
      </div>
    </Card>
  );
}

/** Public scheme detail (`/schemes/:code`): active summary or research-pending note. */
export function SchemeDetailPage() {
  const { code } = useParams<{ code: string }>();
  const { user } = useAuth();
  const [state, setState] = useState<State>({ kind: 'loading' });

  useEffect(() => {
    let cancelled = false;
    setState({ kind: 'loading' });
    if (!code) {
      setState({ kind: 'error', status: 404, message: 'Scheme not found.' });
      return undefined;
    }
    getPublicScheme(code)
      .then((scheme) => {
        if (!cancelled) setState({ kind: 'ready', scheme });
      })
      .catch((error: unknown) => {
        if (cancelled) return;
        const info = apiErrorInfo(error);
        setState({
          kind: 'error',
          status: info.code === 'NOT_FOUND' ? 404 : 500,
          message: info.message,
        });
      });
    return () => {
      cancelled = true;
    };
  }, [code]);

  return (
    <section className="mx-auto max-w-5xl px-4 py-10 sm:px-6">
      <Link to="/schemes" className={textLinkClass}>
        ← All schemes
      </Link>

      <div className="mt-6" aria-live="polite" aria-busy={state.kind === 'loading'}>
        {state.kind === 'loading' && <p className="text-sm text-ink-700">Loading scheme details…</p>}

        {state.kind === 'error' && (
          <Callout tone={state.status === 404 ? 'warning' : 'danger'} title="Scheme details unavailable">
            <p>{state.message}</p>
            <Link to="/schemes" className={`${secondaryLinkClass} mt-3`}>
              Back to the scheme catalogue
            </Link>
          </Callout>
        )}

        {state.kind === 'ready' && <SchemeDetailBody scheme={state.scheme} isStudent={Boolean(user?.roles.includes('STUDENT'))} />}
      </div>
    </section>
  );
}

function SchemeDetailBody({ scheme, isStudent }: { scheme: PublicSchemeDetail; isStudent: boolean }) {
  if (scheme.status !== 'active') {
    const pending = scheme.status === 'research_pending';
    return (
      <div className="mt-4">
        <div className="flex flex-wrap items-center gap-3">
          <h1 className="font-display text-3xl font-semibold text-ink-900 sm:text-4xl">{scheme.name}</h1>
          <SchemeStatusBadge status={scheme.status} />
        </div>
        <Callout
          tone="warning"
          title={pending ? 'Research pending — not open for applications' : 'Not open for applications'}
          className="mt-6"
        >
          <p>
            {scheme.catalogue_note ??
              'No verified official guideline has been configured for this entry. No eligibility rules, benefit rates or dates are shown because none have been sourced.'}
          </p>
          <p className="mt-2 text-xs">
            This entry appears only as a catalogue record until verified official guidelines are
            sourced and an administrator activates a versioned configuration.
          </p>
        </Callout>
        <Link to="/schemes" className={`${secondaryLinkClass} mt-6`}>
          Back to the scheme catalogue
        </Link>
      </div>
    );
  }

  const versions = scheme.active_versions ?? [];
  return (
    <div className="mt-4">
      <div className="flex flex-wrap items-center gap-3">
        <h1 className="font-display text-3xl font-semibold text-ink-900 sm:text-4xl">{scheme.name}</h1>
        <SchemeStatusBadge status={scheme.status} />
      </div>
      {scheme.short_name && (
        <p className="mt-1 text-sm text-ink-700">
          {scheme.short_name} · <span className="font-mono">{scheme.code}</span>
        </p>
      )}
      {scheme.description && (
        <p className="mt-3 max-w-3xl text-base leading-relaxed text-ink-700">{scheme.description}</p>
      )}
      <dl className="mt-4 grid gap-3 text-sm sm:grid-cols-3">
        <div>
          <dt className="text-xs font-semibold uppercase tracking-wide text-ink-700">Ministry</dt>
          <dd className="mt-0.5 font-medium text-ink-900">{scheme.ministry ?? '—'}</dd>
        </div>
        <div>
          <dt className="text-xs font-semibold uppercase tracking-wide text-ink-700">Academic level</dt>
          <dd className="mt-0.5 font-medium text-ink-900">{scheme.academic_level ?? '—'}</dd>
        </div>
        <div>
          <dt className="text-xs font-semibold uppercase tracking-wide text-ink-700">Scheme type</dt>
          <dd className="mt-0.5 font-medium text-ink-900">{scheme.scheme_type ?? '—'}</dd>
        </div>
      </dl>

      <Callout tone="prototype" title="Apply in the student portal" className="mt-6">
        <p>
          Sign in as a student to check the conditions against your profile and apply. Benefit
          amounts are for display only and are never paid.
        </p>
        {isStudent ? (
          <Link to={`/student/schemes/${scheme.code}`} className={`${primaryLinkClass} mt-3`}>
            Open in the student portal
          </Link>
        ) : (
          <Link to="/login/student" className={`${primaryLinkClass} mt-3`}>
            Student sign in to explore
          </Link>
        )}
      </Callout>

      <div className="mt-8 space-y-6">
        {versions.length === 0 && (
          <Callout tone="warning" title="No active configuration">
            This scheme is marked active but has no active configuration version yet.
          </Callout>
        )}
        {versions.map((version) => (
          <VersionDetail key={version.id} version={version} />
        ))}
      </div>

      <p className="mt-6 text-xs leading-relaxed text-ink-700">
        {scheme.disclaimer ?? PROTOTYPE_DISCLAIMER}
      </p>
    </div>
  );
}
