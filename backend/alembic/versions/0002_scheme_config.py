"""scheme configuration

Revision ID: 0002
Revises: 0001
Create Date: 2026-12-28 10:00:00.000000
"""
from __future__ import annotations

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = '0002'
down_revision: str | None = '0001'
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def _json() -> sa.types.TypeEngine:
    return sa.JSON().with_variant(postgresql.JSONB(astext_type=sa.Text()), 'postgresql')


def upgrade() -> None:
    op.create_table(
        'scheme_versions',
        sa.Column('id', sa.Uuid(), nullable=False),
        sa.Column('scheme_id', sa.Uuid(), nullable=False),
        sa.Column('academic_year', sa.String(length=9), nullable=False),
        sa.Column('version_label', sa.String(length=40), nullable=False),
        sa.Column('status', sa.String(length=16), server_default='draft', nullable=False),
        sa.Column('guideline_title', sa.Text(), nullable=True),
        sa.Column('guideline_date', sa.Date(), nullable=True),
        sa.Column('guideline_url', sa.Text(), nullable=True),
        sa.Column('source_notes', sa.Text(), nullable=True),
        sa.Column('effective_from', sa.Date(), nullable=True),
        sa.Column('effective_to', sa.Date(), nullable=True),
        sa.Column('created_by', sa.Uuid(), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
        sa.Column('activated_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('retired_at', sa.DateTime(timezone=True), nullable=True),
        sa.CheckConstraint(
            "status IN ('draft', 'active', 'retired')", name=op.f('ck_scheme_versions_version_status_valid')
        ),
        sa.ForeignKeyConstraint(
            ['created_by'], ['users.id'], name=op.f('fk_scheme_versions_created_by_users'), ondelete='SET NULL'
        ),
        sa.ForeignKeyConstraint(
            ['scheme_id'], ['schemes.id'], name=op.f('fk_scheme_versions_scheme_id_schemes'), ondelete='RESTRICT'
        ),
        sa.PrimaryKeyConstraint('id', name=op.f('pk_scheme_versions')),
        sa.UniqueConstraint('scheme_id', 'academic_year', 'version_label', name='uq_scheme_versions_label'),
    )
    op.create_index(op.f('ix_scheme_versions_scheme_id'), 'scheme_versions', ['scheme_id'], unique=False)
    op.create_index(
        'uq_scheme_versions_one_active',
        'scheme_versions',
        ['scheme_id', 'academic_year'],
        unique=True,
        sqlite_where=sa.text("status = 'active'"),
        postgresql_where=sa.text("status = 'active'"),
    )

    op.create_table(
        'scheme_rules',
        sa.Column('id', sa.Uuid(), nullable=False),
        sa.Column('scheme_version_id', sa.Uuid(), nullable=False),
        sa.Column('rule_set', sa.String(length=16), nullable=False),
        sa.Column('rule_code', sa.String(length=24), nullable=False),
        sa.Column('sequence', sa.Integer(), server_default='0', nullable=False),
        sa.Column('name', sa.Text(), nullable=False),
        sa.Column('description', sa.Text(), nullable=True),
        sa.Column('field_key', sa.Text(), nullable=False),
        sa.Column('operator', sa.String(length=40), nullable=False),
        sa.Column('expected_value', _json(), nullable=True),
        sa.Column('severity', sa.String(length=20), nullable=False),
        sa.Column('failure_result', sa.String(length=24), nullable=True),
        sa.Column('applies_when', _json(), nullable=True),
        sa.Column('pass_message', sa.Text(), nullable=True),
        sa.Column('fail_message', sa.Text(), nullable=True),
        sa.Column('missing_message', sa.Text(), nullable=True),
        sa.Column('source_reference', sa.Text(), nullable=True),
        sa.Column('notes', sa.Text(), nullable=True),
        sa.Column('is_active', sa.Boolean(), server_default='true', nullable=False),
        sa.CheckConstraint(
            "rule_set IN ('eligibility', 'renewal')", name=op.f('ck_scheme_rules_rule_set_valid')
        ),
        sa.CheckConstraint(
            "severity IN ('mandatory', 'conditional', 'informational', 'not_evaluated', 'exception')",
            name=op.f('ck_scheme_rules_rule_severity_valid'),
        ),
        sa.CheckConstraint(
            "failure_result IS NULL OR failure_result IN ('fail', 'manual_review', 'missing_information', 'not_applicable')",
            name=op.f('ck_scheme_rules_rule_failure_result_valid'),
        ),
        sa.ForeignKeyConstraint(
            ['scheme_version_id'], ['scheme_versions.id'],
            name=op.f('fk_scheme_rules_scheme_version_id_scheme_versions'), ondelete='CASCADE',
        ),
        sa.PrimaryKeyConstraint('id', name=op.f('pk_scheme_rules')),
        sa.UniqueConstraint('scheme_version_id', 'rule_set', 'rule_code', name='uq_scheme_rules_code'),
    )
    op.create_index(op.f('ix_scheme_rules_scheme_version_id'), 'scheme_rules', ['scheme_version_id'], unique=False)

    op.create_table(
        'form_fields',
        sa.Column('id', sa.Uuid(), nullable=False),
        sa.Column('scheme_version_id', sa.Uuid(), nullable=False),
        sa.Column('application_type', sa.String(length=10), nullable=False),
        sa.Column('field_key', sa.Text(), nullable=False),
        sa.Column('section', sa.String(length=60), nullable=False),
        sa.Column('label', sa.Text(), nullable=False),
        sa.Column('input_type', sa.String(length=24), nullable=False),
        sa.Column('required', sa.Boolean(), server_default='false', nullable=False),
        sa.Column('options', _json(), nullable=True),
        sa.Column('validation', _json(), nullable=True),
        sa.Column('help_text', sa.Text(), nullable=True),
        sa.Column('sequence', sa.Integer(), server_default='0', nullable=False),
        sa.Column('is_active', sa.Boolean(), server_default='true', nullable=False),
        sa.CheckConstraint(
            "application_type IN ('fresh', 'renewal')", name=op.f('ck_form_fields_form_application_type_valid')
        ),
        sa.CheckConstraint(
            "input_type IN ('text', 'textarea', 'number', 'date', 'select', 'radio', 'checkbox', "
            "'multiselect', 'institution_select', 'program_select')",
            name=op.f('ck_form_fields_form_input_type_valid'),
        ),
        sa.ForeignKeyConstraint(
            ['scheme_version_id'], ['scheme_versions.id'],
            name=op.f('fk_form_fields_scheme_version_id_scheme_versions'), ondelete='CASCADE',
        ),
        sa.PrimaryKeyConstraint('id', name=op.f('pk_form_fields')),
        sa.UniqueConstraint('scheme_version_id', 'application_type', 'field_key', name='uq_form_fields_key'),
    )
    op.create_index(op.f('ix_form_fields_scheme_version_id'), 'form_fields', ['scheme_version_id'], unique=False)

    op.create_table(
        'document_requirements',
        sa.Column('id', sa.Uuid(), nullable=False),
        sa.Column('scheme_version_id', sa.Uuid(), nullable=False),
        sa.Column('application_type', sa.String(length=10), nullable=False),
        sa.Column('slot_key', sa.Text(), nullable=False),
        sa.Column('label', sa.Text(), nullable=False),
        sa.Column('description', sa.Text(), nullable=True),
        sa.Column('requirement_type', sa.String(length=16), nullable=False),
        sa.Column('condition', _json(), nullable=True),
        sa.Column('accepted_formats', _json(), server_default='["pdf", "jpg", "jpeg", "png"]', nullable=False),
        sa.Column('max_size_mb', sa.Integer(), nullable=True),
        sa.Column('expected_document_type', sa.String(length=40), nullable=True),
        sa.Column('sequence', sa.Integer(), server_default='0', nullable=False),
        sa.Column('ai_validation_policy', _json(), nullable=True),
        sa.Column('source_reference', sa.Text(), nullable=True),
        sa.Column('is_active', sa.Boolean(), server_default='true', nullable=False),
        sa.CheckConstraint(
            "application_type IN ('fresh', 'renewal', 'both')",
            name=op.f('ck_document_requirements_doc_application_type_valid'),
        ),
        sa.CheckConstraint(
            "requirement_type IN ('mandatory', 'conditional', 'informational')",
            name=op.f('ck_document_requirements_doc_requirement_type_valid'),
        ),
        sa.ForeignKeyConstraint(
            ['scheme_version_id'], ['scheme_versions.id'],
            name=op.f('fk_document_requirements_scheme_version_id_scheme_versions'), ondelete='CASCADE',
        ),
        sa.PrimaryKeyConstraint('id', name=op.f('pk_document_requirements')),
        sa.UniqueConstraint(
            'scheme_version_id', 'application_type', 'slot_key', name='uq_document_requirements_slot'
        ),
    )
    op.create_index(
        op.f('ix_document_requirements_scheme_version_id'),
        'document_requirements',
        ['scheme_version_id'],
        unique=False,
    )

    op.create_table(
        'benefit_components',
        sa.Column('id', sa.Uuid(), nullable=False),
        sa.Column('scheme_version_id', sa.Uuid(), nullable=False),
        sa.Column('component_key', sa.String(length=60), nullable=False),
        sa.Column('label', sa.Text(), nullable=False),
        sa.Column('calc_kind', sa.String(length=32), nullable=False),
        sa.Column('applies_to', _json(), nullable=True),
        sa.Column('rate', sa.Numeric(precision=12, scale=2), nullable=True),
        sa.Column('months', sa.Numeric(precision=5, scale=2), nullable=True),
        sa.Column('params', _json(), nullable=True),
        sa.Column('is_additive', sa.Boolean(), server_default='true', nullable=False),
        sa.Column('reference_note', sa.Text(), nullable=True),
        sa.Column('source_reference', sa.Text(), nullable=True),
        sa.Column('sequence', sa.Integer(), server_default='0', nullable=False),
        sa.Column('is_active', sa.Boolean(), server_default='true', nullable=False),
        sa.CheckConstraint(
            "calc_kind IN ('per_month_fixed', 'per_year_fixed', 'reference_only', 'percent_tier', "
            "'fee_cap_reference')",
            name=op.f('ck_benefit_components_benefit_calc_kind_valid'),
        ),
        sa.ForeignKeyConstraint(
            ['scheme_version_id'], ['scheme_versions.id'],
            name=op.f('fk_benefit_components_scheme_version_id_scheme_versions'), ondelete='CASCADE',
        ),
        sa.PrimaryKeyConstraint('id', name=op.f('pk_benefit_components')),
        sa.UniqueConstraint('scheme_version_id', 'component_key', name='uq_benefit_components_key'),
    )
    op.create_index(
        op.f('ix_benefit_components_scheme_version_id'),
        'benefit_components',
        ['scheme_version_id'],
        unique=False,
    )

    op.create_table(
        'workflow_definitions',
        sa.Column('id', sa.Uuid(), nullable=False),
        sa.Column('scheme_version_id', sa.Uuid(), nullable=False),
        sa.Column('version_label', sa.String(length=40), server_default='v1', nullable=False),
        sa.Column('status', sa.String(length=16), server_default='active', nullable=False),
        sa.Column('notes', sa.Text(), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(
            ['scheme_version_id'], ['scheme_versions.id'],
            name=op.f('fk_workflow_definitions_scheme_version_id_scheme_versions'), ondelete='CASCADE',
        ),
        sa.PrimaryKeyConstraint('id', name=op.f('pk_workflow_definitions')),
        sa.UniqueConstraint('scheme_version_id', name=op.f('uq_workflow_definitions_scheme_version_id')),
    )

    op.create_table(
        'workflow_stages',
        sa.Column('id', sa.Uuid(), nullable=False),
        sa.Column('workflow_definition_id', sa.Uuid(), nullable=False),
        sa.Column('stage_key', sa.String(length=32), nullable=False),
        sa.Column('label', sa.Text(), nullable=False),
        sa.Column('sequence', sa.Integer(), server_default='0', nullable=False),
        sa.Column('is_review_stage', sa.Boolean(), server_default='true', nullable=False),
        sa.Column('is_terminal', sa.Boolean(), server_default='false', nullable=False),
        sa.Column('description', sa.Text(), nullable=True),
        sa.ForeignKeyConstraint(
            ['workflow_definition_id'], ['workflow_definitions.id'],
            name=op.f('fk_workflow_stages_workflow_definition_id_workflow_definitions'), ondelete='CASCADE',
        ),
        sa.PrimaryKeyConstraint('id', name=op.f('pk_workflow_stages')),
        sa.UniqueConstraint('workflow_definition_id', 'stage_key', name='uq_workflow_stages_stage'),
    )
    op.create_index(
        op.f('ix_workflow_stages_workflow_definition_id'),
        'workflow_stages',
        ['workflow_definition_id'],
        unique=False,
    )

    op.create_table(
        'workflow_transitions',
        sa.Column('id', sa.Uuid(), nullable=False),
        sa.Column('workflow_definition_id', sa.Uuid(), nullable=False),
        sa.Column('from_stage_key', sa.String(length=32), nullable=False),
        sa.Column('action_key', sa.String(length=32), nullable=False),
        sa.Column('to_stage_key', sa.String(length=32), nullable=False),
        sa.Column('allowed_role_codes', _json(), nullable=False),
        sa.Column('requires_reason', sa.Boolean(), server_default='false', nullable=False),
        sa.Column('requires_remarks', sa.Boolean(), server_default='false', nullable=False),
        sa.Column('requires_correction_items', sa.Boolean(), server_default='false', nullable=False),
        sa.Column('condition', _json(), nullable=True),
        sa.Column('sequence', sa.Integer(), server_default='0', nullable=False),
        sa.Column('is_active', sa.Boolean(), server_default='true', nullable=False),
        sa.ForeignKeyConstraint(
            ['workflow_definition_id'], ['workflow_definitions.id'],
            name=op.f('fk_workflow_transitions_workflow_definition_id_workflow_definitions'), ondelete='CASCADE',
        ),
        sa.PrimaryKeyConstraint('id', name=op.f('pk_workflow_transitions')),
        sa.UniqueConstraint(
            'workflow_definition_id', 'from_stage_key', 'action_key', name='uq_workflow_transitions_action'
        ),
    )
    op.create_index(
        op.f('ix_workflow_transitions_workflow_definition_id'),
        'workflow_transitions',
        ['workflow_definition_id'],
        unique=False,
    )


def downgrade() -> None:
    with op.batch_alter_table('workflow_transitions', schema=None) as batch_op:
        batch_op.drop_index(batch_op.f('ix_workflow_transitions_workflow_definition_id'))
    op.drop_table('workflow_transitions')
    with op.batch_alter_table('workflow_stages', schema=None) as batch_op:
        batch_op.drop_index(batch_op.f('ix_workflow_stages_workflow_definition_id'))
    op.drop_table('workflow_stages')
    op.drop_table('workflow_definitions')
    with op.batch_alter_table('benefit_components', schema=None) as batch_op:
        batch_op.drop_index(batch_op.f('ix_benefit_components_scheme_version_id'))
    op.drop_table('benefit_components')
    with op.batch_alter_table('document_requirements', schema=None) as batch_op:
        batch_op.drop_index(batch_op.f('ix_document_requirements_scheme_version_id'))
    op.drop_table('document_requirements')
    with op.batch_alter_table('form_fields', schema=None) as batch_op:
        batch_op.drop_index(batch_op.f('ix_form_fields_scheme_version_id'))
    op.drop_table('form_fields')
    with op.batch_alter_table('scheme_rules', schema=None) as batch_op:
        batch_op.drop_index(batch_op.f('ix_scheme_rules_scheme_version_id'))
    op.drop_table('scheme_rules')
    with op.batch_alter_table('scheme_versions', schema=None) as batch_op:
        batch_op.drop_index('uq_scheme_versions_one_active')
        batch_op.drop_index(batch_op.f('ix_scheme_versions_scheme_id'))
    op.drop_table('scheme_versions')
