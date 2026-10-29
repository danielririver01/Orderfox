"""Cimientos aditivos del marketplace (M1). Sin reglas de venta ni checkout."""

from geoalchemy2 import Geometry
from sqlalchemy import CheckConstraint, Index, text

from app.models import db


# SQLite solo permite crear la metadata de la suite heredada: NO simula PostGIS.
# Las operaciones espaciales y sus índices se prueban contra PostgreSQL real.
polygon_type = db.Text().with_variant(
    Geometry('POLYGON', srid=4326, spatial_index=False), 'postgresql'
)


class DeliveryZone(db.Model):
    __tablename__ = 'delivery_zones'
    __table_args__ = (
        CheckConstraint('base_fee >= 0', name='ck_delivery_zones_base_fee'),
        CheckConstraint('min_order IS NULL OR min_order >= 0', name='ck_delivery_zones_min_order'),
        Index('ix_delivery_zones_polygon_gist', 'polygon', postgresql_using='gist'),
    )

    id = db.Column(db.Integer, primary_key=True)
    city = db.Column(db.String(120), nullable=False)
    name = db.Column(db.String(120), nullable=False)
    polygon = db.Column(polygon_type, nullable=False)
    base_fee = db.Column(db.Integer, nullable=False)
    min_order = db.Column(db.Integer, nullable=True)
    is_active = db.Column(db.Boolean, nullable=False, server_default=text('true'))


class MarketplaceCategory(db.Model):
    __tablename__ = 'marketplace_categories'

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(120), nullable=False)
    slug = db.Column(db.String(120), nullable=False, unique=True)


class RestaurantMarketplaceCategory(db.Model):
    __tablename__ = 'restaurant_marketplace_categories'

    restaurant_id = db.Column(db.Integer, db.ForeignKey('restaurants.id'), primary_key=True)
    category_id = db.Column(db.Integer, db.ForeignKey('marketplace_categories.id'), primary_key=True)


class PushDevice(db.Model):
    __tablename__ = 'push_devices'
    __table_args__ = (
        CheckConstraint("actor_type IN ('customer', 'merchant', 'courier')", name='ck_push_devices_actor_type'),
        CheckConstraint("platform IN ('android', 'ios')", name='ck_push_devices_platform'),
        CheckConstraint('actor_id > 0', name='ck_push_devices_actor_id'),
        Index('ix_push_devices_actor', 'actor_type', 'actor_id'),
    )

    id = db.Column(db.Integer, primary_key=True)
    # Referencia polimórfica provisional: identidades cliente y repartidor se crean en fases posteriores.
    actor_type = db.Column(db.String(20), nullable=False)
    actor_id = db.Column(db.Integer, nullable=False)
    token = db.Column(db.String(255), nullable=False, unique=True)
    platform = db.Column(db.String(10), nullable=False)
