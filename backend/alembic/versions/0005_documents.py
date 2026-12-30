"""documents

Revision ID: 0005
Revises: 0004
Create Date: 2026-12-29 04:50:06.931699

Uploaded documents with their versions, and the setting that lets a renewal reuse a file.
Downgrading deletes every document row; stored files must then be removed from STORAGE_ROOT.
"""
from __future__ import annotations

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = '0005'
down_revision: str | None = '0004'
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table('documents',
    sa.Column('id', sa.Uuid(), nullable=False),
    sa.Column('application_id', sa.Uuid(), nullable=False),
    sa.Column('slot_key', sa.Text(), nullable=False),
    sa.Column('version_no', sa.Integer(), nullable=False),
    sa.Column('is_current', sa.Boolean(), server_default='true', nullable=False),
    sa.Column('original_filename', sa.Text(), nullable=False),
    sa.Column('storage_key', sa.Text(), nullable=False),
    sa.Column('mime_type', sa.String(length=100), nullable=False),
    sa.Column('size_bytes', sa.BigInteger(), nullable=False),
    sa.Column('sha256', sa.String(length=64), nullable=False),
    sa.Column('uploaded_by', sa.Uuid(), nullable=False),
    sa.Column('uploaded_at', sa.DateTime(timezone=True), nullable=False),
    sa.Column('superseded_at', sa.DateTime(timezone=True), nullable=True),
    sa.Column('submitted_revision_no', sa.Integer(), nullable=True),
    sa.Column('carried_from_id', sa.Uuid(), nullable=True),
    sa.ForeignKeyConstraint(['application_id'], ['applications.id'], name=op.f('fk_documents_application_id_applications'), ondelete='RESTRICT'),
    sa.ForeignKeyConstraint(['carried_from_id'], ['documents.id'], name=op.f('fk_documents_carried_from_id_documents'), ondelete='RESTRICT'),
    sa.ForeignKeyConstraint(['uploaded_by'], ['users.id'], name=op.f('fk_documents_uploaded_by_users'), ondelete='RESTRICT'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_documents')),
    sa.UniqueConstraint('application_id', 'slot_key', 'version_no', name='uq_documents_version'),
    sa.UniqueConstraint('storage_key', name=op.f('uq_documents_storage_key'))
    )
    with op.batch_alter_table('documents', schema=None) as batch_op:
        batch_op.create_index('ix_documents_sha256', ['sha256'], unique=False)
        batch_op.create_index('uq_documents_one_current', ['application_id', 'slot_key'], unique=True, sqlite_where=sa.text('is_current'), postgresql_where=sa.text('is_current'))

    with op.batch_alter_table('document_requirements', schema=None) as batch_op:
        batch_op.add_column(sa.Column('carry_forward', sa.Boolean(), server_default='false', nullable=False))


def downgrade() -> None:
    with op.batch_alter_table('document_requirements', schema=None) as batch_op:
        batch_op.drop_column('carry_forward')

    with op.batch_alter_table('documents', schema=None) as batch_op:
        batch_op.drop_index('uq_documents_one_current', sqlite_where=sa.text('is_current'), postgresql_where=sa.text('is_current'))
        batch_op.drop_index('ix_documents_sha256')

    op.drop_table('documents')
