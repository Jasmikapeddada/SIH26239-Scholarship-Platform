/** Authentication / identity DTOs mirrored from backend `app/schemas/auth.py`. */

export interface UserSummary {
  id: string;
  email: string;
  full_name: string;
  mobile: string | null;
  roles: string[];
  status: string;
}

export interface AuthResponse {
  access_token: string;
  token_type: 'bearer';
  expires_in: number;
  user: UserSummary;
}

export interface MessageResponse {
  message: string;
}

export interface ForgotPasswordResponse extends MessageResponse {
  /** Present only when the backend runs with ENV=development. */
  dev_token?: string;
}

export interface StudentProfile {
  student_code: string;
  dob: string | null;
  gender: string | null;
  domicile_state_code: string | null;
  domicile_district: string | null;
  category: string | null;
  tribe_name: string | null;
  is_pvtg: boolean | null;
  guardian_status: string | null;
  father_name: string | null;
  mother_name: string | null;
  guardian_name: string | null;
  father_annual_income: string | null;
  mother_annual_income: string | null;
  guardian_annual_income: string | null;
  income_certificate_ref: string | null;
  disability_status: boolean;
  disability_percent: string | null;
  bank_account_masked: string | null;
  bank_ifsc: string | null;
  bank_account_type: string | null;
  bank_account_active: boolean | null;
  bank_aadhaar_linked: boolean | null;
  bank_mobile_linked: boolean | null;
  updated_at: string | null;
}

export interface OfficerProfile {
  designation: string | null;
  official_ref: string | null;
  phone: string | null;
}

export interface MeResponse {
  id: string;
  email: string;
  full_name: string;
  mobile: string | null;
  status: string;
  roles: string[];
  permissions: string[];
  must_change_password: boolean;
  student_profile: StudentProfile | null;
  officer_profile: OfficerProfile | null;
}

/* ------------------------------------------------------------------------------------------
 * Scheme catalogue and configuration DTOs (mirrored from backend `app/schemas/schemes.py`).
 * Money values are serialized as strings by Pydantic Decimal fields.
 * ---------------------------------------------------------------------------------------- */

export interface Paginated<T> {
  items: T[];
  total: number;
  page: number;
  page_size: number;
  pages: number;
}

export type SchemeStatus = 'active' | 'research_pending' | 'inactive';
export type VersionStatus = 'draft' | 'active' | 'retired';
export type RuleSet = 'eligibility' | 'renewal';
export type RuleSeverity = 'mandatory' | 'conditional' | 'informational' | 'not_evaluated' | 'exception';
export type RuleFailureResult = 'fail' | 'manual_review' | 'missing_information' | 'not_applicable';
export type ApplicationType = 'fresh' | 'renewal';
export type DocumentApplicationType = ApplicationType | 'both';
export type RequirementType = 'mandatory' | 'conditional' | 'informational';
export type FormInputType =
  | 'text'
  | 'textarea'
  | 'number'
  | 'date'
  | 'select'
  | 'radio'
  | 'checkbox'
  | 'multiselect'
  | 'institution_select'
  | 'program_select';
export type CalcKind =
  | 'per_month_fixed'
  | 'per_year_fixed'
  | 'reference_only'
  | 'percent_tier'
  | 'fee_cap_reference';

export interface GuidelineRef {
  title: string | null;
  date: string | null;
  url?: string | null;
}

export interface SchemeRef {
  code: string;
  name: string;
  short_name: string;
}

export interface WorkflowStageSummary {
  stage_key: string;
  label: string;
  sequence: number;
}

export interface PublicSchemeSummary {
  code: string;
  name: string;
  short_name: string;
  description: string;
  academic_level: string | null;
  scheme_type: string | null;
  ministry: string;
  status: SchemeStatus | string;
  display_order: number;
  catalogue_note: string | null;
  guideline_title: string | null;
  guideline_date: string | null;
}

export interface PublicRuleSummary {
  rule_code: string;
  rule_set: RuleSet | string;
  name: string;
  description: string | null;
  severity: RuleSeverity | string;
  source_reference: string | null;
}

export interface PublicBenefitSummary {
  component_key: string;
  label: string;
  calc_kind: CalcKind | string;
  rate: string | null;
  months: string | null;
  reference_note: string | null;
  source_reference: string | null;
}

export interface PublicDocumentSummary {
  slot_key: string;
  label: string;
  description: string | null;
  requirement_type: RequirementType | string;
  accepted_formats: string[];
  sequence: number;
}

export interface PublicVersionSummary {
  id: string;
  academic_year: string;
  version_label: string;
  guideline_title: string | null;
  guideline_date: string | null;
  guideline_url: string | null;
  source_notes: string | null;
  effective_from: string | null;
  effective_to: string | null;
  eligibility_summary: PublicRuleSummary[];
  benefits_summary: PublicBenefitSummary[];
  document_checklist: { fresh: PublicDocumentSummary[]; renewal: PublicDocumentSummary[] };
  workflow_summary: WorkflowStageSummary[];
}

export interface PublicSchemeDetail {
  code: string;
  name: string;
  status: SchemeStatus | string;
  catalogue_note: string | null;
  short_name?: string | null;
  description?: string | null;
  academic_level?: string | null;
  scheme_type?: string | null;
  ministry?: string | null;
  display_order?: number | null;
  active_versions?: PublicVersionSummary[];
  disclaimer?: string | null;
}

export interface PublicMeta {
  academic_years: string[];
  states: Array<{ code: string; name: string }>;
  disclaimer: string;
}

export interface FormFieldRow {
  id: string;
  scheme_version_id: string;
  application_type: ApplicationType;
  field_key: string;
  section: string;
  label: string;
  input_type: FormInputType | string;
  required: boolean;
  options: Array<Record<string, unknown>> | null;
  validation: Record<string, unknown> | null;
  help_text: string | null;
  sequence: number;
  is_active: boolean;
}

export interface DocumentRequirementRow {
  id: string;
  scheme_version_id: string;
  application_type: DocumentApplicationType;
  slot_key: string;
  label: string;
  description: string | null;
  requirement_type: RequirementType | string;
  condition: Record<string, unknown> | null;
  accepted_formats: string[];
  max_size_mb: number | null;
  expected_document_type: string | null;
  sequence: number;
  carry_forward: boolean;
  ai_validation_policy: Record<string, unknown> | null;
  source_reference: string | null;
  is_active: boolean;
}

export interface BenefitComponentRow {
  id: string;
  scheme_version_id: string;
  component_key: string;
  label: string;
  calc_kind: CalcKind | string;
  applies_to: Record<string, unknown> | null;
  rate: string | null;
  months: string | null;
  params: Record<string, unknown> | null;
  is_additive: boolean;
  reference_note: string | null;
  source_reference: string | null;
  sequence: number;
  is_active: boolean;
}

export interface SchemeConfigResponse {
  scheme_version_id: string;
  scheme: SchemeRef;
  academic_year: string;
  application_type: ApplicationType;
  version_label: string;
  guideline: GuidelineRef;
  source_notes: string | null;
  disclaimer: string;
  form_fields: FormFieldRow[];
  document_requirements: DocumentRequirementRow[];
  benefit_components: BenefitComponentRow[];
  workflow_summary: WorkflowStageSummary[];
}

export interface DocumentChecklistResponse {
  scheme_version_id: string;
  scheme: SchemeRef;
  academic_year: string;
  application_type: ApplicationType;
  version_label: string;
  items: DocumentRequirementRow[];
  disclaimer: string;
}

export interface SchemeVersionSummary {
  id: string;
  academic_year: string;
  version_label: string;
  status: VersionStatus | string;
  guideline_title: string | null;
  guideline_date: string | null;
  effective_from: string | null;
  effective_to: string | null;
  created_at: string;
  activated_at: string | null;
  retired_at: string | null;
}

export interface AdminScheme {
  id: string;
  code: string;
  name: string;
  short_name: string;
  description: string;
  academic_level: string | null;
  scheme_type: string | null;
  ministry: string;
  guideline_title: string | null;
  guideline_date: string | null;
  status: SchemeStatus | string;
  display_order: number;
  catalogue_note: string | null;
  created_at: string;
  updated_at: string;
  versions: SchemeVersionSummary[];
}

export interface SchemeVersionCounts {
  rules: number;
  form_fields: number;
  document_requirements: number;
  benefit_components: number;
  workflow_stages: number;
  workflow_transitions: number;
}

export interface PolicySource {
  source: string;
  position: string;
  reference?: string | null;
}

export interface AdminRule {
  id: string;
  scheme_version_id: string;
  rule_set: RuleSet;
  rule_code: string;
  sequence: number;
  name: string;
  description: string | null;
  field_key: string;
  operator: string;
  expected_value: unknown;
  severity: RuleSeverity;
  failure_result: RuleFailureResult | null;
  applies_when: Record<string, unknown> | null;
  pass_message: string | null;
  fail_message: string | null;
  missing_message: string | null;
  source_reference: string | null;
  notes: string | null;
  /** Sources that disagree on this condition, shown side by side to officers. */
  policy_sources?: PolicySource[] | null;
  is_active: boolean;
}

export interface WorkflowStageRow {
  id: string;
  stage_key: string;
  label: string;
  sequence: number;
  is_review_stage: boolean;
  is_terminal: boolean;
  description: string | null;
}

export interface WorkflowTransitionRow {
  id: string;
  from_stage_key: string;
  action_key: string;
  to_stage_key: string;
  allowed_role_codes: string[];
  requires_reason: boolean;
  requires_remarks: boolean;
  requires_correction_items: boolean;
  condition: Record<string, unknown> | null;
  sequence: number;
  is_active: boolean;
}

export interface WorkflowOut {
  id: string;
  scheme_version_id: string;
  version_label: string;
  status: string;
  notes: string | null;
  stages: WorkflowStageRow[];
  transitions: WorkflowTransitionRow[];
}

export interface AdminSchemeVersion {
  id: string;
  scheme_id: string;
  scheme_code: string;
  academic_year: string;
  version_label: string;
  status: VersionStatus | string;
  guideline_title: string | null;
  guideline_date: string | null;
  guideline_url: string | null;
  source_notes: string | null;
  effective_from: string | null;
  effective_to: string | null;
  created_by: string | null;
  created_at: string;
  activated_at: string | null;
  retired_at: string | null;
  counts: SchemeVersionCounts;
  rules: AdminRule[];
  form_fields: FormFieldRow[];
  document_requirements: DocumentRequirementRow[];
  benefit_components: BenefitComponentRow[];
  workflow: WorkflowOut | null;
}
