/**
 * Starter payloads for creating new draft configuration rows through the admin JSON editor.
 * They are deliberately minimal and do not carry scheme-specific rules or rates; administrators
 * replace the values and the server validates the saved payload against the configuration schema.
 */

export function newRuleTemplate(): Record<string, unknown> {
  return {
    rule_set: 'eligibility',
    rule_code: 'NEW_RULE',
    sequence: 0,
    name: 'New rule',
    description: null,
    field_key: 'profile.enter_fact_path',
    operator: 'equals',
    expected_value: true,
    severity: 'mandatory',
    failure_result: 'manual_review',
    applies_when: null,
    pass_message: null,
    fail_message: null,
    missing_message: null,
    source_reference: '',
    notes: null,
  };
}

export function newFormFieldTemplate(applicationType: 'fresh' | 'renewal'): Record<string, unknown> {
  return {
    application_type: applicationType,
    field_key: 'form.new_field',
    section: 'Additional details',
    label: 'New field',
    input_type: 'text',
    required: false,
    options: null,
    validation: null,
    help_text: null,
    sequence: 0,
  };
}

export function newDocumentTemplate(applicationType: 'fresh' | 'renewal'): Record<string, unknown> {
  return {
    application_type: applicationType,
    slot_key: 'new_document',
    label: 'New document',
    description: null,
    requirement_type: 'mandatory',
    condition: null,
    accepted_formats: ['pdf', 'jpg', 'jpeg', 'png'],
    max_size_mb: null,
    expected_document_type: null,
    sequence: 0,
    carry_forward: false,
    ai_validation_policy: null,
    source_reference: null,
  };
}

export function newBenefitTemplate(): Record<string, unknown> {
  return {
    component_key: 'new_benefit',
    label: 'New benefit',
    calc_kind: 'reference_only',
    applies_to: null,
    rate: null,
    months: null,
    params: null,
    is_additive: false,
    reference_note: null,
    source_reference: null,
    sequence: 0,
  };
}
