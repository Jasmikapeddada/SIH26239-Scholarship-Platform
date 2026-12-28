"""foundation

Revision ID: 0001
Revises:
Create Date: 2026-12-27 12:38:03.458603
"""
from __future__ import annotations

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = '0001'
down_revision: str | None = None
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    # citext provides case-insensitive emails on PostgreSQL (users.email).
    if op.get_bind().dialect.name == "postgresql":
        op.execute("CREATE EXTENSION IF NOT EXISTS citext")
    op.create_table('permissions',
    sa.Column('id', sa.Uuid(), nullable=False),
    sa.Column('code', sa.String(length=80), nullable=False),
    sa.Column('description', sa.Text(), nullable=False),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_permissions')),
    sa.UniqueConstraint('code', name=op.f('uq_permissions_code'))
    )
    op.create_table('roles',
    sa.Column('id', sa.Uuid(), nullable=False),
    sa.Column('code', sa.String(length=40), nullable=False),
    sa.Column('name', sa.Text(), nullable=False),
    sa.Column('description', sa.Text(), nullable=True),
    sa.CheckConstraint("code IN ('STUDENT', 'INSTITUTION_OFFICER', 'DISTRICT_OFFICER', 'STATE_OFFICER', 'CENTRAL_OFFICER', 'SELECTION_COMMITTEE', 'ADMIN')", name=op.f('ck_roles_role_code_valid')),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_roles')),
    sa.UniqueConstraint('code', name=op.f('uq_roles_code'))
    )
    op.create_table('schemes',
    sa.Column('id', sa.Uuid(), nullable=False),
    sa.Column('code', sa.String(length=60), nullable=False),
    sa.Column('name', sa.Text(), nullable=False),
    sa.Column('short_name', sa.String(length=40), nullable=False),
    sa.Column('description', sa.Text(), nullable=False),
    sa.Column('academic_level', sa.Text(), nullable=True),
    sa.Column('scheme_type', sa.String(length=32), nullable=True),
    sa.Column('ministry', sa.Text(), server_default='Ministry of Tribal Affairs', nullable=False),
    sa.Column('guideline_title', sa.Text(), nullable=True),
    sa.Column('guideline_date', sa.Date(), nullable=True),
    sa.Column('status', sa.String(length=24), nullable=False),
    sa.Column('display_order', sa.Integer(), server_default='0', nullable=False),
    sa.Column('catalogue_note', sa.Text(), nullable=True),
    sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
    sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False),
    sa.CheckConstraint("status IN ('active', 'research_pending', 'inactive')", name=op.f('ck_schemes_scheme_status_valid')),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_schemes')),
    sa.UniqueConstraint('code', name=op.f('uq_schemes_code'))
    )
    op.create_table('states',
    sa.Column('code', sa.String(length=5), nullable=False),
    sa.Column('name', sa.Text(), nullable=False),
    sa.PrimaryKeyConstraint('code', name=op.f('pk_states')),
    sa.UniqueConstraint('name', name=op.f('uq_states_name'))
    )
    op.create_table('users',
    sa.Column('id', sa.Uuid(), nullable=False),
    sa.Column('email', postgresql.CITEXT().with_variant(sa.String(length=320), 'sqlite'), nullable=False),
    sa.Column('password_hash', sa.Text(), nullable=False),
    sa.Column('full_name', sa.Text(), nullable=False),
    sa.Column('mobile', sa.String(length=32), nullable=True),
    sa.Column('status', sa.String(length=16), server_default='active', nullable=False),
    sa.Column('token_version', sa.Integer(), server_default='1', nullable=False),
    sa.Column('must_change_password', sa.Boolean(), server_default='false', nullable=False),
    sa.Column('last_login_at', sa.DateTime(timezone=True), nullable=True),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('(CURRENT_TIMESTAMP)'), nullable=False),
    sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('(CURRENT_TIMESTAMP)'), nullable=False),
    sa.CheckConstraint("status IN ('active', 'disabled')", name=op.f('ck_users_user_status_valid')),
    sa.CheckConstraint('token_version >= 1', name=op.f('ck_users_token_version_positive')),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_users')),
    sa.UniqueConstraint('email', name=op.f('uq_users_email')),
    sa.UniqueConstraint('mobile', name=op.f('uq_users_mobile'))
    )
    op.create_table('audit_logs',
    sa.Column('id', sa.BigInteger().with_variant(sa.Integer(), 'sqlite'), autoincrement=True, nullable=False),
    sa.Column('actor_user_id', sa.Uuid(), nullable=True),
    sa.Column('actor_role', sa.String(length=40), nullable=True),
    sa.Column('action', sa.String(length=80), nullable=False),
    sa.Column('entity_type', sa.String(length=60), nullable=False),
    sa.Column('entity_id', sa.Text(), nullable=True),
    sa.Column('summary', sa.Text(), nullable=False),
    sa.Column('metadata', sa.JSON().with_variant(postgresql.JSONB(astext_type=sa.Text()), 'postgresql'), server_default='{}', nullable=False),
    sa.Column('request_id', sa.Text(), nullable=True),
    sa.Column('ip', sa.Text(), nullable=True),
    sa.Column('user_agent', sa.Text(), nullable=True),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('(CURRENT_TIMESTAMP)'), nullable=False),
    sa.ForeignKeyConstraint(['actor_user_id'], ['users.id'], name=op.f('fk_audit_logs_actor_user_id_users'), ondelete='RESTRICT'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_audit_logs'))
    )
    with op.batch_alter_table('audit_logs', schema=None) as batch_op:
        batch_op.create_index('ix_audit_logs_actor_created', ['actor_user_id', 'created_at'], unique=False)
        batch_op.create_index('ix_audit_logs_created', ['created_at'], unique=False)
        batch_op.create_index('ix_audit_logs_entity', ['entity_type', 'entity_id'], unique=False)

    op.create_table('institutions',
    sa.Column('id', sa.Uuid(), nullable=False),
    sa.Column('code_type', sa.String(length=20), nullable=False),
    sa.Column('code', sa.Text(), nullable=False),
    sa.Column('name', sa.Text(), nullable=False),
    sa.Column('institution_type', sa.String(length=24), nullable=False),
    sa.Column('management_type', sa.String(length=24), nullable=False),
    sa.Column('state_code', sa.String(length=5), nullable=False),
    sa.Column('district', sa.Text(), nullable=False),
    sa.Column('address', sa.Text(), nullable=True),
    sa.Column('status', sa.String(length=16), server_default='active', nullable=False),
    sa.Column('source_url', sa.Text(), nullable=True),
    sa.Column('retrieved_on', sa.Date(), nullable=True),
    sa.Column('notes', sa.Text(), nullable=True),
    sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
    sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False),
    sa.CheckConstraint("code_type IN ('UDISE', 'AISHE', 'APSCHE', 'SYNTHETIC', 'OTHER')", name=op.f('ck_institutions_code_type_valid')),
    sa.CheckConstraint("institution_type IN ('school', 'college', 'university', 'institute', 'other')", name=op.f('ck_institutions_institution_type_valid')),
    sa.CheckConstraint("management_type IN ('government', 'government_aided', 'private', 'other')", name=op.f('ck_institutions_management_type_valid')),
    sa.CheckConstraint("status IN ('active', 'inactive')", name=op.f('ck_institutions_status_valid')),
    sa.ForeignKeyConstraint(['state_code'], ['states.code'], name=op.f('fk_institutions_state_code_states'), ondelete='RESTRICT'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_institutions')),
    sa.UniqueConstraint('code_type', 'code', name='uq_institutions_code_type_code')
    )
    op.create_table('integration_configs',
    sa.Column('id', sa.Uuid(), nullable=False),
    sa.Column('provider_key', sa.String(length=60), nullable=False),
    sa.Column('mode', sa.String(length=16), server_default='manual', nullable=False),
    sa.Column('enabled', sa.Boolean(), server_default='false', nullable=False),
    sa.Column('settings', sa.JSON().with_variant(postgresql.JSONB(astext_type=sa.Text()), 'postgresql'), server_default='{}', nullable=False),
    sa.Column('updated_by', sa.Uuid(), nullable=True),
    sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('(CURRENT_TIMESTAMP)'), nullable=False),
    sa.CheckConstraint("mode IN ('manual', 'mock')", name=op.f('ck_integration_configs_mode_manual_or_mock_only')),
    sa.ForeignKeyConstraint(['updated_by'], ['users.id'], name=op.f('fk_integration_configs_updated_by_users'), ondelete='RESTRICT'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_integration_configs')),
    sa.UniqueConstraint('provider_key', name=op.f('uq_integration_configs_provider_key'))
    )
    op.create_table('officer_profiles',
    sa.Column('user_id', sa.Uuid(), nullable=False),
    sa.Column('designation', sa.String(length=120), nullable=True),
    sa.Column('official_ref', sa.String(length=60), nullable=True),
    sa.Column('phone', sa.Text(), nullable=True),
    sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
    sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False),
    sa.ForeignKeyConstraint(['user_id'], ['users.id'], name=op.f('fk_officer_profiles_user_id_users'), ondelete='RESTRICT'),
    sa.PrimaryKeyConstraint('user_id', name=op.f('pk_officer_profiles'))
    )
    op.create_table('password_reset_tokens',
    sa.Column('id', sa.Uuid(), nullable=False),
    sa.Column('user_id', sa.Uuid(), nullable=False),
    sa.Column('token_hash', sa.Text(), nullable=False),
    sa.Column('expires_at', sa.DateTime(timezone=True), nullable=False),
    sa.Column('used_at', sa.DateTime(timezone=True), nullable=True),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('(CURRENT_TIMESTAMP)'), nullable=False),
    sa.ForeignKeyConstraint(['user_id'], ['users.id'], name=op.f('fk_password_reset_tokens_user_id_users'), ondelete='RESTRICT'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_password_reset_tokens')),
    sa.UniqueConstraint('token_hash', name='uq_password_reset_tokens_token_hash')
    )
    with op.batch_alter_table('password_reset_tokens', schema=None) as batch_op:
        batch_op.create_index(batch_op.f('ix_password_reset_tokens_user_id'), ['user_id'], unique=False)

    op.create_table('refresh_tokens',
    sa.Column('id', sa.Uuid(), nullable=False),
    sa.Column('user_id', sa.Uuid(), nullable=False),
    sa.Column('token_hash', sa.Text(), nullable=False),
    sa.Column('issued_at', sa.DateTime(timezone=True), server_default=sa.text('(CURRENT_TIMESTAMP)'), nullable=False),
    sa.Column('expires_at', sa.DateTime(timezone=True), nullable=False),
    sa.Column('revoked_at', sa.DateTime(timezone=True), nullable=True),
    sa.Column('replaced_by_id', sa.Uuid(), nullable=True),
    sa.Column('ip', sa.Text(), nullable=True),
    sa.Column('user_agent', sa.Text(), nullable=True),
    sa.ForeignKeyConstraint(['replaced_by_id'], ['refresh_tokens.id'], name=op.f('fk_refresh_tokens_replaced_by_id_refresh_tokens'), ondelete='SET NULL'),
    sa.ForeignKeyConstraint(['user_id'], ['users.id'], name=op.f('fk_refresh_tokens_user_id_users'), ondelete='RESTRICT'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_refresh_tokens')),
    sa.UniqueConstraint('token_hash', name='uq_refresh_tokens_token_hash')
    )
    with op.batch_alter_table('refresh_tokens', schema=None) as batch_op:
        batch_op.create_index(batch_op.f('ix_refresh_tokens_user_id'), ['user_id'], unique=False)

    op.create_table('role_permissions',
    sa.Column('role_id', sa.Uuid(), nullable=False),
    sa.Column('permission_id', sa.Uuid(), nullable=False),
    sa.ForeignKeyConstraint(['permission_id'], ['permissions.id'], name=op.f('fk_role_permissions_permission_id_permissions'), ondelete='RESTRICT'),
    sa.ForeignKeyConstraint(['role_id'], ['roles.id'], name=op.f('fk_role_permissions_role_id_roles'), ondelete='RESTRICT'),
    sa.PrimaryKeyConstraint('role_id', 'permission_id', name=op.f('pk_role_permissions'))
    )
    op.create_table('student_profiles',
    sa.Column('user_id', sa.Uuid(), nullable=False),
    sa.Column('student_code', sa.String(length=24), nullable=False),
    sa.Column('dob', sa.Date(), nullable=True),
    sa.Column('gender', sa.String(length=20), nullable=True),
    sa.Column('domicile_state_code', sa.String(length=5), nullable=True),
    sa.Column('domicile_district', sa.Text(), nullable=True),
    sa.Column('category', sa.String(length=20), nullable=True),
    sa.Column('tribe_name', sa.Text(), nullable=True),
    sa.Column('is_pvtg', sa.Boolean(), nullable=True),
    sa.Column('guardian_status', sa.String(length=24), nullable=True),
    sa.Column('father_name', sa.Text(), nullable=True),
    sa.Column('mother_name', sa.Text(), nullable=True),
    sa.Column('guardian_name', sa.Text(), nullable=True),
    sa.Column('father_annual_income', sa.Numeric(precision=12, scale=2), nullable=True),
    sa.Column('mother_annual_income', sa.Numeric(precision=12, scale=2), nullable=True),
    sa.Column('guardian_annual_income', sa.Numeric(precision=12, scale=2), nullable=True),
    sa.Column('income_certificate_ref', sa.Text(), nullable=True),
    sa.Column('disability_status', sa.Boolean(), server_default='false', nullable=False),
    sa.Column('disability_percent', sa.Numeric(precision=5, scale=2), nullable=True),
    sa.Column('bank_account_masked', sa.String(length=32), nullable=True),
    sa.Column('bank_ifsc', sa.String(length=16), nullable=True),
    sa.Column('bank_account_active', sa.Boolean(), nullable=True),
    sa.Column('bank_aadhaar_linked', sa.Boolean(), nullable=True),
    sa.Column('bank_mobile_linked', sa.Boolean(), nullable=True),
    sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
    sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False),
    sa.ForeignKeyConstraint(['domicile_state_code'], ['states.code'], name=op.f('fk_student_profiles_domicile_state_code_states'), ondelete='RESTRICT'),
    sa.ForeignKeyConstraint(['user_id'], ['users.id'], name=op.f('fk_student_profiles_user_id_users'), ondelete='RESTRICT'),
    sa.PrimaryKeyConstraint('user_id', name=op.f('pk_student_profiles')),
    sa.UniqueConstraint('student_code', name=op.f('uq_student_profiles_student_code'))
    )
    op.create_table('system_settings',
    sa.Column('key', sa.String(length=80), nullable=False),
    sa.Column('value', sa.JSON().with_variant(postgresql.JSONB(astext_type=sa.Text()), 'postgresql'), nullable=False),
    sa.Column('updated_by', sa.Uuid(), nullable=True),
    sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('(CURRENT_TIMESTAMP)'), nullable=False),
    sa.ForeignKeyConstraint(['updated_by'], ['users.id'], name=op.f('fk_system_settings_updated_by_users'), ondelete='RESTRICT'),
    sa.PrimaryKeyConstraint('key', name=op.f('pk_system_settings'))
    )
    op.create_table('user_roles',
    sa.Column('user_id', sa.Uuid(), nullable=False),
    sa.Column('role_id', sa.Uuid(), nullable=False),
    sa.Column('assigned_by', sa.Uuid(), nullable=True),
    sa.Column('assigned_at', sa.DateTime(timezone=True), server_default=sa.text('(CURRENT_TIMESTAMP)'), nullable=False),
    sa.ForeignKeyConstraint(['assigned_by'], ['users.id'], name=op.f('fk_user_roles_assigned_by_users'), ondelete='SET NULL'),
    sa.ForeignKeyConstraint(['role_id'], ['roles.id'], name=op.f('fk_user_roles_role_id_roles'), ondelete='RESTRICT'),
    sa.ForeignKeyConstraint(['user_id'], ['users.id'], name=op.f('fk_user_roles_user_id_users'), ondelete='RESTRICT'),
    sa.PrimaryKeyConstraint('user_id', 'role_id', name=op.f('pk_user_roles'))
    )
    op.create_table('institution_scheme_eligibility',
    sa.Column('id', sa.Uuid(), nullable=False),
    sa.Column('institution_id', sa.Uuid(), nullable=False),
    sa.Column('scheme_id', sa.Uuid(), nullable=False),
    sa.Column('academic_year', sa.String(length=9), nullable=False),
    sa.Column('recognition_authority', sa.Text(), nullable=True),
    sa.Column('recognition_reference', sa.Text(), nullable=True),
    sa.Column('recognition_valid_from', sa.Date(), nullable=True),
    sa.Column('recognition_valid_to', sa.Date(), nullable=True),
    sa.Column('eligibility_status', sa.String(length=24), server_default='pending_verification', nullable=False),
    sa.Column('verified_by', sa.Uuid(), nullable=True),
    sa.Column('verified_at', sa.DateTime(timezone=True), nullable=True),
    sa.Column('source_url', sa.Text(), nullable=True),
    sa.Column('retrieved_on', sa.Date(), nullable=True),
    sa.Column('notes', sa.Text(), nullable=True),
    sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
    sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False),
    sa.CheckConstraint("eligibility_status IN ('verified_eligible', 'pending_verification', 'not_eligible', 'not_enough_evidence')", name=op.f('ck_institution_scheme_eligibility_eligibility_status_valid')),
    sa.ForeignKeyConstraint(['institution_id'], ['institutions.id'], name=op.f('fk_institution_scheme_eligibility_institution_id_institutions'), ondelete='RESTRICT'),
    sa.ForeignKeyConstraint(['scheme_id'], ['schemes.id'], name=op.f('fk_institution_scheme_eligibility_scheme_id_schemes'), ondelete='RESTRICT'),
    sa.ForeignKeyConstraint(['verified_by'], ['users.id'], name=op.f('fk_institution_scheme_eligibility_verified_by_users'), ondelete='RESTRICT'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_institution_scheme_eligibility')),
    sa.UniqueConstraint('institution_id', 'scheme_id', 'academic_year', name='uq_institution_scheme_year')
    )
    with op.batch_alter_table('institution_scheme_eligibility', schema=None) as batch_op:
        batch_op.create_index(batch_op.f('ix_institution_scheme_eligibility_institution_id'), ['institution_id'], unique=False)

    op.create_table('officer_assignments',
    sa.Column('id', sa.Uuid(), nullable=False),
    sa.Column('user_id', sa.Uuid(), nullable=False),
    sa.Column('role_code', sa.String(length=40), nullable=False),
    sa.Column('scheme_id', sa.Uuid(), nullable=True),
    sa.Column('scope_type', sa.String(length=16), nullable=False),
    sa.Column('institution_id', sa.Uuid(), nullable=True),
    sa.Column('state_code', sa.String(length=5), nullable=True),
    sa.Column('district', sa.Text(), nullable=True),
    sa.Column('appointment_reference', sa.Text(), nullable=False),
    sa.Column('valid_from', sa.Date(), nullable=False),
    sa.Column('valid_to', sa.Date(), nullable=True),
    sa.Column('status', sa.String(length=16), server_default='active', nullable=False),
    sa.Column('revoked_by', sa.Uuid(), nullable=True),
    sa.Column('revoked_at', sa.DateTime(timezone=True), nullable=True),
    sa.Column('notes', sa.Text(), nullable=True),
    sa.Column('created_by', sa.Uuid(), nullable=True),
    sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
    sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False),
    sa.CheckConstraint("(scope_type <> 'district' OR (state_code IS NOT NULL AND district IS NOT NULL))", name=op.f('ck_officer_assignments_district_scope_requires_state_and_district')),
    sa.CheckConstraint("role_code IN ('INSTITUTION_OFFICER', 'DISTRICT_OFFICER', 'STATE_OFFICER', 'CENTRAL_OFFICER', 'SELECTION_COMMITTEE')", name=op.f('ck_officer_assignments_role_code_valid')),
    sa.CheckConstraint("scope_type <> 'institution' OR institution_id IS NOT NULL", name=op.f('ck_officer_assignments_institution_scope_requires_institution')),
    sa.CheckConstraint("scope_type <> 'state' OR state_code IS NOT NULL", name=op.f('ck_officer_assignments_state_scope_requires_state')),
    sa.CheckConstraint("scope_type IN ('institution', 'district', 'state', 'ministry', 'committee')", name=op.f('ck_officer_assignments_scope_type_valid')),
    sa.CheckConstraint("scope_type NOT IN ('ministry', 'committee') OR (institution_id IS NULL AND state_code IS NULL AND district IS NULL)", name=op.f('ck_officer_assignments_ministry_committee_scope_no_geography')),
    sa.CheckConstraint("status IN ('active', 'revoked')", name=op.f('ck_officer_assignments_status_valid')),
    sa.CheckConstraint('valid_to IS NULL OR valid_to >= valid_from', name=op.f('ck_officer_assignments_validity_range')),
    sa.ForeignKeyConstraint(['created_by'], ['users.id'], name=op.f('fk_officer_assignments_created_by_users'), ondelete='RESTRICT'),
    sa.ForeignKeyConstraint(['institution_id'], ['institutions.id'], name=op.f('fk_officer_assignments_institution_id_institutions'), ondelete='RESTRICT'),
    sa.ForeignKeyConstraint(['revoked_by'], ['users.id'], name=op.f('fk_officer_assignments_revoked_by_users'), ondelete='RESTRICT'),
    sa.ForeignKeyConstraint(['scheme_id'], ['schemes.id'], name=op.f('fk_officer_assignments_scheme_id_schemes'), ondelete='RESTRICT'),
    sa.ForeignKeyConstraint(['state_code'], ['states.code'], name=op.f('fk_officer_assignments_state_code_states'), ondelete='RESTRICT'),
    sa.ForeignKeyConstraint(['user_id'], ['users.id'], name=op.f('fk_officer_assignments_user_id_users'), ondelete='RESTRICT'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_officer_assignments'))
    )
    with op.batch_alter_table('officer_assignments', schema=None) as batch_op:
        batch_op.create_index('ix_officer_assignments_scheme_scope', ['scheme_id', 'scope_type', 'status'], unique=False)
        batch_op.create_index('ix_officer_assignments_user_status', ['user_id', 'status'], unique=False)

    op.create_table('programs',
    sa.Column('id', sa.Uuid(), nullable=False),
    sa.Column('institution_id', sa.Uuid(), nullable=False),
    sa.Column('course_name', sa.Text(), nullable=False),
    sa.Column('course_code', sa.Text(), nullable=True),
    sa.Column('course_level', sa.String(length=40), nullable=False),
    sa.Column('course_group', sa.String(length=40), nullable=True),
    sa.Column('regulator', sa.Text(), nullable=True),
    sa.Column('approval_reference', sa.Text(), nullable=True),
    sa.Column('approval_valid_from', sa.Date(), nullable=True),
    sa.Column('approval_valid_to', sa.Date(), nullable=True),
    sa.Column('academic_year', sa.String(length=9), nullable=False),
    sa.Column('source_url', sa.Text(), nullable=True),
    sa.Column('retrieved_on', sa.Date(), nullable=True),
    sa.Column('verification_status', sa.String(length=24), server_default='pending_verification', nullable=False),
    sa.Column('notes', sa.Text(), nullable=True),
    sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
    sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False),
    sa.ForeignKeyConstraint(['institution_id'], ['institutions.id'], name=op.f('fk_programs_institution_id_institutions'), ondelete='RESTRICT'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_programs'))
    )
    with op.batch_alter_table('programs', schema=None) as batch_op:
        batch_op.create_index(batch_op.f('ix_programs_institution_id'), ['institution_id'], unique=False)
        batch_op.create_index('uq_programs_institution_course_year', ['institution_id', 'course_code', 'academic_year'], unique=True, postgresql_nulls_not_distinct=True)

    op.create_table('state_empanelments',
    sa.Column('id', sa.Uuid(), nullable=False),
    sa.Column('institution_id', sa.Uuid(), nullable=False),
    sa.Column('program_id', sa.Uuid(), nullable=True),
    sa.Column('domicile_state_code', sa.String(length=5), nullable=False),
    sa.Column('empanelment_order_number', sa.Text(), nullable=True),
    sa.Column('valid_from', sa.Date(), nullable=True),
    sa.Column('valid_to', sa.Date(), nullable=True),
    sa.Column('academic_year', sa.String(length=9), nullable=False),
    sa.Column('source_url', sa.Text(), nullable=True),
    sa.Column('retrieved_on', sa.Date(), nullable=True),
    sa.Column('verification_status', sa.String(length=24), server_default='pending_verification', nullable=False),
    sa.Column('notes', sa.Text(), nullable=True),
    sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
    sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False),
    sa.ForeignKeyConstraint(['domicile_state_code'], ['states.code'], name=op.f('fk_state_empanelments_domicile_state_code_states'), ondelete='RESTRICT'),
    sa.ForeignKeyConstraint(['institution_id'], ['institutions.id'], name=op.f('fk_state_empanelments_institution_id_institutions'), ondelete='RESTRICT'),
    sa.ForeignKeyConstraint(['program_id'], ['programs.id'], name=op.f('fk_state_empanelments_program_id_programs'), ondelete='RESTRICT'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_state_empanelments'))
    )
    with op.batch_alter_table('state_empanelments', schema=None) as batch_op:
        batch_op.create_index('ix_state_empanelments_institution_state_year', ['institution_id', 'domicile_state_code', 'academic_year'], unique=False)

    # ### end Alembic commands ###


def downgrade() -> None:
    # ### commands auto generated by Alembic - please adjust! ###
    with op.batch_alter_table('state_empanelments', schema=None) as batch_op:
        batch_op.drop_index('ix_state_empanelments_institution_state_year')

    op.drop_table('state_empanelments')
    with op.batch_alter_table('programs', schema=None) as batch_op:
        batch_op.drop_index('uq_programs_institution_course_year')
        batch_op.drop_index(batch_op.f('ix_programs_institution_id'))

    op.drop_table('programs')
    with op.batch_alter_table('officer_assignments', schema=None) as batch_op:
        batch_op.drop_index('ix_officer_assignments_user_status')
        batch_op.drop_index('ix_officer_assignments_scheme_scope')

    op.drop_table('officer_assignments')
    with op.batch_alter_table('institution_scheme_eligibility', schema=None) as batch_op:
        batch_op.drop_index(batch_op.f('ix_institution_scheme_eligibility_institution_id'))

    op.drop_table('institution_scheme_eligibility')
    op.drop_table('user_roles')
    op.drop_table('system_settings')
    op.drop_table('student_profiles')
    op.drop_table('role_permissions')
    with op.batch_alter_table('refresh_tokens', schema=None) as batch_op:
        batch_op.drop_index(batch_op.f('ix_refresh_tokens_user_id'))

    op.drop_table('refresh_tokens')
    with op.batch_alter_table('password_reset_tokens', schema=None) as batch_op:
        batch_op.drop_index(batch_op.f('ix_password_reset_tokens_user_id'))

    op.drop_table('password_reset_tokens')
    op.drop_table('officer_profiles')
    op.drop_table('integration_configs')
    op.drop_table('institutions')
    with op.batch_alter_table('audit_logs', schema=None) as batch_op:
        batch_op.drop_index('ix_audit_logs_entity')
        batch_op.drop_index('ix_audit_logs_created')
        batch_op.drop_index('ix_audit_logs_actor_created')

    op.drop_table('audit_logs')
    op.drop_table('users')
    op.drop_table('states')
    op.drop_table('schemes')
    op.drop_table('roles')
    op.drop_table('permissions')
    # ### end Alembic commands ###
