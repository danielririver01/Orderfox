"""marketplace M2: clientes, direcciones, horarios (VLZ-49)

Aditiva y nullable: no rompe ningun contrato del SaaS (regla D6).
Promueve el prototipo validado scripts/marketplace/m2_draft_schema.py.

revision identifiers, used by Alembic.
"""
import sqlalchemy as sa
from alembic import op
from geoalchemy2 import Geometry

revision = '3a1b2c3d4e5f'
down_revision = '2f01a1b2c3d4'
branch_labels = None
depends_on = None


def point_type():
    # Instancias separadas: compartir el tipo propagaria NOT NULL (leccion del prototipo).
    return Geometry('POINT', srid=4326, spatial_index=False)


def upgrade():
    op.create_table(
        'customers',
        sa.Column('id', sa.Integer, primary_key=True),
        sa.Column('clerk_id', sa.String(100), nullable=True, unique=True),
        sa.Column('name', sa.String(120), nullable=False),
        sa.Column('phone', sa.String(30), nullable=False),
        sa.Column('email', sa.String(254), nullable=True),
        sa.Column('is_active', sa.Boolean, nullable=False, server_default=sa.text('true')),
    )
    op.create_table(
        'customer_addresses',
        sa.Column('id', sa.Integer, primary_key=True),
        sa.Column('customer_id', sa.Integer, sa.ForeignKey('customers.id'), nullable=False),
        sa.Column('label', sa.String(80), nullable=False),
        sa.Column('address', sa.Text, nullable=False),
        sa.Column('location', point_type(), nullable=False),
        # zone_id NULL = cobertura extendida, nunca rechazo geografico.
        sa.Column('zone_id', sa.Integer, sa.ForeignKey('delivery_zones.id'), nullable=True),
        sa.Column('instructions', sa.Text, nullable=True),
        sa.Column('is_default', sa.Boolean, nullable=False, server_default=sa.text('false')),
    )
    op.create_index('ix_customer_addresses_location_gist', 'customer_addresses', ['location'],
                    postgresql_using='gist')
    op.create_index('ix_customer_addresses_customer_id', 'customer_addresses', ['customer_id'])
    op.create_table(
        'business_hours',
        sa.Column('id', sa.Integer, primary_key=True),
        sa.Column('restaurant_id', sa.Integer, sa.ForeignKey('restaurants.id'), nullable=False),
        sa.Column('weekday', sa.Integer, nullable=False),
        sa.Column('opens_at', sa.Time, nullable=False),
        sa.Column('closes_at', sa.Time, nullable=False),
    )
    # restaurants +6 columnas nullable; vitrina apagada por defecto.
    op.add_column('restaurants', sa.Column('marketplace_enabled', sa.Boolean, nullable=True,
                                           server_default=sa.text('false')))
    op.add_column('restaurants', sa.Column('marketplace_status', sa.String(20), nullable=True,
                                           server_default=sa.text("'none'")))
    op.add_column('restaurants', sa.Column('marketplace_status_reason', sa.Text, nullable=True))
    op.add_column('restaurants', sa.Column('address', sa.Text, nullable=True))
    op.add_column('restaurants', sa.Column('location', point_type(), nullable=True))
    op.add_column('restaurants', sa.Column('zone_id', sa.Integer, sa.ForeignKey('delivery_zones.id'),
                                           nullable=True))
    # orders +9 columnas nullable; commission_rule_id aplazado a M4 (FK a commission_rules).
    for column in (
        sa.Column('customer_id', sa.Integer, sa.ForeignKey('customers.id'), nullable=True),
        sa.Column('channel', sa.String(20), nullable=True, server_default=sa.text("'qr'")),
        sa.Column('zone_id', sa.Integer, sa.ForeignKey('delivery_zones.id'), nullable=True),
        sa.Column('delivery_address_snapshot', sa.JSON, nullable=True),
        sa.Column('delivery_fee', sa.Integer, nullable=True),
        sa.Column('service_fee', sa.Integer, nullable=True),
        sa.Column('tip', sa.Integer, nullable=True),
        sa.Column('commission_percent', sa.Numeric(5, 2), nullable=True),
        sa.Column('commission_amount', sa.Integer, nullable=True),
    ):
        op.add_column('orders', column)


def downgrade():
    for col in ('commission_amount', 'commission_percent', 'tip', 'service_fee', 'delivery_fee',
                'delivery_address_snapshot', 'zone_id', 'channel', 'customer_id'):
        op.drop_column('orders', col)
    for col in ('zone_id', 'location', 'address', 'marketplace_status_reason',
                'marketplace_status', 'marketplace_enabled'):
        op.drop_column('restaurants', col)
    op.drop_table('business_hours')
    op.drop_index('ix_customer_addresses_customer_id', table_name='customer_addresses')
    op.drop_index('ix_customer_addresses_location_gist', table_name='customer_addresses')
    op.drop_table('customer_addresses')
    op.drop_table('customers')
