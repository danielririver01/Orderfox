"""add copilot_memories (memoria persistente del Copilot por usuario)

Revision ID: b8c9d0e1f2a3
Revises: f6a7b8c9d0e1
Create Date: 2026-10-28
"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = 'b8c9d0e1f2a3'
down_revision = 'f6a7b8c9d0e1'
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        'copilot_memories',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('user_id', sa.Integer(), nullable=False),
        sa.Column('restaurant_id', sa.Integer(), nullable=False),
        sa.Column('content', sa.String(length=300), nullable=False),
        sa.Column('kind', sa.String(length=20), nullable=False),
        sa.Column('source', sa.String(length=20), nullable=False),
        sa.Column('status', sa.String(length=20), nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('updated_at', sa.DateTime(timezone=True), nullable=True),
        sa.ForeignKeyConstraint(['restaurant_id'], ['restaurants.id'],
                                ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['user_id'], ['users.id'],
                                ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id'),
    )
    op.create_index(op.f('ix_copilot_memories_user_id'),
                    'copilot_memories', ['user_id'], unique=False)
    op.create_index(op.f('ix_copilot_memories_restaurant_id'),
                    'copilot_memories', ['restaurant_id'], unique=False)
    op.create_index(op.f('ix_copilot_memories_status'),
                    'copilot_memories', ['status'], unique=False)


def downgrade():
    op.drop_index(op.f('ix_copilot_memories_status'),
                  table_name='copilot_memories')
    op.drop_index(op.f('ix_copilot_memories_restaurant_id'),
                  table_name='copilot_memories')
    op.drop_index(op.f('ix_copilot_memories_user_id'),
                  table_name='copilot_memories')
    op.drop_table('copilot_memories')
