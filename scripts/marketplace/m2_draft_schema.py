"""Prototipo M2 SOLO para CI: no es una migración ni código de producto.

No está en migrations/versions ni lo carga la aplicación. Nunca ejecutar con
bases reales. Su SQL es destructivo al retroceder y su diseño aún necesita revisión.
"""
import os

import sqlalchemy as sa
from geoalchemy2 import Geometry

from scripts.marketplace.test_m1_recovery import validated_url

DATABASE = 'orderfox_m2_draft_test'


def guard(op):
    if (os.environ.get('CI') != 'true' or os.environ.get('GITHUB_ACTIONS') != 'true'
            or os.environ.get('M2_DRAFT_SYNTHETIC_ONLY') != 'yes'):
        raise RuntimeError('Prototipo M2 exclusivo de GitHub CI con datos sintéticos')
    bind = op.get_bind()
    validated_url(bind.engine.url.render_as_string(hide_password=False), DATABASE)
    if bind.dialect.name != 'postgresql':
        raise RuntimeError('Prototipo M2 requiere PostgreSQL aislado')


def point_type():
    # GeoAlchemy2 sincroniza mutablemente nullable con la columna al asociarla;
    # compartir el tipo haría NOT NULL una columna que debe aceptar NULL.
    return Geometry('POINT', srid=4326, spatial_index=False)


def upgrade(op):
    guard(op)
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
        # Zona NULL significa cobertura extendida, nunca rechazo por geografía.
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
        sa.CheckConstraint('weekday BETWEEN 0 AND 6', name='ck_business_hours_weekday'),
        sa.UniqueConstraint('restaurant_id', 'weekday', name='uq_business_hours_restaurant_weekday'),
    )
    op.add_column('restaurants', sa.Column('marketplace_enabled', sa.Boolean, nullable=True,
                                           server_default=sa.text('false')))
    op.add_column('restaurants', sa.Column('marketplace_status', sa.String(20), nullable=True,
                                           server_default=sa.text("'none'")))
    op.add_column('restaurants', sa.Column('marketplace_status_reason', sa.Text, nullable=True))
    op.add_column('restaurants', sa.Column('address', sa.Text, nullable=True))
    op.add_column('restaurants', sa.Column('location', point_type(), nullable=True))
    op.add_column('restaurants', sa.Column('zone_id', sa.Integer, nullable=True))
    op.create_foreign_key('fk_m2_draft_restaurants_zone', 'restaurants', 'delivery_zones', ['zone_id'], ['id'])
    op.create_index('ix_m2_draft_restaurants_location_gist', 'restaurants', ['location'],
                    postgresql_using='gist')
    op.create_index('ix_m2_draft_restaurants_approved', 'restaurants', ['id'],
                    postgresql_where=sa.text("marketplace_enabled = true AND marketplace_status = 'approved'"))
    for column in (
        sa.Column('customer_id', sa.Integer, nullable=True),
        sa.Column('channel', sa.String(20), nullable=True),
        sa.Column('zone_id', sa.Integer, nullable=True),
        sa.Column('delivery_address_snapshot', sa.JSON, nullable=True),
        sa.Column('delivery_fee', sa.Integer, nullable=True),
        sa.Column('service_fee', sa.Integer, nullable=True),
        sa.Column('tip', sa.Integer, nullable=True),
        sa.Column('commission_percent', sa.Numeric(5, 2), nullable=True),
        sa.Column('commission_amount', sa.Integer, nullable=True),
    ):
        op.add_column('orders', column)
    op.create_foreign_key('fk_m2_draft_orders_customer', 'orders', 'customers', ['customer_id'], ['id'])
    op.create_foreign_key('fk_m2_draft_orders_zone', 'orders', 'delivery_zones', ['zone_id'], ['id'])
    op.create_index('uq_m2_draft_customer_checkout', 'orders', ['customer_id', 'idempotency_key'], unique=True,
                    postgresql_where=sa.text("channel = 'marketplace'"))
    # commission_rule_id se aplaza hasta que exista commission_rules: no crear
    # una referencia numérica sin FK. Tampoco se conceden permisos al operator.


def downgrade(op):
    guard(op)
    op.drop_index('uq_m2_draft_customer_checkout', table_name='orders')
    op.drop_constraint('fk_m2_draft_orders_zone', 'orders', type_='foreignkey')
    op.drop_constraint('fk_m2_draft_orders_customer', 'orders', type_='foreignkey')
    for name in ('commission_amount', 'commission_percent', 'tip', 'service_fee', 'delivery_fee',
                 'delivery_address_snapshot', 'zone_id', 'channel', 'customer_id'):
        op.drop_column('orders', name)
    op.drop_index('ix_m2_draft_restaurants_approved', table_name='restaurants')
    op.drop_index('ix_m2_draft_restaurants_location_gist', table_name='restaurants')
    op.drop_constraint('fk_m2_draft_restaurants_zone', 'restaurants', type_='foreignkey')
    for name in ('zone_id', 'location', 'address', 'marketplace_status_reason',
                 'marketplace_status', 'marketplace_enabled'):
        op.drop_column('restaurants', name)
    op.drop_table('business_hours')
    op.drop_index('ix_customer_addresses_customer_id', table_name='customer_addresses')
    op.drop_index('ix_customer_addresses_location_gist', table_name='customer_addresses')
    op.drop_table('customer_addresses')
    op.drop_table('customers')
