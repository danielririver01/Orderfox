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


# --- M2 (VLZ-49): clientes, direcciones y horarios. Solo esquema, sin activar la app. ---

point_type_m2 = db.Text().with_variant(
    Geometry('POINT', srid=4326, spatial_index=False), 'postgresql'
)


class Customer(db.Model):
    __tablename__ = 'customers'

    id = db.Column(db.Integer, primary_key=True)
    clerk_id = db.Column(db.String(100), nullable=True, unique=True)
    name = db.Column(db.String(120), nullable=False)
    phone = db.Column(db.String(30), nullable=False)
    email = db.Column(db.String(254), nullable=True)
    is_active = db.Column(db.Boolean, nullable=False, server_default=text('true'))


class CustomerAddress(db.Model):
    __tablename__ = 'customer_addresses'
    __table_args__ = (
        # zone_id NULL = cobertura extendida, nunca rechazo geografico.
        Index('ix_customer_addresses_location_gist', 'location', postgresql_using='gist'),
        Index('ix_customer_addresses_customer_id', 'customer_id'),
    )

    id = db.Column(db.Integer, primary_key=True)
    customer_id = db.Column(db.Integer, db.ForeignKey('customers.id'), nullable=False)
    label = db.Column(db.String(80), nullable=False)
    address = db.Column(db.Text, nullable=False)
    location = db.Column(point_type_m2, nullable=False)
    zone_id = db.Column(db.Integer, db.ForeignKey('delivery_zones.id'), nullable=True)
    instructions = db.Column(db.Text, nullable=True)
    is_default = db.Column(db.Boolean, nullable=False, server_default=text('false'))


class MarketplaceModerationEvent(db.Model):
    """Auditoría inmutable de solicitudes y decisiones de revisión humana."""
    __tablename__ = 'marketplace_moderation_events'
    __table_args__ = (
        CheckConstraint("action IN ('submitted', 'resubmitted', 'approved', 'rejected', 'paused')",
                        name='ck_marketplace_moderation_action'),
        Index('ix_marketplace_moderation_restaurant_created', 'restaurant_id', 'created_at'),
    )

    id = db.Column(db.Integer, primary_key=True)
    restaurant_id = db.Column(db.Integer, db.ForeignKey('restaurants.id', ondelete='CASCADE'), nullable=False)
    actor_user_id = db.Column(db.Integer, db.ForeignKey('users.id', ondelete='RESTRICT'), nullable=False)
    action = db.Column(db.String(20), nullable=False)
    reason = db.Column(db.Text, nullable=True)
    created_at = db.Column(db.DateTime(timezone=True), nullable=False, server_default=db.func.now())


class BusinessHour(db.Model):
    __tablename__ = 'business_hours'
    __table_args__ = (
        CheckConstraint('weekday BETWEEN 0 AND 6', name='ck_business_hours_weekday'),
    )

    id = db.Column(db.Integer, primary_key=True)
    restaurant_id = db.Column(db.Integer, db.ForeignKey('restaurants.id'), nullable=False)
    # 0 = lunes ... 6 = domingo.
    weekday = db.Column(db.Integer, nullable=False)
    opens_at = db.Column(db.Time, nullable=False)
    closes_at = db.Column(db.Time, nullable=False)
    # Edge cases (VLZ-49 T5): opens_at == closes_at significa abierto 24h;
    # se permite que closes_at < opens_at para cerraduras que cruzan medianoche.
