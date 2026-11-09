"""VLZ-51 [1.4]: descubrimiento del marketplace (categorías, tiendas, búsqueda).

Solo tiendas aprobadas (marketplace_status='approved' y marketplace_enabled).
Nunca se oculta una tienda por estado de horario: se marca is_open_now=false
(regla de cobertura sin muro).
"""
from datetime import datetime
from zoneinfo import ZoneInfo

from sqlalchemy import or_

from app.models import (
    BusinessHour, Category, MarketplaceCategory, Product, Restaurant,
    RestaurantMarketplaceCategory, db,
)


def is_open_now(restaurant, now=None):
    """Calcula si la tienda está abierta ahora según business_hours.

    opens_at == closes_at significa 24h. Si no hay horarios cargados,
    cae al flag legacy is_open para no romper tiendas sin M2.
    """
    # Horario comercial de Colombia, independientemente de la zona horaria del host.
    local_now = now or datetime.now(ZoneInfo('America/Bogota'))
    if local_now.tzinfo is not None:
        local_now = local_now.astimezone(ZoneInfo('America/Bogota'))
    current = local_now.time().replace(tzinfo=None)
    weekday = local_now.weekday()  # 0=lunes ... 6=domingo

    today = BusinessHour.query.filter_by(restaurant_id=restaurant.id, weekday=weekday).all()
    yesterday = BusinessHour.query.filter_by(
        restaurant_id=restaurant.id, weekday=(weekday - 1) % 7
    ).all()
    if not today and not yesterday:
        return bool(restaurant.is_open)

    for h in today:
        if h.opens_at == h.closes_at:
            return True  # 24h
        if h.opens_at < h.closes_at and h.opens_at <= current < h.closes_at:
            return True
        if h.opens_at > h.closes_at and current >= h.opens_at:
            return True  # turno de hoy que cruza medianoche
    for h in yesterday:
        if h.opens_at > h.closes_at and current < h.closes_at:
            return True  # tramo después de medianoche del turno de ayer
    return False


def list_categories():
    return MarketplaceCategory.query.order_by(MarketplaceCategory.name).all()


def list_stores(category_id=None, q=None, zone_id=None, now=None):
    query = Restaurant.query.filter(
        Restaurant.marketplace_enabled.is_(True),
        Restaurant.marketplace_status == 'approved',
    )
    if zone_id is not None:
        query = query.filter(Restaurant.zone_id == zone_id)
    if category_id is not None:
        query = query.join(RestaurantMarketplaceCategory,
                           RestaurantMarketplaceCategory.restaurant_id == Restaurant.id)
        query = query.filter(RestaurantMarketplaceCategory.category_id == category_id)
    if q:
        like = f'%{q}%'
        query = query.filter(Restaurant.name.ilike(like))
    stores = query.order_by(Restaurant.name).all()
    return [_store_summary(s, now=now) for s in stores]


def _store_summary(restaurant, now=None):
    return {
        'id': restaurant.id,
        'name': restaurant.name,
        'slug': restaurant.slug,
        'address': restaurant.address,
        'zone_id': restaurant.zone_id,
        'marketplace_status': restaurant.marketplace_status,
        'is_open_now': is_open_now(restaurant, now=now),
    }


def get_store_detail(store_id, now=None):
    store = Restaurant.query.filter(
        Restaurant.id == store_id,
        Restaurant.marketplace_enabled.is_(True),
        Restaurant.marketplace_status == 'approved',
    ).first()
    if store is None:
        return None
    products = Product.query.filter_by(restaurant_id=store.id, is_active=True) \
        .order_by(Product.name).all()
    categories = Category.query.filter_by(restaurant_id=store.id, is_active=True) \
        .order_by(Category.sort_order).all()
    return {
        'store': _store_summary(store, now=now),
        'categories': [{'id': c.id, 'name': c.name} for c in categories],
        'products': [{
            'id': p.id, 'name': p.name, 'description': p.description,
            'price': p.price, 'category_id': p.category_id,
            'is_available': p.is_active and not getattr(p, 'is_sold_out', False),
        } for p in products],
    }


def search(q, now=None):
    like = f'%{q}%'
    stores = Restaurant.query.filter(
        Restaurant.marketplace_enabled.is_(True),
        Restaurant.marketplace_status == 'approved',
        Restaurant.name.ilike(like),
    ).order_by(Restaurant.name).all()
    products = Product.query.join(Restaurant, Product.restaurant_id == Restaurant.id).filter(
        Restaurant.marketplace_enabled.is_(True),
        Restaurant.marketplace_status == 'approved',
        Product.is_active.is_(True),
        or_(Product.name.ilike(like), Product.description.ilike(like)),
    ).order_by(Product.name).all()
    return {
        'stores': [_store_summary(s, now=now) for s in stores],
        'products': [{
            'id': p.id, 'name': p.name, 'price': p.price,
            'restaurant_id': p.restaurant_id, 'restaurant_name': p.restaurant.name,
        } for p in products],
    }
