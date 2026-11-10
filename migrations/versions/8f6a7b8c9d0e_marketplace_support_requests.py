"""Registro de casos de clientes vinculados al pedido (VLZ-62)."""

import sqlalchemy as sa
from alembic import op

revision = '8f6a7b8c9d0e'
down_revision = '7e5f6a7b8c9d'
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        'support_requests',
        sa.Column('id', sa.Integer(), primary_key=True),
        sa.Column('order_id', sa.Integer(), sa.ForeignKey('orders.id', ondelete='SET NULL'), nullable=True),
        sa.Column('original_order_id', sa.Integer(), nullable=False),
        sa.Column('customer_id', sa.Integer(), sa.ForeignKey('customers.id'), nullable=False),
        sa.Column('idempotency_key', sa.String(64), nullable=False),
        sa.Column('reason', sa.String(120), nullable=False),
        sa.Column('description', sa.Text(), nullable=False),
        sa.Column('status', sa.String(20), nullable=False, server_default='open'),
        sa.Column('evidence', sa.JSON(), nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.UniqueConstraint('original_order_id', 'customer_id', 'idempotency_key',
                            name='uq_support_requests_order_customer_key'),
    )
    op.create_index('ix_support_requests_order_id', 'support_requests', ['order_id'])


def downgrade():
    op.drop_index('ix_support_requests_order_id', table_name='support_requests')
    op.drop_table('support_requests')
