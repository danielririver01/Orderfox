"""VLZ-77: tarifas y comisiones versionadas, sin carga ni activación implícita."""
import sqlalchemy as sa
from alembic import op

revision = 'cd92f3a4b5c6'
down_revision = 'bc81e2f3a4b5'
branch_labels = None
depends_on = None
TABLES = ('marketplace_operating_versions', 'delivery_tariff_rules', 'commission_rules')


def upgrade():
    op.create_table(
        'marketplace_operating_versions',
        sa.Column('id', sa.Integer(), primary_key=True),
        sa.Column('city', sa.String(120), nullable=False),
        sa.Column('version', sa.String(80), nullable=False),
        sa.Column('manifest_sha256', sa.String(64), nullable=False),
        sa.Column('manifest', sa.Text(), nullable=False),
        sa.Column('zone_id', sa.Integer(), sa.ForeignKey('delivery_zones.id')),
        sa.Column('supermarket_category_id', sa.Integer(), sa.ForeignKey('marketplace_categories.id'), nullable=False),
        sa.Column('free_delivery_threshold_cop', sa.Integer(), nullable=False),
        sa.Column('minimum_products_cop', sa.Integer(), nullable=False),
        sa.Column('incentive_percent_of_commission', sa.Integer(), nullable=False),
        sa.Column('staged_by', sa.Integer(), sa.ForeignKey('users.id'), nullable=False),
        sa.Column('staged_at', sa.DateTime(timezone=True), nullable=False),
        sa.UniqueConstraint('city', 'version', name='uq_operating_city_version'),
        sa.CheckConstraint('free_delivery_threshold_cop > 0 AND minimum_products_cop > 0',
                           name='ck_operating_positive_amounts'),
        sa.CheckConstraint('incentive_percent_of_commission BETWEEN 0 AND 100', name='ck_operating_incentive'),
    )
    op.create_table(
        'delivery_tariff_rules',
        sa.Column('id', sa.Integer(), primary_key=True),
        sa.Column('configuration_id', sa.Integer(), sa.ForeignKey('marketplace_operating_versions.id'), nullable=False),
        sa.Column('coverage', sa.String(20), nullable=False),
        sa.Column('base_cop', sa.Integer(), nullable=False),
        sa.Column('included_meters', sa.Integer(), nullable=False),
        sa.Column('per_started_km_cop', sa.Integer(), nullable=False),
        sa.UniqueConstraint('configuration_id', 'coverage', name='uq_delivery_tariff_coverage'),
        sa.CheckConstraint("coverage IN ('promise','extended')", name='ck_delivery_tariff_coverage'),
        sa.CheckConstraint('base_cop >= 0 AND included_meters > 0 AND per_started_km_cop >= 0',
                           name='ck_delivery_tariff_amounts'),
    )
    op.create_table(
        'commission_rules',
        sa.Column('id', sa.Integer(), primary_key=True),
        sa.Column('configuration_id', sa.Integer(), sa.ForeignKey('marketplace_operating_versions.id'), nullable=False),
        sa.Column('scope', sa.String(30), nullable=False),
        sa.Column('scope_id', sa.Integer()),
        sa.Column('percent', sa.Numeric(5, 2), nullable=False),
        sa.Column('min_fee', sa.Integer()),
        sa.Column('version', sa.Integer(), nullable=False),
        sa.Column('valid_from', sa.DateTime(timezone=True)),
        sa.Column('valid_to', sa.DateTime(timezone=True)),
        sa.CheckConstraint("(scope = 'global' AND scope_id IS NULL) OR "
                           "(scope IN ('marketplace_category','restaurant') AND scope_id IS NOT NULL AND scope_id > 0)",
                           name='ck_commission_scope'),
        sa.CheckConstraint('percent BETWEEN 0 AND 100 AND (min_fee IS NULL OR min_fee >= 0) AND version > 0',
                           name='ck_commission_amounts'),
        sa.CheckConstraint('valid_to IS NULL OR (valid_from IS NOT NULL AND valid_to > valid_from)',
                           name='ck_commission_dates'),
    )
    op.create_index('uq_commission_configuration_scope', 'commission_rules',
                    ['configuration_id', 'scope', sa.text('coalesce(scope_id,0)')], unique=True)
    if op.get_bind().dialect.name == 'postgresql':
        op.execute("""CREATE FUNCTION marketplace_operating_immutable() RETURNS trigger AS $$
            BEGIN RAISE EXCEPTION 'Operating versions are immutable; create a new version'
                USING ERRCODE='55000'; END;
            $$ LANGUAGE plpgsql""")
        for table in TABLES:
            op.execute(f'CREATE TRIGGER immutable_{table} BEFORE UPDATE OR DELETE ON {table} '
                       'FOR EACH ROW EXECUTE FUNCTION marketplace_operating_immutable()')


def downgrade():
    if op.get_bind().execute(sa.text('SELECT COUNT(*) FROM marketplace_operating_versions')).scalar():
        raise RuntimeError('No se puede eliminar el historial de configuración operativa')
    for table in reversed(TABLES):
        op.drop_table(table)
    if op.get_bind().dialect.name == 'postgresql':
        op.execute('DROP FUNCTION marketplace_operating_immutable()')
