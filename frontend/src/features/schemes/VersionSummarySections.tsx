import type {
  PublicBenefitSummary,
  PublicRuleSummary,
  WorkflowStageSummary,
} from '../../api/types';
import { Badge, Callout, DataTable, type Column } from '../../components/ui';
import {
  calcKindLabel,
  formatAmount,
  formatMonths,
  publicBenefitTreatment,
  severityLabel,
} from './format';

/** Verified high-level eligibility summary grouped by rule set; never exposes engine internals. */
export function EligibilitySummary({ rules }: { rules: PublicRuleSummary[] }) {
  if (rules.length === 0) {
    return (
      <p className="text-sm text-ink-700">
        No eligibility rules have been published for this configuration yet.
      </p>
    );
  }
  const groups: Array<{ key: string; title: string }> = [
    { key: 'eligibility', title: 'Eligibility rules' },
    { key: 'renewal', title: 'Renewal rules' },
  ];
  const columns: Array<Column<PublicRuleSummary>> = [
    { key: 'code', header: 'Code', render: (rule) => <span className="font-mono text-xs">{rule.rule_code}</span> },
    {
      key: 'rule',
      header: 'Rule',
      render: (rule) => (
        <div>
          <p className="font-medium text-ink-900">{rule.name}</p>
          {rule.description && <p className="mt-1 text-xs text-ink-700">{rule.description}</p>}
        </div>
      ),
    },
    {
      key: 'severity',
      header: 'Type',
      render: (rule) => <Badge tone={rule.severity === 'mandatory' ? 'info' : 'neutral'}>{severityLabel(rule.severity)}</Badge>,
    },
    {
      key: 'source',
      header: 'Source',
      className: 'max-w-xs text-xs',
      render: (rule) => rule.source_reference ?? '—',
    },
  ];
  return (
    <div className="space-y-5">
      {groups.map((group) => {
        const rows = rules.filter((rule) => rule.rule_set === group.key);
        if (rows.length === 0) return null;
        return (
          <div key={group.key}>
            <h4 className="mb-2 text-sm font-semibold text-ink-900">
              {group.title} ({rows.length})
            </h4>
            <DataTable
              caption={group.title}
              columns={columns}
              rows={rows}
              rowKey={(rule) => rule.rule_code}
            />
          </div>
        );
      })}
    </div>
  );
}

/** Display-only benefit table: totals are simulated and reference-only lines never add up. */
export function PublicBenefitsTable({ benefits }: { benefits: PublicBenefitSummary[] }) {
  if (benefits.length === 0) {
    return <p className="text-sm text-ink-700">No benefit components are configured for this version.</p>;
  }
  const columns: Array<Column<PublicBenefitSummary>> = [
    {
      key: 'benefit',
      header: 'Benefit',
      render: (row) => (
        <div>
          <p className="font-medium text-ink-900">{row.label}</p>
          <p className="font-mono text-xs text-ink-700">{row.component_key}</p>
        </div>
      ),
    },
    {
      key: 'kind',
      header: 'Type',
      render: (row) => (
        <div>
          <p>{calcKindLabel(row.calc_kind)}</p>
          <p className="mt-1 text-xs text-ink-700">{publicBenefitTreatment(row.calc_kind)}</p>
        </div>
      ),
    },
    {
      key: 'rate',
      header: 'Configured rate',
      render: (row) => formatAmount(row.rate),
    },
    {
      key: 'months',
      header: 'Months',
      render: (row) => formatMonths(row.months),
    },
    {
      key: 'note',
      header: 'Reference note',
      className: 'max-w-xs text-xs',
      render: (row) => row.reference_note ?? '—',
    },
    {
      key: 'source',
      header: 'Source',
      className: 'max-w-xs text-xs',
      render: (row) => row.source_reference ?? '—',
    },
  ];
  return (
    <div className="space-y-3">
      <Callout tone="info" title="Display only — simulated amounts">
        Rates are shown as configured from the cited guideline. This academic prototype does not
        disburse money or determine entitlements; reference-only, percentage-tier and fee-cap lines
        are excluded from simulated totals.
      </Callout>
      <DataTable
        caption="Benefit components (display only)"
        columns={columns}
        rows={benefits}
        rowKey={(row) => row.component_key}
      />
    </div>
  );
}

/** Ordered workflow stages for a version. */
export function WorkflowStagesList({ stages }: { stages: WorkflowStageSummary[] }) {
  if (stages.length === 0) {
    return <p className="text-sm text-ink-700">No workflow stages are configured for this version.</p>;
  }
  return (
    <ol className="flex flex-wrap items-center gap-2 text-sm">
      {[...stages]
        .sort((a, b) => a.sequence - b.sequence)
        .map((stage, index) => (
          <li key={stage.stage_key} className="flex items-center gap-2">
            <span className="inline-flex items-center gap-2 rounded-full border border-line bg-canvas px-3 py-1">
              <span className="font-mono text-xs text-ink-700">{index + 1}</span>
              <span className="font-medium text-ink-900">{stage.label}</span>
            </span>
            {index < stages.length - 1 && (
              <span aria-hidden="true" className="text-ink-400">
                →
              </span>
            )}
          </li>
        ))}
    </ol>
  );
}
