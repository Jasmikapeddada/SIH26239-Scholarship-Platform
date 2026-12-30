import type {
  AdminRule,
  AdminScheme,
  AdminSchemeVersion,
  BenefitComponentRow,
  DocumentRequirementRow,
  DocumentChecklistResponse,
  FormFieldRow,
  PublicMeta,
  PublicSchemeDetail,
  PublicSchemeSummary,
  SchemeConfigResponse,
  SchemeVersionSummary,
  WorkflowOut,
} from '../api/types';

/** Synthetic fixtures for scheme catalogue and configuration tests (no real personal data). */

export const PRE_MATRIC_ID = '00000000-0000-4000-8000-000000000101';
export const PRE_MATRIC_VERSION_ID = '00000000-0000-4000-8000-000000000102';
export const DRAFT_VERSION_ID = '00000000-0000-4000-8000-000000000103';
export const POST_MATRIC_ID = '00000000-0000-4000-8000-000000000104';
export const TOP_CLASS_ID = '00000000-0000-4000-8000-000000000105';
export const TOP_CLASS_VERSION_ID = '00000000-0000-4000-8000-000000000106';
export const DRAFT_RULE_ID = '00000000-0000-4000-8000-000000000201';
export const DRAFT_RULE_TWO_ID = '00000000-0000-4000-8000-000000000202';
export const ACTIVE_RULE_ID = '00000000-0000-4000-8000-000000000203';

export const RESEARCH_PENDING_NOTE =
  'Research pending — official guidelines have not been sourced or verified yet.';

export const PUBLIC_SCHEMES: PublicSchemeSummary[] = [
  {
    code: 'MOTA_PRE_MATRIC_ST',
    name: 'Pre-Matric Scholarship for ST Students',
    short_name: 'Pre-Matric ST',
    description:
      'Synthetic fixture description: scholarship support for eligible ST students in classes IX and X.',
    academic_level: 'Classes IX-X',
    scheme_type: 'scholarship',
    ministry: 'Ministry of Tribal Affairs',
    status: 'active',
    display_order: 1,
    catalogue_note: null,
    guideline_title: 'Pre-Matric Scholarship guidelines (fixture)',
    guideline_date: '2022-10-17',
  },
  {
    code: 'MOTA_POST_MATRIC_ST',
    name: 'Post-Matric Scholarship for ST Students',
    short_name: 'Post-Matric ST',
    description:
      'Synthetic fixture description: scholarship support for eligible ST students in post-matriculation courses.',
    academic_level: 'Post-matriculation',
    scheme_type: 'scholarship',
    ministry: 'Ministry of Tribal Affairs',
    status: 'active',
    display_order: 2,
    catalogue_note: null,
    guideline_title: 'Post-Matric Scholarship guidelines (fixture)',
    guideline_date: '2023-03-15',
  },
  {
    code: 'MOTA_NFST_ST',
    name: 'National Fellowship for ST Students',
    short_name: 'NFST',
    description: 'Synthetic fixture description: fellowship support for ST research scholars.',
    academic_level: 'Post-graduate research',
    scheme_type: 'fellowship',
    ministry: 'Ministry of Tribal Affairs',
    status: 'active',
    display_order: 3,
    catalogue_note: null,
    guideline_title: 'NFST scheme entry (fixture)',
    guideline_date: null,
  },
  {
    code: 'MOTA_TOP_CLASS_ST',
    name: 'Top Class Education Scheme for ST Students',
    short_name: 'Top Class ST',
    description: '',
    academic_level: null,
    scheme_type: null,
    ministry: 'Ministry of Tribal Affairs',
    status: 'research_pending',
    display_order: 4,
    catalogue_note: RESEARCH_PENDING_NOTE,
    guideline_title: null,
    guideline_date: null,
  },
  {
    code: 'MOTA_NOS_ST',
    name: 'National Overseas Scholarship for ST Students',
    short_name: 'NOS ST',
    description: '',
    academic_level: null,
    scheme_type: null,
    ministry: 'Ministry of Tribal Affairs',
    status: 'research_pending',
    display_order: 5,
    catalogue_note: RESEARCH_PENDING_NOTE,
    guideline_title: null,
    guideline_date: null,
  },
];

export const PUBLIC_META: PublicMeta = {
  academic_years: ['2026-27', '2025-26'],
  states: [{ code: 'IN-AP', name: 'Andhra Pradesh' }],
  disclaimer: 'Academic prototype (fixture) — not a Government portal. Synthetic data only.',
};

export function preMatricPublicDetail(): PublicSchemeDetail {
  return {
    code: 'MOTA_PRE_MATRIC_ST',
    name: 'Pre-Matric Scholarship for ST Students',
    status: 'active',
    catalogue_note: null,
    short_name: 'Pre-Matric ST',
    description:
      'Synthetic fixture description: scholarship support for eligible ST students in classes IX and X.',
    academic_level: 'Classes IX-X',
    scheme_type: 'scholarship',
    ministry: 'Ministry of Tribal Affairs',
    display_order: 1,
    disclaimer: 'Academic prototype (fixture) — not a Government portal. Synthetic data only.',
    active_versions: [
      {
        id: PRE_MATRIC_VERSION_ID,
        academic_year: '2025-26',
        version_label: 'pre-matric-2025-26-v1',
        guideline_title: 'Pre-Matric Scholarship guidelines (fixture)',
        guideline_date: '2022-10-17',
        guideline_url: 'https://example.test/guidelines/pre-matric.pdf',
        source_notes: 'Fixture source note: mapped from the seeded guideline extract.',
        effective_from: '2022-10-17',
        effective_to: null,
        eligibility_summary: [
          {
            rule_code: 'PM001',
            rule_set: 'eligibility',
            name: 'Applicant belongs to a Scheduled Tribe',
            description: 'Verified from the ST certificate.',
            severity: 'mandatory',
            source_reference: 'Guideline para 4.1 (fixture)',
          },
          {
            rule_code: 'PM003',
            rule_set: 'eligibility',
            name: 'Annual family income within limit',
            description: null,
            severity: 'mandatory',
            source_reference: 'Guideline para 4.2 (fixture)',
          },
          {
            rule_code: 'PMR001',
            rule_set: 'renewal',
            name: 'Previous application record present',
            description: 'Renewal applications reuse verified documents.',
            severity: 'mandatory',
            source_reference: 'Guideline para 7.1 (fixture)',
          },
        ],
        benefits_summary: [
          {
            component_key: 'pm_day_scholarship',
            label: 'Day scholar scholarship',
            calc_kind: 'per_month_fixed',
            rate: '225.00',
            months: '10.00',
            reference_note: null,
            source_reference: 'Guideline para 6.1 (fixture)',
          },
          {
            component_key: 'pm_reference_only',
            label: 'Reference-only book grant note',
            calc_kind: 'reference_only',
            rate: null,
            months: null,
            reference_note: 'Displayed for reference only.',
            source_reference: 'Guideline para 6.2 (fixture)',
          },
        ],
        document_checklist: {
          fresh: [
            {
              slot_key: 'st_certificate',
              label: 'ST certificate',
              description: 'Issued by the competent authority.',
              requirement_type: 'mandatory',
              accepted_formats: ['pdf', 'jpg'],
              sequence: 1,
            },
          ],
          renewal: [
            {
              slot_key: 'previous_receipt',
              label: 'Previous year receipt',
              description: 'Proof of previous scholarship receipt.',
              requirement_type: 'mandatory',
              accepted_formats: ['pdf'],
              sequence: 1,
            },
          ],
        },
        workflow_summary: [
          { stage_key: 'submitted', label: 'Submitted', sequence: 1 },
          { stage_key: 'institution_review', label: 'Institution review', sequence: 2 },
          { stage_key: 'completed', label: 'Completed', sequence: 3 },
        ],
      },
    ],
  };
}

export function pendingPublicDetail(code = 'MOTA_TOP_CLASS_ST'): PublicSchemeDetail {
  const name =
    code === 'MOTA_NOS_ST'
      ? 'National Overseas Scholarship for ST Students'
      : 'Top Class Education Scheme for ST Students';
  return { code, name, status: 'research_pending', catalogue_note: RESEARCH_PENDING_NOTE };
}

export function formField(overrides: Partial<FormFieldRow> = {}): FormFieldRow {
  return {
    id: '00000000-0000-4000-8000-000000000301',
    scheme_version_id: PRE_MATRIC_VERSION_ID,
    application_type: 'fresh',
    field_key: 'form.student_name',
    section: 'Student details',
    label: 'Student name',
    input_type: 'text',
    required: true,
    options: null,
    validation: null,
    help_text: 'As printed on the ST certificate.',
    sequence: 1,
    is_active: true,
    ...overrides,
  };
}

export const FRESH_FIELDS: FormFieldRow[] = [
  formField(),
  formField({
    id: '00000000-0000-4000-8000-000000000302',
    field_key: 'form.family_income',
    label: 'Annual family income',
    input_type: 'number',
    section: 'Income details',
    help_text: 'Enter the total annual family income.',
    sequence: 2,
  }),
];

export const RENEWAL_FIELDS: FormFieldRow[] = [
  formField({
    id: '00000000-0000-4000-8000-000000000303',
    application_type: 'renewal',
    field_key: 'form.renewal_year',
    label: 'Renewal academic year',
    section: 'Renewal details',
    help_text: 'Academic year being renewed.',
  }),
];

export function documentRequirement(
  overrides: Partial<DocumentRequirementRow> = {},
): DocumentRequirementRow {
  return {
    id: '00000000-0000-4000-8000-000000000401',
    scheme_version_id: PRE_MATRIC_VERSION_ID,
    application_type: 'fresh',
    slot_key: 'st_certificate',
    label: 'ST certificate',
    description: 'Issued by the competent authority.',
    requirement_type: 'mandatory',
    condition: null,
    accepted_formats: ['pdf', 'jpg'],
    max_size_mb: 5,
    expected_document_type: 'st_certificate',
    sequence: 1,
    carry_forward: false,
    ai_validation_policy: null,
    source_reference: 'Guideline para 5.1 (fixture)',
    is_active: true,
    ...overrides,
  };
}

export const FRESH_DOCUMENTS: DocumentRequirementRow[] = [
  documentRequirement(),
  documentRequirement({
    id: '00000000-0000-4000-8000-000000000402',
    slot_key: 'income_certificate',
    label: 'Income certificate',
    description: 'Required unless the applicant is an orphan supported by a guardian.',
    requirement_type: 'conditional',
    condition: { not: { fact: 'derived.is_orphan_under_guardian', equals: true } },
    sequence: 2,
  }),
];

export const RENEWAL_DOCUMENTS: DocumentRequirementRow[] = [
  documentRequirement({
    id: '00000000-0000-4000-8000-000000000403',
    application_type: 'renewal',
    slot_key: 'previous_receipt',
    label: 'Previous year receipt',
    description: 'Proof of previous scholarship receipt.',
    requirement_type: 'mandatory',
    expected_document_type: 'previous_receipt',
    sequence: 1,
  }),
];

export function benefitComponent(overrides: Partial<BenefitComponentRow> = {}): BenefitComponentRow {
  return {
    id: '00000000-0000-4000-8000-000000000501',
    scheme_version_id: PRE_MATRIC_VERSION_ID,
    component_key: 'pm_day_scholarship',
    label: 'Day scholar scholarship',
    calc_kind: 'per_month_fixed',
    applies_to: null,
    rate: '225.00',
    months: '10.00',
    params: null,
    is_additive: true,
    reference_note: null,
    source_reference: 'Guideline para 6.1 (fixture)',
    sequence: 1,
    is_active: true,
    ...overrides,
  };
}

export const BENEFITS: BenefitComponentRow[] = [
  benefitComponent(),
  benefitComponent({
    id: '00000000-0000-4000-8000-000000000502',
    component_key: 'pm_reference_only',
    label: 'Reference-only book grant note',
    calc_kind: 'reference_only',
    rate: null,
    months: null,
    is_additive: false,
    reference_note: 'Displayed for reference only.',
    sequence: 2,
  }),
];

export function preMatricConfig(
  applicationType: 'fresh' | 'renewal',
  academicYear = '2025-26',
): SchemeConfigResponse {
  const fresh = applicationType === 'fresh';
  return {
    scheme_version_id: PRE_MATRIC_VERSION_ID,
    scheme: {
      code: 'MOTA_PRE_MATRIC_ST',
      name: 'Pre-Matric Scholarship for ST Students',
      short_name: 'Pre-Matric ST',
    },
    academic_year: academicYear,
    application_type: applicationType,
    version_label: `pre-matric-${academicYear}-v1`,
    guideline: {
      title: 'Pre-Matric Scholarship guidelines (fixture)',
      date: '2022-10-17',
      url: 'https://example.test/guidelines/pre-matric.pdf',
    },
    source_notes: 'Fixture source note: mapped from the seeded guideline extract.',
    disclaimer: 'Academic prototype (fixture) — not a Government portal. Synthetic data only.',
    form_fields: fresh ? FRESH_FIELDS : RENEWAL_FIELDS,
    document_requirements: fresh ? FRESH_DOCUMENTS : RENEWAL_DOCUMENTS,
    benefit_components: BENEFITS,
    workflow_summary: [
      { stage_key: 'submitted', label: 'Submitted', sequence: 1 },
      { stage_key: 'institution_review', label: 'Institution review', sequence: 2 },
      { stage_key: 'completed', label: 'Completed', sequence: 3 },
    ],
  };
}

export function checklistResponse(applicationType: 'fresh' | 'renewal' = 'fresh'): DocumentChecklistResponse {
  return {
    scheme_version_id: PRE_MATRIC_VERSION_ID,
    scheme: {
      code: 'MOTA_PRE_MATRIC_ST',
      name: 'Pre-Matric Scholarship for ST Students',
      short_name: 'Pre-Matric ST',
    },
    academic_year: '2025-26',
    application_type: applicationType,
    version_label: 'pre-matric-2025-26-v1',
    items: applicationType === 'fresh' ? FRESH_DOCUMENTS : RENEWAL_DOCUMENTS,
    disclaimer: 'Academic prototype (fixture) — not a Government portal. Synthetic data only.',
  };
}

/* --------------------------------------------------------------------------------------- */
/* Admin fixtures                                                                           */
/* --------------------------------------------------------------------------------------- */

export function versionSummary(
  overrides: Partial<SchemeVersionSummary> = {},
): SchemeVersionSummary {
  return {
    id: PRE_MATRIC_VERSION_ID,
    academic_year: '2025-26',
    version_label: 'pre-matric-2025-26-v1',
    status: 'active',
    guideline_title: 'Pre-Matric Scholarship guidelines (fixture)',
    guideline_date: '2022-10-17',
    effective_from: '2022-10-17',
    effective_to: null,
    created_at: '2025-06-01T10:00:00Z',
    activated_at: '2025-06-02T10:00:00Z',
    retired_at: null,
    ...overrides,
  };
}

export function adminRule(overrides: Partial<AdminRule> = {}): AdminRule {
  return {
    id: DRAFT_RULE_ID,
    scheme_version_id: DRAFT_VERSION_ID,
    rule_set: 'eligibility',
    rule_code: 'PM001',
    sequence: 1,
    name: 'Applicant belongs to a Scheduled Tribe',
    description: 'Verified from the ST certificate.',
    field_key: 'profile.tribe_status',
    operator: 'equals',
    expected_value: 'scheduled_tribe',
    severity: 'mandatory',
    failure_result: 'manual_review',
    applies_when: null,
    pass_message: 'ST status verified.',
    fail_message: null,
    missing_message: null,
    source_reference: 'Guideline para 4.1 (fixture)',
    notes: null,
    is_active: true,
    ...overrides,
  };
}

export function draftWorkflow(versionId = DRAFT_VERSION_ID): WorkflowOut {
  return {
    id: '00000000-0000-4000-8000-000000000701',
    scheme_version_id: versionId,
    version_label: 'v1',
    status: 'active',
    notes: null,
    stages: [
      {
        id: '00000000-0000-4000-8000-000000000711',
        stage_key: 'submitted',
        label: 'Submitted',
        sequence: 1,
        is_review_stage: true,
        is_terminal: false,
        description: 'Application submitted by the student.',
      },
      {
        id: '00000000-0000-4000-8000-000000000712',
        stage_key: 'completed',
        label: 'Completed',
        sequence: 2,
        is_review_stage: false,
        is_terminal: true,
        description: 'Processing finished.',
      },
    ],
    transitions: [
      {
        id: '00000000-0000-4000-8000-000000000721',
        from_stage_key: 'submitted',
        action_key: 'approve',
        to_stage_key: 'completed',
        allowed_role_codes: ['DISTRICT_OFFICER'],
        requires_reason: false,
        requires_remarks: true,
        requires_correction_items: false,
        condition: null,
        sequence: 1,
        is_active: true,
      },
    ],
  };
}

export function adminScheme(overrides: Partial<AdminScheme> = {}): AdminScheme {
  return {
    id: PRE_MATRIC_ID,
    code: 'MOTA_PRE_MATRIC_ST',
    name: 'Pre-Matric Scholarship for ST Students',
    short_name: 'Pre-Matric ST',
    description:
      'Synthetic fixture description: scholarship support for eligible ST students in classes IX and X.',
    academic_level: 'Classes IX-X',
    scheme_type: 'scholarship',
    ministry: 'Ministry of Tribal Affairs',
    guideline_title: 'Pre-Matric Scholarship guidelines (fixture)',
    guideline_date: '2022-10-17',
    status: 'active',
    display_order: 1,
    catalogue_note: null,
    created_at: '2025-06-01T09:00:00Z',
    updated_at: '2025-06-02T09:00:00Z',
    versions: [versionSummary()],
    ...overrides,
  };
}

export function adminSchemesFixture(): AdminScheme[] {
  return [
    adminScheme(),
    adminScheme({
      id: POST_MATRIC_ID,
      code: 'MOTA_POST_MATRIC_ST',
      name: 'Post-Matric Scholarship for ST Students',
      short_name: 'Post-Matric ST',
      display_order: 2,
      guideline_title: 'Post-Matric Scholarship guidelines (fixture)',
      guideline_date: '2023-03-15',
      versions: [
        versionSummary({
          id: '00000000-0000-4000-8000-000000000111',
          academic_year: '2025-26',
          version_label: 'post-matric-2025-26-v1',
          guideline_title: 'Post-Matric Scholarship guidelines (fixture)',
          guideline_date: '2023-03-15',
        }),
      ],
    }),
    adminScheme({
      id: TOP_CLASS_ID,
      code: 'MOTA_TOP_CLASS_ST',
      name: 'Top Class Education Scheme for ST Students',
      short_name: 'Top Class ST',
      description: '',
      academic_level: null,
      scheme_type: null,
      guideline_title: null,
      guideline_date: null,
      status: 'research_pending',
      display_order: 4,
      catalogue_note: RESEARCH_PENDING_NOTE,
      updated_at: '2025-06-01T09:00:00Z',
      versions: [],
    }),
  ];
}

export function draftVersion(overrides: Partial<AdminSchemeVersion> = {}): AdminSchemeVersion {
  const workflow = draftWorkflow(DRAFT_VERSION_ID);
  const rules = [
    adminRule(),
    adminRule({
      id: DRAFT_RULE_TWO_ID,
      rule_set: 'renewal',
      rule_code: 'PMR001',
      name: 'Previous application record present',
      field_key: 'application.previous_application_reference',
      operator: 'is_present',
      expected_value: null,
      source_reference: 'Guideline para 7.1 (fixture)',
    }),
  ];
  return {
    id: DRAFT_VERSION_ID,
    scheme_id: PRE_MATRIC_ID,
    scheme_code: 'MOTA_PRE_MATRIC_ST',
    academic_year: '2026-27',
    version_label: 'v1',
    status: 'draft',
    guideline_title: 'Pre-Matric Scholarship guidelines (fixture)',
    guideline_date: '2022-10-17',
    guideline_url: 'https://example.test/guidelines/pre-matric.pdf',
    source_notes: 'Draft fixture notes.',
    effective_from: '2026-04-01',
    effective_to: null,
    created_by: '00000000-0000-4000-8000-000000000030',
    created_at: '2026-01-10T10:00:00Z',
    activated_at: null,
    retired_at: null,
    counts: {
      rules: rules.length,
      form_fields: FRESH_FIELDS.length + RENEWAL_FIELDS.length,
      document_requirements: FRESH_DOCUMENTS.length + RENEWAL_DOCUMENTS.length,
      benefit_components: BENEFITS.length,
      workflow_stages: workflow.stages.length,
      workflow_transitions: workflow.transitions.length,
    },
    rules,
    form_fields: [...FRESH_FIELDS, ...RENEWAL_FIELDS].map((field) => ({
      ...field,
      scheme_version_id: DRAFT_VERSION_ID,
    })),
    document_requirements: [...FRESH_DOCUMENTS, ...RENEWAL_DOCUMENTS].map((doc) => ({
      ...doc,
      scheme_version_id: DRAFT_VERSION_ID,
    })),
    benefit_components: BENEFITS.map((component) => ({
      ...component,
      scheme_version_id: DRAFT_VERSION_ID,
    })),
    workflow,
    ...overrides,
  };
}

export function activeVersion(overrides: Partial<AdminSchemeVersion> = {}): AdminSchemeVersion {
  const base = draftVersion({
    id: PRE_MATRIC_VERSION_ID,
    academic_year: '2025-26',
    version_label: 'pre-matric-2025-26-v1',
    status: 'active',
    effective_from: '2022-10-17',
    activated_at: '2025-06-02T10:00:00Z',
  });
  return {
    ...base,
    rules: base.rules.map((rule) => ({
      ...rule,
      id: rule.id === DRAFT_RULE_ID ? ACTIVE_RULE_ID : rule.id,
      scheme_version_id: PRE_MATRIC_VERSION_ID,
    })),
    form_fields: base.form_fields.map((field) => ({
      ...field,
      scheme_version_id: PRE_MATRIC_VERSION_ID,
    })),
    document_requirements: base.document_requirements.map((doc) => ({
      ...doc,
      scheme_version_id: PRE_MATRIC_VERSION_ID,
    })),
    benefit_components: base.benefit_components.map((component) => ({
      ...component,
      scheme_version_id: PRE_MATRIC_VERSION_ID,
    })),
    workflow: draftWorkflow(PRE_MATRIC_VERSION_ID),
    ...overrides,
  };
}

export function retiredVersion(overrides: Partial<AdminSchemeVersion> = {}): AdminSchemeVersion {
  return activeVersion({
    id: '00000000-0000-4000-8000-000000000112',
    academic_year: '2024-25',
    version_label: 'pre-matric-2024-25-v1',
    status: 'retired',
    retired_at: '2025-06-02T10:00:00Z',
    ...overrides,
  });
}
