"""Publicación auditada separada de las versiones preparadas inmutables."""
import sqlalchemy as sa
from alembic import op

revision = 'de03a4b5c6d7'
down_revision = 'cd92f3a4b5c6'
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        'operating_publications',
        sa.Column('id', sa.Integer(), primary_key=True),
        sa.Column('configuration_id', sa.Integer(), sa.ForeignKey('marketplace_operating_versions.id'), nullable=False, unique=True),
        sa.Column('root_zone_id', sa.Integer(), sa.ForeignKey('delivery_zones.id'), nullable=False),
        sa.Column('approved_by', sa.Integer(), sa.ForeignKey('users.id'), nullable=False),
        sa.Column('approved_at', sa.DateTime(timezone=True), nullable=False),
        sa.Column('announced_at', sa.DateTime(timezone=True)),
        sa.Column('effective_at', sa.DateTime(timezone=True), nullable=False),
        sa.Column('set_as_unassigned_default', sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column('approval_reference', sa.String(500), nullable=False),
        sa.CheckConstraint('length(trim(approval_reference)) > 0', name='ck_operating_publication_reference'),
        sa.CheckConstraint('announced_at IS NULL OR effective_at >= announced_at', name='ck_operating_publication_dates'),
    )
    op.create_index('ix_operating_publications_root_zone_id', 'operating_publications', ['root_zone_id'])
    if op.get_bind().dialect.name == 'postgresql':
        op.execute('CREATE TRIGGER immutable_operating_publications BEFORE UPDATE OR DELETE ON operating_publications '
                   'FOR EACH ROW EXECUTE FUNCTION marketplace_operating_immutable()')


def downgrade():
    if op.get_bind().execute(sa.text('SELECT COUNT(*) FROM operating_publications')).scalar():
        raise RuntimeError('No se puede eliminar la auditoría de publicaciones')
    op.drop_table('operating_publications')
