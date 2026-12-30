/** Display labels and formatting helpers for scheme configuration screens (Phase 4). */

import type { BadgeTone } from '../../components/ui';
import type {
  AdminRule,
  AdminScheme,
  AdminSchemeVersion,
  BenefitComponentRow,
  DocumentRequirementRow,
  FormFieldRow,
  PublicSchemeSummary,
  SchemeVersionSummary,
} from '../../api/types';

export const SCHEME_STATUS_LABELS: Record<string, string> = {
  active: 'Active',
  research_pending: 'Research pending',
  inactive: 'Inactive',
};

export function schemeStatusLabel(status: string): string {
  return SCHEME_STATUS_LABELS[status] ?? status;
}

export function schemeStatusTone(status: string): BadgeTone {
  if (status === 'active') return 'success';
  if (status === 'research_pending') return 'warning';
  return 'neutral';
}

export const VERSION_STATUS_LABELS: Record<string, string> = {
  draft: 'Draft',
  active: 'Active',
  retired: 'Retired',
};

export function versionStatusLabel(status: string): string {
  return VERSION_STATUS_LABELS[status] ?? status;
}

export function versionStatusTone(status: string): BadgeTone {
  if (status === 'active') return 'success';
  if (status === 'draft') return 'info';
  return 'neutral';
}

export const RULE_SET_LABELS: Record<string, string> = {
  eligibility: 'Eligibility',
  renewal: 'Renewal',
};

export const SEVERITY_LABELS: Record<string, string> = {
  mandatory: 'Mandatory',
  conditional: 'Conditional',
  informational: 'Informational',
  not_evaluated: 'Not evaluated',
  exception: 'Exception',
};

export const FAILURE_RESULT_LABELS: Record<string, string> = {
  fail: 'Fail',
  manual_review: 'Manual review',
  missing_information: 'Missing information',
  not_applicable: 'Not applicable',
};

export const REQUIREMENT_TYPE_LABELS: Record<string, string> = {
  mandatory: 'Mandatory',
  conditional: 'Conditional',
  informational: 'Informational',
};

export const CALC_KIND_LABELS: Record<string, string> = {
  per_month_fixed: 'Per month (fixed)',
  per_year_fixed: 'Per year (fixed)',
  reference_only: 'Reference only',
  percent_tier: 'Percentage tier',
  fee_cap_reference: 'Fee cap (reference)',
};

export function calcKindLabel(kind: string): string {
  return CALC_KIND_LABELS[kind] ?? kind;
}

export function severityLabel(severity: string): string {
  return SEVERITY_LABELS[severity] ?? severity;
}

export function failureResultLabel(result: string | null): string {
  if (!result) return '—';
  return FAILURE_RESULT_LABELS[result] ?? result;
}

/** True when the benefits engine adds a component's fixed rate into the simulated total. */
export function isAdditiveFixed(component: Pick<BenefitComponentRow, 'calc_kind' | 'is_additive'>): boolean {
  return (
    component.is_additive &&
    (component.calc_kind === 'per_month_fixed' || component.calc_kind === 'per_year_fixed')
  );
}

export function adminBenefitTreatment(
  component: Pick<BenefitComponentRow, 'calc_kind' | 'is_additive'>,
): string {
  if (isAdditiveFixed(component)) return 'Included in simulated total';
  if (component.calc_kind === 'per_month_fixed' || component.calc_kind === 'per_year_fixed') {
    return 'Not added to total';
  }
  return 'Reference only — not added to total';
}

/** Public benefit payload omits the additive flag; describe fixed vs reference kinds honestly. */
export function publicBenefitTreatment(kind: string): string {
  if (kind === 'reference_only') return 'Reference only — not added to totals';
  if (kind === 'percent_tier') return 'Percentage tier — reference only';
  if (kind === 'fee_cap_reference') return 'Fee cap — reference only';
  return 'Fixed amount — simulated calculation only';
}

export function formatAmount(value: string | number | null | undefined): string {
  if (value === null || value === undefined || value === '') return '—';
  const numeric = typeof value === 'number' ? value : Number(value);
  if (!Number.isFinite(numeric)) return String(value);
  return `₹${numeric.toLocaleString('en-IN', { maximumFractionDigits: 2 })}`;
}

export function formatMonths(value: string | number | null | undefined): string {
  if (value === null || value === undefined || value === '') return '—';
  const numeric = typeof value === 'number' ? value : Number(value);
  if (!Number.isFinite(numeric)) return String(value);
  return Number.isInteger(numeric) ? String(numeric) : numeric.toFixed(1);
}

export function formatTimestamp(value: string | null | undefined): string {
  if (!value) return '—';
  const parsed = new Date(value);
  if (Number.isNaN(parsed.getTime())) return value;
  return parsed.toLocaleString('en-GB', {
    day: '2-digit',
    month: 'short',
    year: 'numeric',
    hour: '2-digit',
    minute: '2-digit',
  });
}

export function isHttpUrl(value: string | null | undefined): value is string {
  return typeof value === 'string' && /^https?:\/\//i.test(value);
}

export function guidelineText(
  title: string | null | undefined,
  date: string | null | undefined,
): string {
  if (title && date) return `${title} (${date})`;
  if (title) return title;
  if (date) return `Guideline dated ${date}`;
  return 'Guideline reference not yet recorded.';
}

/** Human-readable summary of a field's expected value for configuration tables. */
export function displayExpectedValue(value: unknown): string {
  if (value === undefined || value === null) return '—';
  if (typeof value === 'string') return value;
  if (typeof value === 'number' || typeof value === 'boolean') return String(value);
  return JSON.stringify(value);
}

/** Removes server-managed keys before showing a row in the JSON editor. */
export function editableRule(rule: AdminRule): Record<string, unknown> {
  return {
    rule_set: rule.rule_set,
    rule_code: rule.rule_code,
    sequence: rule.sequence,
    name: rule.name,
    description: rule.description,
    field_key: rule.field_key,
    operator: rule.operator,
    expected_value: rule.expected_value,
    severity: rule.severity,
    failure_result: rule.failure_result,
    applies_when: rule.applies_when,
    pass_message: rule.pass_message,
    fail_message: rule.fail_message,
    missing_message: rule.missing_message,
    source_reference: rule.source_reference,
    notes: rule.notes,
    ...(rule.policy_sources ? { policy_sources: rule.policy_sources } : {}),
    is_active: rule.is_active,
  };
}

export function editableFormField(field: FormFieldRow): Record<string, unknown> {
  return {
    application_type: field.application_type,
    field_key: field.field_key,
    section: field.section,
    label: field.label,
    input_type: field.input_type,
    required: field.required,
    options: field.options,
    validation: field.validation,
    help_text: field.help_text,
    sequence: field.sequence,
    is_active: field.is_active,
  };
}

export function editableDocument(doc: DocumentRequirementRow): Record<string, unknown> {
  return {
    application_type: doc.application_type,
    slot_key: doc.slot_key,
    label: doc.label,
    description: doc.description,
    requirement_type: doc.requirement_type,
    condition: doc.condition,
    accepted_formats: doc.accepted_formats,
    max_size_mb: doc.max_size_mb,
    expected_document_type: doc.expected_document_type,
    sequence: doc.sequence,
    carry_forward: doc.carry_forward,
    ai_validation_policy: doc.ai_validation_policy,
    source_reference: doc.source_reference,
    is_active: doc.is_active,
  };
}

export function editableBenefit(component: BenefitComponentRow): Record<string, unknown> {
  return {
    component_key: component.component_key,
    label: component.label,
    calc_kind: component.calc_kind,
    applies_to: component.applies_to,
    rate: component.rate,
    months: component.months,
    params: component.params,
    is_additive: component.is_additive,
    reference_note: component.reference_note,
    source_reference: component.source_reference,
    sequence: component.sequence,
    is_active: component.is_active,
  };
}

export function editableWorkflow(version: AdminSchemeVersion): Record<string, unknown> {
  const workflow = version.workflow;
  return {
    version_label: workflow?.version_label ?? version.version_label,
    status: workflow?.status ?? 'active',
    notes: workflow?.notes ?? null,
    stages: (workflow?.stages ?? []).map((stage) => ({
      stage_key: stage.stage_key,
      label: stage.label,
      sequence: stage.sequence,
      is_review_stage: stage.is_review_stage,
      is_terminal: stage.is_terminal,
      description: stage.description,
    })),
    transitions: (workflow?.transitions ?? []).map((transition) => ({
      from_stage_key: transition.from_stage_key,
      action_key: transition.action_key,
      to_stage_key: transition.to_stage_key,
      allowed_role_codes: transition.allowed_role_codes,
      requires_reason: transition.requires_reason,
      requires_remarks: transition.requires_remarks,
      requires_correction_items: transition.requires_correction_items,
      condition: transition.condition,
      sequence: transition.sequence,
    })),
  };
}

/** Sort schemes by catalogue display order (server already orders; keep stable after edits). */
export function sortSchemes<T extends Pick<PublicSchemeSummary, 'display_order' | 'code'>>(
  items: T[],
): T[] {
  return [...items].sort((a, b) => a.display_order - b.display_order || a.code.localeCompare(b.code));
}

/** Latest active version for a scheme (versions list is ordered newest academic year first). */
export function activeVersions(scheme: Pick<AdminScheme, 'versions'>): SchemeVersionSummary[] {
  return scheme.versions.filter((version) => version.status === 'active');
}

export function requirementTypeLabel(type: string): string {
  return REQUIREMENT_TYPE_LABELS[type] ?? type;
}
