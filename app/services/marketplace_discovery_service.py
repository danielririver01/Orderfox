"""VLZ-51 [1.4]: descubrimiento del marketplace (categorías, tiendas, búsqueda).

Solo tiendas aprobadas (marketplace_status='approved' y marketplace_enabled).
Nunca se oculta una tienda por estado de horario: se marca is_open_now=false
(regla de cobertura sin muro).

Ranking justo (BACKLOG 1.4): solo criterios neutrales, en este orden:
  1. Disponibilidad: abiertas primero, cerradas al final (marcadas, no ocultas).
  2. Relevancia: match exacto de categoría/marca sobre match parcial.
  3. Calificación verificada de la tienda (solo reseñas 1-5 de pedidos
     entregados y tras la muestra mínima; se muestra «Nuevo» si no alcanza).
  4. Rotación de vendedores nuevos: los recién listados entran por turnos
     deterministas (estable dentro de la misma hora) a la primera pantalla.
  5. Desempate alfabético estable.

La nota del repartidor jamás entra aquí, y la suscripción web del SaaS nunca
influye: `plan_type`/`subscription_*` no se leen en este módulo.
"""
import hashlib
from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo

from sqlalchemy import or_
from sqlalchemy.orm import selectinload

from app.models import (
    BusinessHour,
    Category,
    MarketplaceCategory,
    Product,
    Restaurant,
    RestaurantMarketplaceCategory,
)

# --- Reglas del ranking justo ------------------------------------------------

# Muestra mínima de reseñas entregadas para mostrar una nota pública. Con menos,
# la tienda se muestra como «Nuevo» y no recibe ventaja ni castigo.
RATING_MIN_REVIEWS = 5
# Antigüedad (días) que cuenta como «vendedor nuevo» para la rotación.
NEW_SELLER_DAYS = 30
# Tope de tiendas de la misma categoría en la primera pantalla del listado.
FIRST_SCREEN_SIZE = 5
FIRST_SCREEN_MAX_PER_CATEGORY = 2


def _seller_rating(restaurant):
    """Calificación verificada de la tienda.

    La tabla de reseñas llega con [1.7]/D.2. Hasta entonces no hay fuente, así
    que toda tienda queda como «Nuevo» (sin ventaja ni castigo), que es
    exactamente lo que exige la aceptación para una tienda sin reseñas
    suficientes. Cuando exista, aquí se lee SOLO la nota de la tienda de
    reseñas sobre pedidos entregados; nunca la del repartidor.
    """
    reviews = getattr(restaurant, 'store_reviews', None) or []
    verified = [r for r in reviews if getattr(r, 'is_verified', False)]
    if len(verified) < RATING_MIN_REVIEWS:
        return None, len(verified)
    scores = [float(r.rating) for r in verified if 1 <= float(r.rating) <= 5]
    if not scores:
        return None, len(verified)
    return round(sum(scores) / len(scores), 2), len(scores)


def _is_new_seller(restaurant, now):
    created_at = restaurant.created_at
    if created_at is None:
        return False
    if created_at.tzinfo is None:
        created_at = created_at.replace(tzinfo=timezone.utc)
    return (now - created_at) <= timedelta(days=NEW_SELLER_DAYS)


def _rotation_boost(restaurant, bucket):
    """Cupo de rotación que recibe un vendedor nuevo dentro del bucket.

    Determinista: la misma tienda conserva el mismo cupo durante la hora y
    cambia al pasar la siguiente. Se usa para decidir, por turnos, qué
    vendedores nuevos se promueven a la primera pantalla.
    """
    digest = hashlib.sha256(f'{restaurant.id}:{bucket}'.encode()).digest()
    return int.from_bytes(digest[:4], 'big')


def _store_categories(restaurant):
    rows = RestaurantMarketplaceCategory.query.filter_by(restaurant_id=restaurant.id).all()
    return [row.category_id for row in rows]


def rank_stores(stores, now=None, category_id=None):
    """Ordena tiendas con el ranking justo. Devuelve la lista ordenada."""
    now_utc = now or datetime.now(timezone.utc)
    if now_utc.tzinfo is None:
        now_utc = now_utc.replace(tzinfo=timezone.utc)
    bucket = int(now_utc.timestamp() // 3600)

    enriched = []
    for store in stores:
        open_now = is_open_now(store, now=now_utc)
        cats = _store_categories(store)
        rating, review_count = _seller_rating(store)
        # Relevancia: la categoría pedida pesa más si la tienda la tiene.
        relevance = 1 if (category_id is not None and category_id in cats) else 0
        if getattr(store, '_q_exact', False):
            relevance += 1
        boost = _rotation_boost(store, bucket) if _is_new_seller(store, now_utc) else None
        enriched.append({
            'store': store, 'open': open_now, 'rating': rating,
            'review_count': review_count, 'is_new': rating is None,
            'relevance': relevance, 'boost': boost, 'cats': cats,
        })

    # 1) abiertas primero, 3) mejor nota, 2) relevancia. La nota solo desempata
    #    entre tiendas que ya superaron la muestra mínima.
    enriched.sort(key=lambda e: (
        not e['open'],
        -e['relevance'],
        -(e['rating'] if e['rating'] is not None else 0.0),
        e['store'].name.lower(),
    ))

    # 4) Rotación de vendedores nuevos: por turnos deterministas, un nuevo
    #    entra a la primera pantalla sin desplazar a los que ya estaban
    #    abiertos y mejor valorados más allá de un cupo.
    nuevos = [e for e in enriched if e['boost'] is not None]
    if nuevos and len(enriched) > 1:
        nuevos.sort(key=lambda e: e['boost'])
        cupos = min(len(nuevos), max(1, FIRST_SCREEN_SIZE // 2))
        promovidos = nuevos[:cupos]
        resto = [e for e in enriched if e not in promovidos]
        # Encajan al final de la primera pantalla, respetando el orden justo.
        cabeza = resto[:max(0, FIRST_SCREEN_SIZE - len(promovidos))]
        cola = resto[max(0, FIRST_SCREEN_SIZE - len(promovidos)):]
        enriched = cabeza + promovidos + cola

    return enriched


def apply_first_screen_cap(entries, size=FIRST_SCREEN_SIZE,
                           max_per_category=FIRST_SCREEN_MAX_PER_CATEGORY):
    """Tope de posiciones por tienda/categoría en la primera pantalla.

    Dentro de la primera pantalla, una categoría no ocupa más de
    `max_per_category` cupos. El cupo liberado lo toma la siguiente tienda
    (normalmente de otra categoría). Ninguna tienda se descarta.
    """
    if not entries:
        return entries
    head, pending, deferred = [], list(entries), []
    seen_categories = {}
    while pending and len(head) < size:
        entry = pending.pop(0)
        cat = entry.get('primary_category')
        if cat is not None and seen_categories.get(cat, 0) >= max_per_category:
            deferred.append(entry)  # baja al listado, nunca se descarta
            continue
        if cat is not None:
            seen_categories[cat] = seen_categories.get(cat, 0) + 1
        head.append(entry)
    return head + deferred + pending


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
    stores = query.all()
    for store in stores:
        store._q_exact = bool(q) and store.name.casefold() == q.casefold()
    ranked = rank_stores(stores, now=now, category_id=category_id)
    entries = []
    for item in ranked:
        summary = _store_summary(item['store'], now=now)
        summary['rating'] = item['rating']
        summary['review_count'] = item['review_count']
        summary['is_new'] = item['is_new']
        summary['badge'] = 'Nuevo' if item['is_new'] else None
        summary['category_ids'] = item['cats']
        entries.append({**summary, 'primary_category': item['cats'][0] if item['cats'] else None})
    return _strip_internal(apply_first_screen_cap(entries))


def _strip_internal(entries):
    """Quita claves solo de uso interno antes de responder al cliente."""
    return [{k: v for k, v in e.items() if k != 'primary_category'} for e in entries]


def _store_summary(restaurant, now=None):
    rating, review_count = _seller_rating(restaurant)
    return {
        'id': restaurant.id,
        'name': restaurant.name,
        'slug': restaurant.slug,
        'address': restaurant.address,
        'cover_image': restaurant.cover_image,
        'zone_id': restaurant.zone_id,
        'marketplace_status': restaurant.marketplace_status,
        'is_open_now': is_open_now(restaurant, now=now),
        'rating': rating,
        'review_count': review_count,
        'is_new': rating is None,
        'badge': 'Nuevo' if rating is None else None,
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
        .options(selectinload(Product.modifiers)) \
        .order_by(Product.name).all()
    categories = Category.query.filter_by(restaurant_id=store.id, is_active=True) \
        .order_by(Category.sort_order).all()
    return {
        'store': {**_store_summary(store, now=now), 'category_ids': _store_categories(store)},
        'categories': [{'id': c.id, 'name': c.name} for c in categories],
        'products': [{
            'id': p.id, 'name': p.name, 'description': p.description,
            'price': p.price, 'category_id': p.category_id,
            'image_url': p.image_url,
            'modifiers': [{'id': m.id, 'name': m.name, 'price': m.extra_price}
                          for m in sorted(p.modifiers, key=lambda item: item.id) if m.is_active],
            'is_available': p.is_active and not getattr(p, 'is_sold_out', False),
        } for p in products],
    }


def search(q, now=None):
    like = f'%{q}%'
    stores = Restaurant.query.filter(
        Restaurant.marketplace_enabled.is_(True),
        Restaurant.marketplace_status == 'approved',
        Restaurant.name.ilike(like),
    ).all()
    for store in stores:
        store._q_exact = store.name.casefold() == q.casefold()
    ranked = rank_stores(stores, now=now)
    products = Product.query.join(Restaurant, Product.restaurant_id == Restaurant.id).filter(
        Restaurant.marketplace_enabled.is_(True),
        Restaurant.marketplace_status == 'approved',
        Product.is_active.is_(True),
        or_(Product.name.ilike(like), Product.description.ilike(like)),
    ).order_by(Product.name).all()
    return {
        'stores': [{
            **_store_summary(item['store'], now=now),
            'category_ids': _store_categories(item['store']),
        } for item in ranked],
        'products': [{
            'id': p.id, 'name': p.name, 'price': p.price,
            'image_url': p.image_url,
            'restaurant_id': p.restaurant_id, 'restaurant_name': p.restaurant.name,
        } for p in products],
    }


def featured_products(limit=12):
    """Productos marcados como destacados («Más pedido») por comercios publicados."""
    rows = (
        Product.query
        .join(Restaurant, Product.restaurant_id == Restaurant.id)
        .filter(
            Product.is_active.is_(True),
            Product.is_featured.is_(True),
            Restaurant.marketplace_enabled.is_(True),
            Restaurant.marketplace_status == 'approved',
        )
        .order_by(Product.name)
        .limit(limit)
        .all()
    )
    return [{
        'id': p.id, 'name': p.name, 'price': p.price,
        'image_url': p.image_url,
        'restaurant_id': p.restaurant_id, 'restaurant_name': p.restaurant.name,
    } for p in rows]
