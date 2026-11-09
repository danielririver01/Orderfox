"""VLZ-51 [1.4]: API v1 de descubrimiento del marketplace."""
from datetime import time

from app.models import (
    BusinessHour, MarketplaceCategory, Product, Restaurant,
    RestaurantMarketplaceCategory, db,
)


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
    db.session.add(RestaurantMarketplaceCategory(restaurant_id=store.id, category_id=1))
    db.session.commit()
    resp = client.get('/api/v1/marketplace/stores?category_id=1')
    names = [s['name'] for s in resp.get_json()['data']]
    assert names == ['Tienda Cat']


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


def test_openapi_publicado(client):
    resp = client.get('/api/v1/marketplace/openapi.json')
    assert resp.status_code == 200
    spec = resp.get_json()
    assert spec['openapi'] == '3.0.3'
    assert spec['servers'][0]['url'] == '/api/v1/marketplace'
    assert '/stores/{store_id}' in spec['paths']
    assert spec['paths']['/delivery/quote']['post']['requestBody']['required'] is True
    assert 'DeliveryQuoteRequest' in spec['components']['schemas']
