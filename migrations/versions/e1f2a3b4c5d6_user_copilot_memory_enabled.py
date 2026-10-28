"""users.copilot_memory_enabled (interruptor de la memoria del Copilot)

Revision ID: e1f2a3b4c5d6
Revises: 7a1c2d3e4f5b
Create Date: 2026-10-28
"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = 'e1f2a3b4c5d6'
down_revision = '7a1c2d3e4f5b'
branch_labels = None
depends_on = None


def upgrade():
    op.add_column(
        'users',
        sa.Column('copilot_memory_enabled', sa.Boolean(),
                  nullable=False, server_default='1'))


def downgrade():
    op.drop_column('users', 'copilot_memory_enabled')
