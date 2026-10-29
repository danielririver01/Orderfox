"""Marketplace M1: zonas de promesa, categorías y dispositivos push.

Revision ID: 2f01a1b2c3d4
Revises: 9f0e1d2c3b4a

Las extensiones se instalan por separado con respaldo y permisos apropiados;
esta revisión jamás crea ni elimina extensiones o modifica tablas existentes.
"""
from alembic import op
import sqlalchemy as sa
from geoalchemy2 import Geometry

revision = '2f01a1b2c3d4'
down_revision = '9f0e1d2c3b4a'
branch_labels = None
depends_on = None


def upgrade():
    connection = op.get_bind()
    if connection.dialect.name != 'postgresql':
        raise RuntimeError('Marketplace M1 requiere PostgreSQL con PostGIS y pg_trgm.')
    # Offline SQL también debe contener el guard: no dependemos de una consulta Python.
    op.execute("""
        DO $$ BEGIN
          IF NOT EXISTS (SELECT 1 FROM pg_extension WHERE extname = 'postgis')
             OR NOT EXISTS (SELECT 1 FROM pg_extension WHERE extname = 'pg_trgm') THEN
            RAISE EXCEPTION 'Marketplace M1 requiere postgis y pg_trgm instaladas en esta base; consulte el runbook de VLZ-48';
          END IF;
        END $$;
    """)
    op.create_table(
        'delivery_zones',
        sa.Column('id', sa.Integer, primary_key=True),
        sa.Column('city', sa.String(120), nullable=False),
        sa.Column('name', sa.String(120), nullable=False),
        sa.Column('polygon', Geometry('POLYGON', srid=4326, spatial_index=False), nullable=False),
        sa.Column('base_fee', sa.Integer, nullable=False),
        sa.Column('min_order', sa.Integer, nullable=True),
        sa.Column('is_active', sa.Boolean, nullable=False, server_default=sa.text('true')),
        sa.CheckConstraint('base_fee >= 0', name='ck_delivery_zones_base_fee'),
        sa.CheckConstraint('min_order IS NULL OR min_order >= 0', name='ck_delivery_zones_min_order'),
    )
    op.create_index('ix_delivery_zones_polygon_gist', 'delivery_zones', ['polygon'], postgresql_using='gist')
    op.create_table(
        'marketplace_categories',
        sa.Column('id', sa.Integer, primary_key=True),
        sa.Column('name', sa.String(120), nullable=False),
        sa.Column('slug', sa.String(120), nullable=False, unique=True),
    )
    op.create_table(
        'restaurant_marketplace_categories',
        sa.Column('restaurant_id', sa.Integer, sa.ForeignKey('restaurants.id'), primary_key=True),
        sa.Column('category_id', sa.Integer, sa.ForeignKey('marketplace_categories.id'), primary_key=True),
    )
    op.create_table(
        'push_devices',
        sa.Column('id', sa.Integer, primary_key=True),
        sa.Column('actor_type', sa.String(20), nullable=False),
        sa.Column('actor_id', sa.Integer, nullable=False),
        sa.Column('token', sa.String(255), nullable=False, unique=True),
        sa.Column('platform', sa.String(10), nullable=False),
        sa.CheckConstraint("actor_type IN ('customer', 'merchant', 'courier')", name='ck_push_devices_actor_type'),
        sa.CheckConstraint("platform IN ('android', 'ios')", name='ck_push_devices_platform'),
        sa.CheckConstraint('actor_id > 0', name='ck_push_devices_actor_id'),
    )
    op.create_index('ix_push_devices_actor', 'push_devices', ['actor_type', 'actor_id'])


def downgrade():
    # Destructivo para datos M1; el operador debe respaldarlos antes del rollback.
    op.drop_index('ix_push_devices_actor', table_name='push_devices')
    op.drop_table('push_devices')
    op.drop_table('restaurant_marketplace_categories')
    op.drop_table('marketplace_categories')
    op.drop_index('ix_delivery_zones_polygon_gist', table_name='delivery_zones')
    op.drop_table('delivery_zones')
