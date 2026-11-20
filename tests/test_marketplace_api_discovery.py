"""VLZ-51 [1.4]: API v1 de descubrimiento del marketplace."""
from datetime import datetime, time, timedelta, timezone

from app.models import (
    BusinessHour, MarketplaceCategory, Product, Restaurant,
    RestaurantMarketplaceCategory, db,
)
from app.services import marketplace_discovery_service as discovery


def _approved_store(name='Tienda Demo', **kwargs):
    defaults = dict(
        name=name, slug=name.lower().replace(' ', '-'), whatsapp_phone='3000000000',
        marketplace_enabled=True, marketplace_status='approved', is_open=True,
    )
    defaults.update(kwargs)
    store = Restaurant(**defaults)
    db.session.add(store)
    db.session.flush()
    return store


def test_categories(client, db):
    db.session.add(MarketplaceCategory(name='Comida', slug='comida'))
    db.session.commit()
    resp = client.get('/api/v1/marketplace/categories')
    assert resp.status_code == 200
    data = resp.get_json()['data']
    assert any(c['slug'] == 'comida' for c in data)


def test_stores_solo_aprobadas(client, db, sample_restaurant):
    _approved_store('Abierta SA')
    # sample_restaurant: no tiene marketplace habilitado -> no debe aparecer
    resp = client.get('/api/v1/marketplace/stores')
    assert resp.status_code == 200
    names = [s['name'] for s in resp.get_json()['data']]
    assert 'Abierta SA' in names
    assert sample_restaurant.name not in names


def test_stores_filtro_categoria(client, db):
    cat = MarketplaceCategory(name='Comida', slug='comida')
    db.session.add(cat)
    store = _approved_store('Tienda Cat')
    store.cover_image = '/static/uploads/tienda-cat.jpg'
    db.session.add(RestaurantMarketplaceCategory(restaurant_id=store.id, category_id=1))
    db.session.commit()
    resp = client.get('/api/v1/marketplace/stores?category_id=1')
    rows = resp.get_json()['data']
    assert [row['name'] for row in rows] == ['Tienda Cat']
    assert rows[0]['category_ids'] == [cat.id]
    assert rows[0]['cover_image'] == store.cover_image


def test_tienda_cerrada_se_muestra_marcada(client, db):
    store = _approved_store('Cerrada Hoy')
    # Horario que ya cerró (ayer no aplica; hoy fuera de rango)
    db.session.add(BusinessHour(restaurant_id=store.id, weekday=__import__('datetime').datetime.now().weekday(),
                                opens_at=time(0, 1), closes_at=time(0, 2)))
    db.session.commit()
    resp = client.get('/api/v1/marketplace/stores')
    data = {s['name']: s for s in resp.get_json()['data']}
    assert data['Cerrada Hoy']['is_open_now'] is False  # marcada, no oculta


def test_store_detail_con_productos(client, db, sample_restaurant):
    store = _approved_store('Tienda Detalle')
    from app.models import Category
    cat = Category(restaurant_id=store.id, name='Bebidas')
    db.session.add(cat)
    db.session.flush()
    db.session.add(Product(restaurant_id=store.id, category_id=cat.id, name='Agua', price=3000))
    db.session.commit()
    resp = client.get(f'/api/v1/marketplace/stores/{store.id}')
    assert resp.status_code == 200
    data = resp.get_json()['data']
    assert data['store']['name'] == 'Tienda Detalle'
    assert any(p['name'] == 'Agua' for p in data['products'])


def test_store_detail_incluye_categorias_del_comercio(client, db):
    store = _approved_store('Tienda Categorías Detalle')
    cat = MarketplaceCategory(name='Pizza', slug='pizza-detalle')
    db.session.add(cat)
    db.session.flush()
    db.session.add(RestaurantMarketplaceCategory(restaurant_id=store.id, category_id=cat.id))
    db.session.commit()
    data = client.get(f'/api/v1/marketplace/stores/{store.id}').get_json()['data']
    assert data['store']['category_ids'] == [cat.id]


def test_store_detail_404_si_no_aprobada(client, db, sample_restaurant):
    resp = client.get(f'/api/v1/marketplace/stores/{sample_restaurant.id}')
    assert resp.status_code == 404


def test_search(client, db):
    _approved_store('Pizzería Sol')
    resp = client.get('/api/v1/marketplace/search?q=pizz')
    assert resp.status_code == 200
    names = [s['name'] for s in resp.get_json()['data']['stores']]
    assert 'Pizzería Sol' in names
    # sin q -> 400
    assert client.get('/api/v1/marketplace/search').status_code == 400


def test_search_incluye_imagen_y_precio_de_producto(client, db):
    from app.models import Category
    store = _approved_store('Burger Demo')
    cat = Category(restaurant_id=store.id, name='Hamburguesas')
    db.session.add(cat)
    db.session.flush()
    db.session.add(Product(restaurant_id=store.id, category_id=cat.id,
                           name='Hamburguesa clásica', price=18900,
                           image_url='/static/uploads/demo-burger.jpg'))
    db.session.commit()
    products = client.get('/api/v1/marketplace/search?q=hamburguesa').get_json()['data']['products']
    assert len(products) == 1
    assert products[0]['name'] == 'Hamburguesa clásica'
    assert products[0]['price'] == 18900
    assert products[0]['image_url'] == '/static/uploads/demo-burger.jpg'
    assert products[0]['restaurant_name'] == 'Burger Demo'


def test_search_incluye_categorias_del_comercio(client, db):
    from app.models import Category
    store = _approved_store('Burger Categorías')
    cat = MarketplaceCategory(name='Hamburguesas', slug='hamburguesas-search')
    db.session.add(cat)
    db.session.flush()
    db.session.add(RestaurantMarketplaceCategory(restaurant_id=store.id, category_id=cat.id))
    db.session.commit()
    stores = client.get('/api/v1/marketplace/search?q=burger').get_json()['data']['stores']
    assert stores[0]['category_ids'] == [cat.id]


def test_featured_products_solo_destacados_de_tiendas_aprobadas(client, db):
    from app.models import Category
    store = _approved_store('Tienda Destacada')
    plain = _approved_store('Tienda Normal')
    cat = Category(restaurant_id=store.id, name='Comida')
    db.session.add(cat)
    db.session.flush()
    db.session.add(Product(restaurant_id=store.id, category_id=cat.id,
                           name='Producto Estrella', price=12000, is_featured=True,
                           image_url='/static/uploads/estrella.jpg'))
    db.session.add(Product(restaurant_id=store.id, category_id=cat.id,
                           name='Producto Común', price=9000))
    # Producto destacado de una tienda no publicada: no debe salir.
    db.session.add(Product(restaurant_id=plain.id, category_id=cat.id,
                           name='Oculto', price=1000, is_featured=True))
    plain.marketplace_enabled = False
    db.session.commit()

    rows = client.get('/api/v1/marketplace/products/featured').get_json()['data']
    assert [row['name'] for row in rows] == ['Producto Estrella']
    assert rows[0]['image_url'] == '/static/uploads/estrella.jpg'
    assert rows[0]['restaurant_name'] == 'Tienda Destacada'

    limited = client.get('/api/v1/marketplace/products/featured?limit=1').get_json()['data']
    assert len(limited) == 1


def test_openapi_documenta_destacados(client):
    spec = client.get('/api/v1/marketplace/openapi.json').get_json()
    assert spec['paths']['/products/featured']['get']['operationId'] == 'listFeaturedProducts'
    assert 'FeaturedProductList' in spec['components']['schemas']


def test_openapi_publicado(client):
    resp = client.get('/api/v1/marketplace/openapi.json')
    assert resp.status_code == 200
    spec = resp.get_json()
    assert spec['openapi'] == '3.0.3'
    assert spec['servers'][0]['url'] == '/api/v1/marketplace'
    assert '/stores/{store_id}' in spec['paths']
    assert spec['paths']['/delivery/quote']['post']['requestBody']['required'] is True
    assert 'DeliveryQuoteRequest' in spec['components']['schemas']


# --- Ranking justo (VLZ-51) --------------------------------------------------


class _FakeReview:
    def __init__(self, rating, verified=True):
        self.rating = rating
        self.is_verified = verified


def test_selector_de_abiertas_primero_y_cerradas_marcadas(monkeypatch):
    """Una tienda cerrada ahora se marca y queda después de las abiertas."""
    now = datetime(2026, 11, 9, 15, 0, tzinfo=timezone.utc)  # martes 15:00 UTC
    abierta = type('S', (), {'id': 1, 'name': 'Zeta Abierta', 'slug': 'z', 'address': None,
                             'zone_id': None, 'marketplace_status': 'approved',
                             'created_at': now - timedelta(days=400)})()
    cerrada = type('S', (), {'id': 2, 'name': 'Alfa Cerrada', 'slug': 'a', 'address': None,
                             'zone_id': None, 'marketplace_status': 'approved',
                             'created_at': now - timedelta(days=400)})()
    monkeypatch.setattr(discovery, 'is_open_now', lambda store, now=None: store.id == 1)
    monkeypatch.setattr(discovery, '_store_categories', lambda store: [])
    monkeypatch.setattr(discovery, '_seller_rating', lambda store: (None, 0))

    ranked = discovery.rank_stores([cerrada, abierta], now=now)
    assert [e['store'].name for e in ranked] == ['Zeta Abierta', 'Alfa Cerrada']
    assert ranked[0]['open'] is True
    assert ranked[1]['open'] is False  # marcada, no oculta


def test_tienda_sin_resenas_suficientes_se_muestra_nuevo(client, db):
    _approved_store('Tienda Nueva')
    db.session.commit()
    data = client.get('/api/v1/marketplace/stores').get_json()['data']
    tienda = next(s for s in data if s['name'] == 'Tienda Nueva')
    assert tienda['is_new'] is True
    assert tienda['badge'] == 'Nuevo'
    assert tienda['rating'] is None
    assert tienda['review_count'] == 0


def test_calificacion_requiere_muestra_minima():
    class _Store:
        id = 1
        store_reviews = [_FakeReview(5)] * (discovery.RATING_MIN_REVIEWS - 1)

    assert discovery._seller_rating(_Store()) == (None, discovery.RATING_MIN_REVIEWS - 1)

    class _Full(_Store):
        store_reviews = [_FakeReview(4)] * discovery.RATING_MIN_REVIEWS

    assert discovery._seller_rating(_Full()) == (4.0, discovery.RATING_MIN_REVIEWS)


def test_calificacion_ignora_resenas_no_verificadas():
    class _Store:
        id = 1
        store_reviews = [_FakeReview(5, verified=False)] * 10

    assert discovery._seller_rating(_Store()) == (None, 0)


def test_suscripcion_web_no_influye_en_el_orden(client, db):
    """Regla dura: ni plan_type ni suscripción mueven posiciones."""
    ahora = datetime.now(timezone.utc)
    vieja = ahora - timedelta(days=400)
    # Ambas con el mismo perfil; una con plan premium y suscripción vigente.
    db.session.add(Restaurant(
        name='Alfa Base', slug='alfa-base', whatsapp_phone='3000000001',
        marketplace_enabled=True, marketplace_status='approved', is_open=True,
        plan_type='emprendedor', created_at=vieja,
    ))
    db.session.add(Restaurant(
        name='Beta Premium', slug='beta-premium', whatsapp_phone='3000000002',
        marketplace_enabled=True, marketplace_status='approved', is_open=True,
        plan_type='premium', subscription_expires_at=ahora + timedelta(days=365),
        subscription_state='active', created_at=vieja,
    ))
    db.session.commit()
    names = [s['name'] for s in client.get('/api/v1/marketplace/stores').get_json()['data']]
    assert names == ['Alfa Base', 'Beta Premium']  # orden alfabético, sin ventaja de pago


def test_vendedor_nuevo_rota_hacia_la_primera_pantalla(monkeypatch):
    """Una tienda nueva sube posiciones al rotar y llega a la primera pantalla."""
    now = datetime.now(timezone.utc)
    # El ranking no debe tocar la BD en esta prueba: horarios y categorías fijos.
    monkeypatch.setattr(discovery, 'is_open_now', lambda store, now=None: True)
    monkeypatch.setattr(discovery, '_store_categories', lambda store: [])
    monkeypatch.setattr(discovery, '_seller_rating', lambda store: (None, 0))

    def _store(sid, name, days_old):
        s = type('S', (), {})()
        s.id, s.name, s.is_open = sid, name, True
        s.created_at = now - timedelta(days=days_old)
        return s

    # 8 tiendas antiguas con nombre anterior alfabéticamente a la nueva.
    old = [_store(i, f'A{i:02d}', 400) for i in range(1, 9)]
    nueva = _store(99, 'Zeta Nueva', 1)

    alcanzo_primera = False
    for hour in range(48):
        ranked = discovery.rank_stores(old + [nueva], now=now + timedelta(hours=hour))
        pos = [e['store'].id for e in ranked].index(99)
        if pos < discovery.FIRST_SCREEN_SIZE:
            alcanzo_primera = True
            break
    assert alcanzo_primera, 'la tienda nueva nunca apareció en primera pantalla'


def test_rotacion_es_determinista_dentro_de_la_misma_hora():
    ahora = datetime.now(timezone.utc)
    store = type('S', (), {'id': 7, 'name': 'X', 'created_at': ahora})()
    b1 = discovery._rotation_boost(store, 100)
    b2 = discovery._rotation_boost(store, 100)
    assert b1 == b2


def test_tope_de_posiciones_por_categoria_mueve_exceso_al_final():
    entries = [
        {'id': 1, 'primary_category': 10},
        {'id': 2, 'primary_category': 10},
        {'id': 3, 'primary_category': 10},  # excede el tope -> al final
        {'id': 4, 'primary_category': 20},
        {'id': 5, 'primary_category': 30},
        {'id': 6, 'primary_category': 40},
    ]
    result = discovery.apply_first_screen_cap(entries)
    result_ids = [e['id'] for e in result]
    # La 3 es el tercer cupo de la categoría 10: sale de la primera pantalla.
    head = result_ids[:discovery.FIRST_SCREEN_SIZE]
    assert 3 not in head, head
    assert result_ids[:discovery.FIRST_SCREEN_SIZE] == [1, 2, 4, 5, 6]
    assert result_ids[-1] == 3  # diferida al final, no descartada
    assert result_ids[discovery.FIRST_SCREEN_SIZE] == 3  # diferida, no descartada
    assert len(result_ids) == len(entries)


def test_search_ordena_con_ranking_justo(client, db):
    ahora = datetime.now(timezone.utc)
    db.session.add(Restaurant(
        name='Pizza Cerrada', slug='pizza-cerrada', whatsapp_phone='3000000011',
        marketplace_enabled=True, marketplace_status='approved', is_open=False,
        created_at=ahora - timedelta(days=400),
    ))
    db.session.add(Restaurant(
        name='Pizza Abierta', slug='pizza-abierta', whatsapp_phone='3000000012',
        marketplace_enabled=True, marketplace_status='approved', is_open=True,
        created_at=ahora - timedelta(days=400),
    ))
    db.session.commit()
    names = [s['name'] for s in client.get('/api/v1/marketplace/search?q=pizza').get_json()['data']['stores']]
    assert names == ['Pizza Abierta', 'Pizza Cerrada']

