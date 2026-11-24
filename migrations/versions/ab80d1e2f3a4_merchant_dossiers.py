"""Expedientes de alta de comercio, aditivos y privados.

Revision ID: ab80d1e2f3a4
Revises: 9b8c9d0e1f2a
"""
from alembic import op
import sqlalchemy as sa

revision = 'ab80d1e2f3a4'
down_revision = '9b8c9d0e1f2a'
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        'merchant_dossiers',
        sa.Column('id', sa.Integer(), primary_key=True),
        sa.Column('owner_id', sa.Integer(), sa.ForeignKey('users.id'), nullable=False),
        sa.Column('restaurant_id', sa.Integer(), sa.ForeignKey('restaurants.id'), nullable=False),
        sa.Column('status', sa.String(20), nullable=False),
        sa.Column('snapshot', sa.Text(), nullable=False),
        sa.Column('seal', sa.String(64)),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
        sa.Column('accepted_at', sa.DateTime(timezone=True)),
        sa.Column('otp_hash', sa.String(64)),
        sa.Column('otp_expires_at', sa.DateTime(timezone=True)),
        sa.Column('otp_attempts', sa.Integer(), nullable=False),
        sa.Column('reviewed_by', sa.Integer(), sa.ForeignKey('users.id')),
        sa.Column('reviewed_at', sa.DateTime(timezone=True)),
        sa.Column('checks', sa.Text()),
        sa.Column('reason', sa.Text()),
        sa.CheckConstraint("status IN ('draft','pending','approved','observed')",
                           name='ck_merchant_dossier_status'),
    )
    op.create_index('ix_merchant_dossiers_restaurant_id', 'merchant_dossiers', ['restaurant_id'])
    op.create_table(
        'merchant_dossier_documents',
        sa.Column('id', sa.Integer(), primary_key=True),
        sa.Column('dossier_id', sa.Integer(), sa.ForeignKey('merchant_dossiers.id'), nullable=False),
        sa.Column('kind', sa.String(20), nullable=False),
        sa.Column('mime', sa.String(30), nullable=False),
        sa.Column('sha256', sa.String(64), nullable=False),
        sa.Column('ciphertext', sa.LargeBinary(), nullable=False),
        sa.UniqueConstraint('dossier_id', 'kind', name='uq_dossier_document_kind'),
    )
    op.create_index('ix_merchant_dossier_documents_dossier_id', 'merchant_dossier_documents', ['dossier_id'])


def downgrade():
    op.drop_table('merchant_dossier_documents')
    op.drop_table('merchant_dossiers')
