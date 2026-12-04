"""Excepciones y decisiones humanas separadas del expediente aceptado."""
import sqlalchemy as sa
from alembic import op

revision = 'bc81e2f3a4b5'
down_revision = 'ab80d1e2f3a4'
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        'merchant_exceptions',
        sa.Column('id', sa.Integer(), primary_key=True),
        sa.Column('dossier_id', sa.Integer(), sa.ForeignKey('merchant_dossiers.id'), nullable=False),
        sa.Column('issue_code', sa.String(40), nullable=False),
        sa.Column('finding', sa.Text(), nullable=False),
        sa.Column('checks', sa.Text(), nullable=False),
        sa.Column('source', sa.String(20), nullable=False),
        sa.Column('source_reference', sa.String(160), nullable=False),
        sa.Column('dossier_seal', sa.String(64), nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
        sa.Column('status', sa.String(20), nullable=False),
        sa.Column('decision', sa.String(20)),
        sa.Column('reason', sa.Text()),
        sa.Column('resolved_by', sa.Integer(), sa.ForeignKey('users.id')),
        sa.Column('resolved_at', sa.DateTime(timezone=True)),
        sa.Column('confirmations', sa.Text()),
        sa.UniqueConstraint('source', 'source_reference', name='uq_merchant_exception_source'),
        sa.CheckConstraint("status IN ('open','resolved')", name='ck_merchant_exception_status'),
        sa.CheckConstraint("(status = 'open' AND decision IS NULL AND resolved_by IS NULL AND resolved_at IS NULL) OR "
                           "(status = 'resolved' AND decision IN ('approve','reject') AND resolved_by IS NOT NULL "
                           "AND resolved_at IS NOT NULL AND reason IS NOT NULL)", name='ck_merchant_exception_resolution'),
    )
    op.create_index('ix_merchant_exceptions_dossier_id', 'merchant_exceptions', ['dossier_id'])
    op.create_index('uq_merchant_exception_open', 'merchant_exceptions', ['dossier_id'], unique=True,
                    postgresql_where=sa.text("status = 'open'"), sqlite_where=sa.text("status = 'open'"))


def downgrade():
    if op.get_bind().execute(sa.text('SELECT COUNT(*) FROM merchant_exceptions')).scalar():
        raise RuntimeError('No se puede eliminar el historial de excepciones y decisiones')
    op.drop_table('merchant_exceptions')
