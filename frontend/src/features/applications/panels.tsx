import { Link } from 'react-router-dom';
import { Badge, Callout, SimulatedBadge, type BadgeTone } from '../../components/ui';
import { formatAmount, formatTimestamp } from '../schemes/format';
import type {
  ApplicationDetail,
  ApplicationSummary,
  Evaluation,
  EvaluationResult,
  TimelineItem,
} from './api';
import { statusInfo, SUMMARY, typeLabel } from './format';

export function StatusBadge({ status }: { status: string }) {
  const info = statusInfo(status);
  return (
    <Badge tone={info.tone} srLabel="Application status">
      {info.label}
    </Badge>
  );
}

export function ApplicationCards({ items }: { items: ApplicationSummary[] }) {
  return (
    <ul className="space-y-3">
      {items.map((item) => (
        <li key={item.id}>
          <Link
            to={`/student/applications/${item.id}`}
            className="block rounded-xl border border-line bg-surface px-5 py-4 shadow-card hover:border-primary-600"
          >
            <span className="flex flex-wrap items-center justify-between gap-2">
              <span className="font-semibold text-ink-900">{item.scheme.short_name}</span>
              <StatusBadge status={item.status} />
            </span>
            <span className="mt-1 block text-sm text-ink-700">
              {typeLabel(item.application_type)} · {item.academic_year}
              {item.application_no && (
                <>
                  {' · '}
                  <span className="font-mono">{item.application_no}</span>
                </>
              )}
            </span>
            <span className="mt-1 block text-sm text-ink-700">
              {statusInfo(item.status).next} Updated {formatTimestamp(item.updated_at)}.
            </span>
          </Link>
        </li>
      ))}
    </ul>
  );
}

function outcomeBadge(row: EvaluationResult): { label: string; tone: BadgeTone } {
  if (row.outcome === 'PASS') return { label: 'Condition met', tone: 'success' };
  if (row.outcome === 'FAIL') return { label: 'Not met', tone: 'danger' };
  if (row.outcome === 'MISSING_INFORMATION') {
    return { label: 'Your information needed', tone: 'warning' };
  }
  if (row.checked_by === 'documents') return { label: 'Checked from document', tone: 'neutral' };
  return { label: 'Officer will check', tone: 'info' };
}

const ORDER = ['Not met', 'Your information needed', 'Officer will check', 'Checked from document'];

export function EligibilityPanel({ evaluation }: { evaluation: Evaluation }) {
  const summary = SUMMARY[evaluation.summary];
  const rows = evaluation.results
    .filter((row) => row.outcome !== 'NOT_APPLICABLE')
    .map((row) => ({ row, badge: outcomeBadge(row) }))
    .sort((a, b) => {
      const rank = (label: string) => (ORDER.indexOf(label) + ORDER.length + 1) % (ORDER.length + 1);
      return rank(a.badge.label) - rank(b.badge.label);
    });
  return (
    <div>
      <Callout tone={summary.tone} title={summary.title}>
        {summary.text}
      </Callout>
      <ul className="mt-4 divide-y divide-line rounded-xl border border-line bg-surface">
        {rows.map(({ row, badge }) => (
          <li key={row.rule_code} className="px-4 py-3 text-sm">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <span className="font-medium text-ink-900">{row.name}</span>
              <Badge tone={badge.tone}>{badge.label}</Badge>
            </div>
            {row.message !== 'Condition met.' && <p className="mt-1 text-ink-700">{row.message}</p>}
            {row.source_reference && (
              <p className="mt-1 text-xs text-ink-700">Source: {row.source_reference}</p>
            )}
          </li>
        ))}
      </ul>
      <p className="mt-3 text-xs text-ink-700">{evaluation.disclaimer}</p>
    </div>
  );
}

export function BenefitPanel({ estimate }: { estimate: ApplicationDetail['benefit_estimate'] }) {
  return (
    <div>
      <SimulatedBadge />
      <p className="mt-3 text-sm text-ink-700">
        Estimated yearly total from your answers:{' '}
        <strong className="text-ink-900">{formatAmount(estimate.simulated_total)}</strong>
      </p>
      <ul className="mt-3 divide-y divide-line text-sm">
        {estimate.lines.map((line) => (
          <li key={line.label} className="py-2">
            <div className="flex justify-between gap-4">
              <span className="text-ink-900">{line.label}</span>
              <span className="shrink-0 text-ink-900">
                {line.amount === null ? 'Not in total' : formatAmount(line.amount)}
              </span>
            </div>
            {line.note && <p className="text-xs text-ink-700">{line.note}</p>}
          </li>
        ))}
      </ul>
    </div>
  );
}

const ACTIONS: Record<string, string> = {
  create_draft: 'Application started',
  submit: 'Application submitted',
  withdraw: 'Application withdrawn',
};

export function Timeline({ items }: { items: TimelineItem[] }) {
  return (
    <ol className="space-y-4 border-l-2 border-line pl-5">
      {items.map((item) => (
        <li key={item.id} className="text-sm">
          <p className="font-medium text-ink-900">
            {ACTIONS[item.action ?? ''] ?? statusInfo(item.to_status).label}
          </p>
          <p className="text-xs text-ink-700">{formatTimestamp(item.created_at)}</p>
          {item.reason && <p className="mt-1 text-ink-700">Reason: {item.reason}</p>}
          {item.remarks && <p className="mt-1 text-ink-700">{item.remarks}</p>}
        </li>
      ))}
    </ol>
  );
}
