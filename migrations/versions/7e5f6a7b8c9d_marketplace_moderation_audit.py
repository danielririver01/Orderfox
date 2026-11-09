"""Auditoría de solicitudes y revisión humana marketplace (VLZ-54).

Revision ID: 7e5f6a7b8c9d
Revises: 6d4e5f6a7b8c
"""
from alembic import op
import sqlalchemy as sa

revision = '7e5f6a7b8c9d'
down_revision = '6d4e5f6a7b8c'
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        'marketplace_moderation_events',
        sa.Column('id', sa.Integer(), primary_key=True),
        sa.Column('restaurant_id', sa.Integer(), sa.ForeignKey('restaurants.id', ondelete='CASCADE'), nullable=False),
        sa.Column('actor_user_id', sa.Integer(), sa.ForeignKey('users.id', ondelete='RESTRICT'), nullable=False),
        sa.Column('action', sa.String(length=20), nullable=False),
        sa.Column('reason', sa.Text(), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.text('CURRENT_TIMESTAMP')),
        sa.CheckConstraint(
            "action IN ('submitted', 'resubmitted', 'approved', 'rejected', 'paused')",
            name='ck_marketplace_moderation_action',
        ),
    )
    op.create_index(
        'ix_marketplace_moderation_restaurant_created',
        'marketplace_moderation_events', ['restaurant_id', 'created_at'],
    )


def downgrade():
    op.drop_index('ix_marketplace_moderation_restaurant_created', table_name='marketplace_moderation_events')
    op.drop_table('marketplace_moderation_events')
