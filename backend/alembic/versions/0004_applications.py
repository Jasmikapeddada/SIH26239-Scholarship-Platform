"""student applications

Revision ID: 0004
Revises: 0003
Create Date: 2026-12-29 04:18:48.934955

Applications, submission snapshots, timeline, stored rule evaluations, corrections and
notifications, plus the profile, registry and configuration columns they need.
Downgrading deletes every application.
"""
from __future__ import annotations

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = '0004'
down_revision: str | None = '0003'
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table('application_counters',
    sa.Column('scheme_id', sa.Uuid(), nullable=False),
    sa.Column('academic_year', sa.String(length=9), nullable=False),
    sa.Column('last_value', sa.Integer(), server_default='0', nullable=False),
    sa.ForeignKeyConstraint(['scheme_id'], ['schemes.id'], name=op.f('fk_application_counters_scheme_id_schemes'), ondelete='RESTRICT'),
    sa.PrimaryKeyConstraint('scheme_id', 'academic_year', name=op.f('pk_application_counters'))
    )
    op.create_table('notifications',
    sa.Column('id', sa.Uuid(), nullable=False),
    sa.Column('user_id', sa.Uuid(), nullable=False),
    sa.Column('type', sa.String(length=32), nullable=False),
    sa.Column('title', sa.Text(), nullable=False),
    sa.Column('body', sa.Text(), nullable=False),
    sa.Column('entity_type', sa.String(length=40), nullable=True),
    sa.Column('entity_id', sa.Text(), nullable=True),
    sa.Column('dedupe_key', sa.String(length=120), nullable=True),
    sa.Column('read_at', sa.DateTime(timezone=True), nullable=True),
    sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
    sa.CheckConstraint("type IN ('application_submitted', 'application_withdrawn', 'ai_completed', 'ai_failed', 'correction_requested', 'correction_resolved', 'stage_changed', 'application_approved', 'application_rejected', 'payment_updated', 'system')", name=op.f('ck_notifications_type_valid')),
    sa.ForeignKeyConstraint(['user_id'], ['users.id'], name=op.f('fk_notifications_user_id_users'), ondelete='RESTRICT'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_notifications')),
    sa.UniqueConstraint('user_id', 'dedupe_key', name='uq_notifications_dedupe')
    )
    with op.batch_alter_table('notifications', schema=None) as batch_op:
        batch_op.create_index('ix_notifications_user', ['user_id', 'read_at', 'created_at'], unique=False)

    op.create_table('applications',
    sa.Column('id', sa.Uuid(), nullable=False),
    sa.Column('application_no', sa.String(length=32), nullable=True),
    sa.Column('student_user_id', sa.Uuid(), nullable=False),
    sa.Column('scheme_id', sa.Uuid(), nullable=False),
    sa.Column('scheme_version_id', sa.Uuid(), nullable=False),
    sa.Column('academic_year', sa.String(length=9), nullable=False),
    sa.Column('application_type', sa.String(length=10), nullable=False),
    sa.Column('institution_id', sa.Uuid(), nullable=True),
    sa.Column('prior_application_id', sa.Uuid(), nullable=True),
    sa.Column('prior_award_reference', sa.String(length=60), nullable=True),
    sa.Column('status', sa.String(length=24), server_default='DRAFT', nullable=False),
    sa.Column('current_stage_key', sa.String(length=32), nullable=True),
    sa.Column('ai_status', sa.String(length=16), server_default='NOT_STARTED', nullable=False),
    sa.Column('is_unassigned', sa.Boolean(), server_default='false', nullable=False),
    sa.Column('unassigned_reason', sa.Text(), nullable=True),
    sa.Column('form_data', sa.JSON().with_variant(postgresql.JSONB(astext_type=sa.Text()), 'postgresql'), server_default='{}', nullable=False),
    sa.Column('revision_no', sa.Integer(), server_default='0', nullable=False),
    sa.Column('row_version', sa.Integer(), server_default='0', nullable=False),
    sa.Column('submitted_at', sa.DateTime(timezone=True), nullable=True),
    sa.Column('last_status_changed_at', sa.DateTime(timezone=True), nullable=True),
    sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
    sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False),
    sa.CheckConstraint("ai_status IN ('NOT_STARTED', 'QUEUED', 'PROCESSING', 'COMPLETED', 'FAILED', 'NEEDS_REUPLOAD')", name=op.f('ck_applications_ai_status_valid')),
    sa.CheckConstraint("application_type IN ('fresh', 'renewal')", name=op.f('ck_applications_type_valid')),
    sa.CheckConstraint("status IN ('DRAFT', 'SUBMITTED', 'AI_PROCESSING', 'CORRECTION_REQUIRED', 'UNDER_REVIEW', 'APPROVED', 'REJECTED', 'WITHDRAWN')", name=op.f('ck_applications_status_valid')),
    sa.ForeignKeyConstraint(['institution_id'], ['institutions.id'], name=op.f('fk_applications_institution_id_institutions'), ondelete='RESTRICT'),
    sa.ForeignKeyConstraint(['prior_application_id'], ['applications.id'], name=op.f('fk_applications_prior_application_id_applications'), ondelete='RESTRICT'),
    sa.ForeignKeyConstraint(['scheme_id'], ['schemes.id'], name=op.f('fk_applications_scheme_id_schemes'), ondelete='RESTRICT'),
    sa.ForeignKeyConstraint(['scheme_version_id'], ['scheme_versions.id'], name=op.f('fk_applications_scheme_version_id_scheme_versions'), ondelete='RESTRICT'),
    sa.ForeignKeyConstraint(['student_user_id'], ['users.id'], name=op.f('fk_applications_student_user_id_users'), ondelete='RESTRICT'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_applications')),
    sa.UniqueConstraint('application_no', name=op.f('uq_applications_application_no'))
    )
    with op.batch_alter_table('applications', schema=None) as batch_op:
        batch_op.create_index(batch_op.f('ix_applications_institution_id'), ['institution_id'], unique=False)
        batch_op.create_index('ix_applications_queue', ['status', 'current_stage_key', 'is_unassigned'], unique=False)
        batch_op.create_index(batch_op.f('ix_applications_scheme_version_id'), ['scheme_version_id'], unique=False)
        batch_op.create_index('ix_applications_scheme_year_status', ['scheme_id', 'academic_year', 'status'], unique=False)
        batch_op.create_index('ix_applications_student_created', ['student_user_id', 'created_at'], unique=False)
        batch_op.create_index('uq_applications_one_live', ['student_user_id', 'scheme_id', 'academic_year', 'application_type'], unique=True, sqlite_where=sa.text("status IN ('AI_PROCESSING', 'APPROVED', 'CORRECTION_REQUIRED', 'DRAFT', 'SUBMITTED', 'UNDER_REVIEW')"), postgresql_where=sa.text("status IN ('AI_PROCESSING', 'APPROVED', 'CORRECTION_REQUIRED', 'DRAFT', 'SUBMITTED', 'UNDER_REVIEW')"))

    op.create_table('application_revisions',
    sa.Column('id', sa.Uuid(), nullable=False),
    sa.Column('application_id', sa.Uuid(), nullable=False),
    sa.Column('revision_no', sa.Integer(), nullable=False),
    sa.Column('source', sa.String(length=24), nullable=False),
    sa.Column('submitted_by', sa.Uuid(), nullable=False),
    sa.Column('submitted_at', sa.DateTime(timezone=True), nullable=False),
    sa.Column('form_data_snapshot', sa.JSON().with_variant(postgresql.JSONB(astext_type=sa.Text()), 'postgresql'), nullable=False),
    sa.Column('profile_snapshot', sa.JSON().with_variant(postgresql.JSONB(astext_type=sa.Text()), 'postgresql'), nullable=False),
    sa.Column('documents_snapshot', sa.JSON().with_variant(postgresql.JSONB(astext_type=sa.Text()), 'postgresql'), nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
    sa.ForeignKeyConstraint(['application_id'], ['applications.id'], name=op.f('fk_application_revisions_application_id_applications'), ondelete='RESTRICT'),
    sa.ForeignKeyConstraint(['submitted_by'], ['users.id'], name=op.f('fk_application_revisions_submitted_by_users'), ondelete='RESTRICT'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_application_revisions')),
    sa.UniqueConstraint('application_id', 'revision_no', name='uq_application_revisions_no')
    )
    op.create_table('correction_requests',
    sa.Column('id', sa.Uuid(), nullable=False),
    sa.Column('application_id', sa.Uuid(), nullable=False),
    sa.Column('requested_by_user_id', sa.Uuid(), nullable=True),
    sa.Column('requested_by_role', sa.String(length=40), nullable=True),
    sa.Column('source', sa.String(length=16), nullable=False),
    sa.Column('return_stage_key', sa.String(length=32), nullable=False),
    sa.Column('summary', sa.Text(), nullable=False),
    sa.Column('status', sa.String(length=16), server_default='open', nullable=False),
    sa.Column('resolved_by_revision_no', sa.Integer(), nullable=True),
    sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
    sa.Column('resolved_at', sa.DateTime(timezone=True), nullable=True),
    sa.Column('cancelled_at', sa.DateTime(timezone=True), nullable=True),
    sa.CheckConstraint("source IN ('officer', 'ai_system')", name=op.f('ck_correction_requests_source_valid')),
    sa.CheckConstraint("status IN ('open', 'resolved', 'cancelled')", name=op.f('ck_correction_requests_status_valid')),
    sa.ForeignKeyConstraint(['application_id'], ['applications.id'], name=op.f('fk_correction_requests_application_id_applications'), ondelete='RESTRICT'),
    sa.ForeignKeyConstraint(['requested_by_user_id'], ['users.id'], name=op.f('fk_correction_requests_requested_by_user_id_users'), ondelete='RESTRICT'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_correction_requests'))
    )
    with op.batch_alter_table('correction_requests', schema=None) as batch_op:
        batch_op.create_index('uq_correction_requests_one_open', ['application_id'], unique=True, sqlite_where=sa.text("status = 'open'"), postgresql_where=sa.text("status = 'open'"))

    op.create_table('rule_evaluations',
    sa.Column('id', sa.Uuid(), nullable=False),
    sa.Column('application_id', sa.Uuid(), nullable=True),
    sa.Column('student_user_id', sa.Uuid(), nullable=False),
    sa.Column('scheme_version_id', sa.Uuid(), nullable=False),
    sa.Column('application_type', sa.String(length=10), nullable=False),
    sa.Column('revision_no', sa.Integer(), nullable=True),
    sa.Column('overall', sa.String(length=32), nullable=False),
    sa.Column('results', sa.JSON().with_variant(postgresql.JSONB(astext_type=sa.Text()), 'postgresql'), nullable=False),
    sa.Column('rules_hash', sa.String(length=80), nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
    sa.ForeignKeyConstraint(['application_id'], ['applications.id'], name=op.f('fk_rule_evaluations_application_id_applications'), ondelete='RESTRICT'),
    sa.ForeignKeyConstraint(['scheme_version_id'], ['scheme_versions.id'], name=op.f('fk_rule_evaluations_scheme_version_id_scheme_versions'), ondelete='RESTRICT'),
    sa.ForeignKeyConstraint(['student_user_id'], ['users.id'], name=op.f('fk_rule_evaluations_student_user_id_users'), ondelete='RESTRICT'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_rule_evaluations'))
    )
    with op.batch_alter_table('rule_evaluations', schema=None) as batch_op:
        batch_op.create_index('ix_rule_evaluations_application', ['application_id', 'created_at'], unique=False)

    op.create_table('status_history',
    sa.Column('id', sa.BigInteger().with_variant(sa.Integer(), 'sqlite'), autoincrement=True, nullable=False),
    sa.Column('application_id', sa.Uuid(), nullable=False),
    sa.Column('from_status', sa.String(length=24), nullable=True),
    sa.Column('to_status', sa.String(length=24), nullable=False),
    sa.Column('from_stage_key', sa.String(length=32), nullable=True),
    sa.Column('to_stage_key', sa.String(length=32), nullable=True),
    sa.Column('action', sa.String(length=40), nullable=True),
    sa.Column('actor_user_id', sa.Uuid(), nullable=True),
    sa.Column('actor_role', sa.String(length=40), nullable=True),
    sa.Column('remarks', sa.Text(), nullable=True),
    sa.Column('reason', sa.Text(), nullable=True),
    sa.Column('metadata', sa.JSON().with_variant(postgresql.JSONB(astext_type=sa.Text()), 'postgresql'), server_default='{}', nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
    sa.ForeignKeyConstraint(['actor_user_id'], ['users.id'], name=op.f('fk_status_history_actor_user_id_users'), ondelete='RESTRICT'),
    sa.ForeignKeyConstraint(['application_id'], ['applications.id'], name=op.f('fk_status_history_application_id_applications'), ondelete='RESTRICT'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_status_history'))
    )
    with op.batch_alter_table('status_history', schema=None) as batch_op:
        batch_op.create_index('ix_status_history_application', ['application_id', 'created_at'], unique=False)

    op.create_table('correction_items',
    sa.Column('id', sa.Uuid(), nullable=False),
    sa.Column('correction_request_id', sa.Uuid(), nullable=False),
    sa.Column('item_type', sa.String(length=16), nullable=False),
    sa.Column('field_key', sa.Text(), nullable=True),
    sa.Column('slot_key', sa.Text(), nullable=True),
    sa.Column('description', sa.Text(), nullable=False),
    sa.Column('required', sa.Boolean(), server_default='true', nullable=False),
    sa.CheckConstraint("item_type IN ('field', 'document', 'other')", name=op.f('ck_correction_items_item_type_valid')),
    sa.ForeignKeyConstraint(['correction_request_id'], ['correction_requests.id'], name=op.f('fk_correction_items_correction_request_id_correction_requests'), ondelete='RESTRICT'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_correction_items'))
    )
    with op.batch_alter_table('correction_items', schema=None) as batch_op:
        batch_op.create_index(batch_op.f('ix_correction_items_correction_request_id'), ['correction_request_id'], unique=False)

    with op.batch_alter_table('institution_scheme_eligibility', schema=None) as batch_op:
        batch_op.add_column(sa.Column('recognition_status', sa.String(length=60), nullable=True))

    with op.batch_alter_table('scheme_rules', schema=None) as batch_op:
        batch_op.add_column(sa.Column('policy_sources', sa.JSON().with_variant(postgresql.JSONB(astext_type=sa.Text()), 'postgresql'), nullable=True))

    with op.batch_alter_table('student_profiles', schema=None) as batch_op:
        batch_op.add_column(sa.Column('bank_account_type', sa.String(length=32), nullable=True))

    with op.batch_alter_table('workflow_definitions', schema=None) as batch_op:
        batch_op.add_column(sa.Column('student_withdrawal', sa.String(length=16), server_default='not_allowed', nullable=False))



def downgrade() -> None:
    with op.batch_alter_table('workflow_definitions', schema=None) as batch_op:
        batch_op.drop_column('student_withdrawal')

    with op.batch_alter_table('student_profiles', schema=None) as batch_op:
        batch_op.drop_column('bank_account_type')

    with op.batch_alter_table('scheme_rules', schema=None) as batch_op:
        batch_op.drop_column('policy_sources')

    with op.batch_alter_table('institution_scheme_eligibility', schema=None) as batch_op:
        batch_op.drop_column('recognition_status')

    with op.batch_alter_table('correction_items', schema=None) as batch_op:
        batch_op.drop_index(batch_op.f('ix_correction_items_correction_request_id'))

    op.drop_table('correction_items')
    with op.batch_alter_table('status_history', schema=None) as batch_op:
        batch_op.drop_index('ix_status_history_application')

    op.drop_table('status_history')
    with op.batch_alter_table('rule_evaluations', schema=None) as batch_op:
        batch_op.drop_index('ix_rule_evaluations_application')

    op.drop_table('rule_evaluations')
    with op.batch_alter_table('correction_requests', schema=None) as batch_op:
        batch_op.drop_index('uq_correction_requests_one_open', sqlite_where=sa.text("status = 'open'"), postgresql_where=sa.text("status = 'open'"))

    op.drop_table('correction_requests')
    op.drop_table('application_revisions')
    with op.batch_alter_table('applications', schema=None) as batch_op:
        batch_op.drop_index('uq_applications_one_live', sqlite_where=sa.text("status IN ('AI_PROCESSING', 'APPROVED', 'CORRECTION_REQUIRED', 'DRAFT', 'SUBMITTED', 'UNDER_REVIEW')"), postgresql_where=sa.text("status IN ('AI_PROCESSING', 'APPROVED', 'CORRECTION_REQUIRED', 'DRAFT', 'SUBMITTED', 'UNDER_REVIEW')"))
        batch_op.drop_index('ix_applications_student_created')
        batch_op.drop_index('ix_applications_scheme_year_status')
        batch_op.drop_index(batch_op.f('ix_applications_scheme_version_id'))
        batch_op.drop_index('ix_applications_queue')
        batch_op.drop_index(batch_op.f('ix_applications_institution_id'))

    op.drop_table('applications')
    with op.batch_alter_table('notifications', schema=None) as batch_op:
        batch_op.drop_index('ix_notifications_user')

    op.drop_table('notifications')
    op.drop_table('application_counters')
