import type {
  AdminRule,
  BenefitComponentRow,
  DocumentRequirementRow,
  FormFieldRow,
  WorkflowOut,
  WorkflowStageRow,
  WorkflowTransitionRow,
} from '../../../api/types';
import { Badge, Button, DataTable, type Column } from '../../../components/ui';
import {
  adminBenefitTreatment,
  calcKindLabel,
  displayExpectedValue,
  failureResultLabel,
  formatAmount,
  formatMonths,
  requirementTypeLabel,
  RULE_SET_LABELS,
  severityLabel,
} from '../format';

interface TableEditProps<T> {
  canEdit: boolean;
  onEdit: (row: T) => void;
  onToggle: (row: T) => void;
  togglingId?: string | null;
}

function ActiveBadge({ active }: { active: boolean }) {
  return <Badge tone={active ? 'success' : 'neutral'}>{active ? 'Active' : 'Inactive'}</Badge>;
}

function actionsColumn<T extends { id: string; is_active: boolean }>(
  label: string,
  code: (row: T) => string,
  props: TableEditProps<T>,
): Column<T> {
  return {
    key: 'actions',
    header: 'Actions',
    render: (row) => (
      <div className="flex flex-wrap gap-2">
        <Button
          size="sm"
          variant="secondary"
          aria-label={`Edit ${label} ${code(row)}`}
          onClick={() => props.onEdit(row)}
        >
          Edit
        </Button>
        <Button
          size="sm"
          variant="secondary"
          aria-label={`${row.is_active ? 'Deactivate' : 'Reactivate'} ${label} ${code(row)}`}
          loading={props.togglingId === row.id}
          onClick={() => props.onToggle(row)}
        >
          {row.is_active ? 'Deactivate' : 'Reactivate'}
        </Button>
      </div>
    ),
  };
}

function codeBlock(value: unknown): string {
  if (value === null || value === undefined) return '—';
  return JSON.stringify(value);
}

/* --------------------------------------------------------------------------------------- */

export interface RulesTableProps extends TableEditProps<AdminRule> {
  rules: AdminRule[];
}

export function RulesTable({ rules, canEdit, onEdit, onToggle, togglingId }: RulesTableProps) {
  const columns: Array<Column<AdminRule>> = [
    { key: 'active', header: 'Status', render: (rule) => <ActiveBadge active={rule.is_active} /> },
    {
      key: 'set',
      header: 'Rule set',
      render: (rule) => <Badge tone="neutral">{RULE_SET_LABELS[rule.rule_set] ?? rule.rule_set}</Badge>,
    },
    {
      key: 'code',
      header: 'Code',
      render: (rule) => <span className="font-mono text-xs">{rule.rule_code}</span>,
    },
    {
      key: 'name',
      header: 'Rule',
      render: (rule) => (
        <div>
          <p className="font-medium text-ink-900">{rule.name}</p>
          {rule.description && <p className="mt-1 text-xs text-ink-700">{rule.description}</p>}
          {rule.policy_sources && (
            <div className="mt-2 rounded-md border border-amber-200 bg-amber-50 p-2 text-xs text-ink-900">
              <p className="font-semibold">Sources disagree</p>
              <ul className="mt-1 space-y-1">
                {rule.policy_sources.map((item) => (
                  <li key={item.source}>
                    <span className="font-medium">{item.source}:</span> {item.position}
                  </li>
                ))}
              </ul>
            </div>
          )}
        </div>
      ),
    },
    {
      key: 'field',
      header: 'Field',
      render: (rule) => <span className="font-mono text-xs">{rule.field_key}</span>,
    },
    {
      key: 'operator',
      header: 'Operator',
      render: (rule) => <span className="font-mono text-xs">{rule.operator}</span>,
    },
    {
      key: 'expected',
      header: 'Expected',
      className: 'max-w-[10rem] break-all font-mono text-xs',
      render: (rule) => displayExpectedValue(rule.expected_value),
    },
    {
      key: 'severity',
      header: 'Severity',
      render: (rule) => severityLabel(rule.severity),
    },
    {
      key: 'failure',
      header: 'Failure result',
      render: (rule) => failureResultLabel(rule.failure_result),
    },
    {
      key: 'source',
      header: 'Source',
      className: 'max-w-xs text-xs',
      render: (rule) => rule.source_reference ?? '—',
    },
  ];
  if (canEdit) columns.push(actionsColumn('rule', (rule) => rule.rule_code, { canEdit, onEdit, onToggle, togglingId }));
  return (
    <DataTable
      caption="Scheme rules"
      columns={columns}
      rows={rules}
      rowKey={(rule) => rule.id}
      emptyTitle="No rules configured"
      emptyDescription="Add at least one eligibility rule and one renewal rule before activating this version."
    />
  );
}

/* --------------------------------------------------------------------------------------- */

export interface FormFieldsTableProps extends TableEditProps<FormFieldRow> {
  fields: FormFieldRow[];
}

export function FormFieldsTable({ fields, canEdit, onEdit, onToggle, togglingId }: FormFieldsTableProps) {
  const columns: Array<Column<FormFieldRow>> = [
    { key: 'active', header: 'Status', render: (field) => <ActiveBadge active={field.is_active} /> },
    {
      key: 'app_type',
      header: 'Application type',
      render: (field) => <Badge tone="neutral">{field.application_type}</Badge>,
    },
    {
      key: 'key',
      header: 'Field key',
      render: (field) => <span className="font-mono text-xs">{field.field_key}</span>,
    },
    {
      key: 'label',
      header: 'Label',
      render: (field) => (
        <div>
          <p className="font-medium text-ink-900">{field.label}</p>
          {field.help_text && <p className="mt-1 text-xs text-ink-700">{field.help_text}</p>}
        </div>
      ),
    },
    { key: 'section', header: 'Section', render: (field) => field.section },
    {
      key: 'input',
      header: 'Input type',
      render: (field) => <span className="font-mono text-xs">{field.input_type}</span>,
    },
    {
      key: 'required',
      header: 'Required',
      render: (field) => (field.required ? 'Yes' : 'No'),
    },
    { key: 'sequence', header: 'Order', render: (field) => field.sequence },
  ];
  if (canEdit) columns.push(actionsColumn('field', (field) => field.field_key, { canEdit, onEdit, onToggle, togglingId }));
  return (
    <DataTable
      caption="Application form fields"
      columns={columns}
      rows={fields}
      rowKey={(field) => field.id}
      emptyTitle="No form fields configured"
      emptyDescription="Add at least one fresh and one renewal form field before activating this version."
    />
  );
}

/* --------------------------------------------------------------------------------------- */

export interface DocumentsTableProps extends TableEditProps<DocumentRequirementRow> {
  documents: DocumentRequirementRow[];
}

export function DocumentsTable({ documents, canEdit, onEdit, onToggle, togglingId }: DocumentsTableProps) {
  const columns: Array<Column<DocumentRequirementRow>> = [
    { key: 'active', header: 'Status', render: (doc) => <ActiveBadge active={doc.is_active} /> },
    {
      key: 'app_type',
      header: 'Applies to',
      render: (doc) => <Badge tone="neutral">{doc.application_type}</Badge>,
    },
    {
      key: 'slot',
      header: 'Slot key',
      render: (doc) => <span className="font-mono text-xs">{doc.slot_key}</span>,
    },
    {
      key: 'label',
      header: 'Document',
      render: (doc) => (
        <div>
          <p className="font-medium text-ink-900">{doc.label}</p>
          {doc.description && <p className="mt-1 text-xs text-ink-700">{doc.description}</p>}
        </div>
      ),
    },
    {
      key: 'requirement',
      header: 'Requirement',
      render: (doc) => (
        <Badge tone={doc.requirement_type === 'mandatory' ? 'info' : 'neutral'}>
          {requirementTypeLabel(doc.requirement_type)}
        </Badge>
      ),
    },
    {
      key: 'condition',
      header: 'Condition',
      className: 'max-w-[12rem] break-all font-mono text-xs',
      render: (doc) => codeBlock(doc.condition),
    },
    {
      key: 'formats',
      header: 'Formats',
      render: (doc) => <span className="text-xs">{doc.accepted_formats.join(', ') || '—'}</span>,
    },
    {
      key: 'sequence',
      header: 'Order',
      render: (doc) => doc.sequence,
    },
  ];
  if (canEdit) columns.push(actionsColumn('document requirement', (doc) => doc.slot_key, { canEdit, onEdit, onToggle, togglingId }));
  return (
    <DataTable
      caption="Document requirements"
      columns={columns}
      rows={documents}
      rowKey={(doc) => doc.id}
      emptyTitle="No document requirements configured"
      emptyDescription="Add document slots for fresh and renewal applications before activating this version."
    />
  );
}

/* --------------------------------------------------------------------------------------- */

export interface BenefitsTableProps extends TableEditProps<BenefitComponentRow> {
  components: BenefitComponentRow[];
}

export function BenefitsTable({ components, canEdit, onEdit, onToggle, togglingId }: BenefitsTableProps) {
  const columns: Array<Column<BenefitComponentRow>> = [
    { key: 'active', header: 'Status', render: (component) => <ActiveBadge active={component.is_active} /> },
    {
      key: 'key',
      header: 'Component key',
      render: (component) => <span className="font-mono text-xs">{component.component_key}</span>,
    },
    {
      key: 'label',
      header: 'Benefit',
      render: (component) => (
        <div>
          <p className="font-medium text-ink-900">{component.label}</p>
          {component.reference_note && (
            <p className="mt-1 text-xs text-ink-700">{component.reference_note}</p>
          )}
        </div>
      ),
    },
    {
      key: 'kind',
      header: 'Calculation',
      render: (component) => (
        <div>
          <p>{calcKindLabel(component.calc_kind)}</p>
          <p className="mt-1 text-xs text-ink-700">{adminBenefitTreatment(component)}</p>
        </div>
      ),
    },
    { key: 'rate', header: 'Rate', render: (component) => formatAmount(component.rate) },
    { key: 'months', header: 'Months', render: (component) => formatMonths(component.months) },
    { key: 'additive', header: 'Additive', render: (component) => (component.is_additive ? 'Yes' : 'No') },
    {
      key: 'applies',
      header: 'Applies when',
      className: 'max-w-[12rem] break-all font-mono text-xs',
      render: (component) => (component.applies_to ? codeBlock(component.applies_to) : 'Always'),
    },
    {
      key: 'source',
      header: 'Source',
      className: 'max-w-xs text-xs',
      render: (component) => component.source_reference ?? '—',
    },
  ];
  if (canEdit) {
    columns.push(
      actionsColumn('benefit component', (component) => component.component_key, {
        canEdit,
        onEdit,
        onToggle,
        togglingId,
      }),
    );
  }
  return (
    <DataTable
      caption="Benefit components"
      columns={columns}
      rows={components}
      rowKey={(component) => component.id}
      emptyTitle="No benefit components configured"
      emptyDescription="Add at least one benefit component before activating this version."
    />
  );
}

/* --------------------------------------------------------------------------------------- */

const STAGE_COLUMNS: Array<Column<WorkflowStageRow>> = [
  { key: 'sequence', header: 'Order', render: (stage) => stage.sequence },
  {
    key: 'key',
    header: 'Stage key',
    render: (stage) => <span className="font-mono text-xs">{stage.stage_key}</span>,
  },
  { key: 'label', header: 'Label', render: (stage) => stage.label },
  { key: 'review', header: 'Review stage', render: (stage) => (stage.is_review_stage ? 'Yes' : 'No') },
  { key: 'terminal', header: 'Terminal', render: (stage) => (stage.is_terminal ? 'Yes' : 'No') },
  {
    key: 'description',
    header: 'Description',
    className: 'max-w-xs text-xs',
    render: (stage) => stage.description ?? '—',
  },
];

const TRANSITION_COLUMNS: Array<Column<WorkflowTransitionRow>> = [
  { key: 'sequence', header: 'Order', render: (row) => row.sequence },
  {
    key: 'from',
    header: 'From stage',
    render: (row) => <span className="font-mono text-xs">{row.from_stage_key}</span>,
  },
  {
    key: 'action',
    header: 'Action key',
    render: (row) => <span className="font-mono text-xs">{row.action_key}</span>,
  },
  {
    key: 'to',
    header: 'To stage',
    render: (row) => <span className="font-mono text-xs">{row.to_stage_key}</span>,
  },
  {
    key: 'roles',
    header: 'Allowed roles',
    render: (row) => <span className="text-xs">{row.allowed_role_codes.join(', ') || '—'}</span>,
  },
  {
    key: 'requires',
    header: 'Requires',
    render: (row) => {
      const flags = [
        row.requires_reason ? 'reason' : null,
        row.requires_remarks ? 'remarks' : null,
        row.requires_correction_items ? 'correction items' : null,
      ].filter(Boolean);
      return <span className="text-xs">{flags.length > 0 ? flags.join(', ') : '—'}</span>;
    },
  },
  {
    key: 'condition',
    header: 'Condition',
    className: 'max-w-[12rem] break-all font-mono text-xs',
    render: (row) => codeBlock(row.condition),
  },
  { key: 'active', header: 'Status', render: (row) => <ActiveBadge active={row.is_active} /> },
];

export interface WorkflowPanelsProps {
  workflow: WorkflowOut | null;
  canEdit: boolean;
  onEdit: () => void;
}

export function WorkflowPanels({ workflow, canEdit, onEdit }: WorkflowPanelsProps) {
  return (
    <div className="space-y-5">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div className="text-sm text-ink-700">
          {canEdit ? (
            'Editing replaces the whole workflow (stages and transitions) on this draft version.'
          ) : (
            'This version is read-only. Create a new draft version (clone) to change the workflow.'
          )}
        </div>
        <Button
          size="sm"
          variant="secondary"
          onClick={onEdit}
          disabled={!canEdit}
          title={canEdit ? undefined : 'Create a new draft version to edit'}
        >
          Edit workflow (JSON)
        </Button>
      </div>
      {!workflow ? (
        <p className="text-sm text-ink-700">No workflow definition is configured for this version.</p>
      ) : (
        <>
          <div>
            <h3 className="mb-2 text-sm font-semibold text-ink-900">
              Stages ({workflow.stages.length})
            </h3>
            <DataTable
              caption="Workflow stages"
              columns={STAGE_COLUMNS}
              rows={workflow.stages}
              rowKey={(stage) => stage.id}
            />
          </div>
          <div>
            <h3 className="mb-2 text-sm font-semibold text-ink-900">
              Transitions ({workflow.transitions.length})
            </h3>
            <DataTable
              caption="Workflow transitions"
              columns={TRANSITION_COLUMNS}
              rows={workflow.transitions}
              rowKey={(row) => row.id}
            />
          </div>
        </>
      )}
    </div>
  );
}
