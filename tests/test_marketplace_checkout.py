"""VLZ-57 P3: contrato de `POST /api/v1/marketplace/cart/quote`.

Cubre la aceptación del carrito en su cara HTTP: JWT de cliente obligatorio,
totales calculados por el servidor, umbral de domicilio sobre productos y la
tabla de códigos de error del handoff §4.1. Cotizar no crea pedido.
"""
import pytest
from flask_jwt_extended import create_access_token

from app.models import (
    Category,
    Customer,
    CustomerAddress,
    DeliveryZone,
    Modifier,
    Order,
    Product,
    Restaurant,
)

URL = '/api/v1/marketplace/cart/quote'
STORE_POINT = 'POINT(-75.57 6.25)'
NEAR = {'lat': 6.259, 'lng': -75.57}    # ~1 km → promesa
FAR = {'lat': 6.34, 'lng': -75.57}      # ~10 km → extendida


# ─────────────────────────────── helpers ────────────────────────────────

def _store(**kwargs):
    defaults = {
        'name': 'Ramen House', 'slug': 'ramen-house', 'whatsapp_phone': '3000000000',
        'marketplace_enabled': True, 'marketplace_status': 'approved', 'is_open': True,
        'location': STORE_POINT,
    }
    defaults.update(kwargs)
    store = Restaurant(**defaults)
    return store


@pytest.fixture
def shop(db):
    """Tienda aprobada con un producto y un modificador."""
    store = _store()
    db.session.add(store)
    db.session.flush()
    product = Product(
        restaurant_id=store.id,
        category=Category(restaurant_id=store.id, name='Principal', sort_order=1, is_active=True),
        name='Ramen', price=12000, is_active=True,
    )
    db.session.add(product)
    db.session.flush()
    modifier = Modifier(
        restaurant_id=store.id, product=product, name='Huevo',
        extra_price=1500, is_active=True,
    )
    db.session.add(modifier)
    db.session.commit()
    return store, product, modifier


@pytest.fixture
def buyer(db):
    customer = Customer(name='María Gómez', phone='+573001112233')
    db.session.add(customer)
    db.session.commit()
    return customer


def _auth(customer):
    token = create_access_token(
        identity=f'customer:{customer.id}', additional_claims={'actor': 'customer'})
    return {'Authorization': f'Bearer {token}'}


def _body(store, product, *, quantity=2, modifier=None, delivery=None, **extra):
    payload = {
        'store_id': store.id,
        'items': [{
            'product_id': product.id,
            'quantity': quantity,
            'modifier_ids': [modifier.id] if modifier is not None else [],
        }],
        'delivery': delivery or dict(NEAR),
    }
    payload.update(extra)
    return payload


# ───────────────────────────────  auth ──────────────────────────────────

def test_cotizar_exige_jwt_de_cliente_activo(client, db, shop, buyer):
    store, product, _ = shop
    payload = _body(store, product)

    assert client.post(URL, json=payload).status_code == 401

    # Un token del panel (identity numérica) jamás resuelve como cliente.
    panel = create_access_token(identity=str(buyer.id))
    response = client.post(URL, json=payload, headers={'Authorization': f'Bearer {panel}'})
    assert response.status_code == 401
    assert response.get_json()['error_code'] == 'CUSTOMER_AUTH_REQUIRED'

    buyer.is_active = False
    db.session.commit()
    assert client.post(URL, json=payload, headers=_auth(buyer)).status_code == 401


# ─────────────────────────── cotización feliz ───────────────────────────

def test_cotiza_total_con_domicilio_sin_crear_pedido(client, db, shop, buyer):
    store, product, modifier = shop

    response = client.post(URL, json=_body(store, product, modifier=modifier),
                           headers=_auth(buyer))

    assert response.status_code == 200
    data = response.get_json()['data']
    assert data['store'] == {'id': store.id, 'name': 'Ramen House', 'is_open': True}
    assert data['subtotal'] == (12000 + 1500) * 2
    assert data['items'][0]['unit_price'] == 13500
    assert data['items'][0]['modifiers'] == [{'id': modifier.id, 'name': 'Huevo', 'price': 1500}]
    assert data['delivery']['zone'] == 'promise'
    assert data['delivery']['free_delivery_threshold'] == 40000
    assert data['delivery']['charged_delivery_fee'] > 0
    assert data['service_fee'] == 0
    assert data['total'] == data['subtotal'] + data['delivery']['charged_delivery_fee']
    assert data['currency'] == 'COP'
    # Cotizar nunca crea pedido.
    assert Order.query.count() == 0


def test_umbral_de_domicilio_gratis_end_to_end(client, db, shop, buyer):
    store, product, _ = shop
    product.price = 20000
    db.session.commit()

    justo_debajo = client.post(
        URL, json=_body(store, product, quantity=1), headers=_auth(buyer)).get_json()['data']
    exacto = client.post(
        URL, json=_body(store, product, quantity=2), headers=_auth(buyer)).get_json()['data']

    assert justo_debajo['subtotal'] == 20000
    assert justo_debajo['delivery']['free_delivery'] is False
    assert justo_debajo['delivery']['charged_delivery_fee'] == justo_debajo['delivery']['quoted_delivery_fee']

    assert exacto['subtotal'] == 40000
    assert exacto['delivery']['free_delivery'] is True
    assert exacto['delivery']['charged_delivery_fee'] == 0
    assert exacto['delivery']['quoted_delivery_fee'] > 0
    assert exacto['total'] == 40000


def test_domicilio_gratis_tambien_en_zona_extendida(client, db, shop, buyer):
    store, product, _ = shop
    product.price = 40000
    db.session.commit()

    data = client.post(URL, json=_body(store, product, quantity=1, delivery=dict(FAR)),
                       headers=_auth(buyer)).get_json()['data']

    assert data['delivery']['zone'] == 'extended'
    assert data['delivery']['free_delivery'] is True
    assert data['delivery']['charged_delivery_fee'] == 0


def test_precios_del_cliente_se_ignoran(client, db, shop, buyer):
    store, product, _ = shop
    payload = _body(store, product, quantity=2)
    payload['items'][0].update({'price': 1, 'unit_price': 1, 'subtotal': 2})
    payload['subtotal'] = 2
    payload['total'] = 2

    data = client.post(URL, json=payload, headers=_auth(buyer)).get_json()['data']

    assert data['subtotal'] == 24000
    assert data['total'] > 2
    assert Order.query.count() == 0


def test_usa_direccion_guardada_del_cliente(client, db, shop, buyer):
    store, product, _ = shop
    address = CustomerAddress(
        customer_id=buyer.id, label='Casa', address='Calle 1 #2-3',
        location='POINT(-75.57 6.259)')
    db.session.add(address)
    db.session.commit()

    data = client.post(URL, json=_body(store, product, delivery={'address_id': address.id}),
                       headers=_auth(buyer)).get_json()['data']

    assert data['delivery']['zone'] == 'promise'


# ────────────────────────── tabla de errores ────────────────────────────

def _error_of(response):
    body = response.get_json()
    assert body['success'] is False
    assert isinstance(body['message'], str) and body['message']
    return body['error_code']


def test_store_id_ausente_o_invalido(client, shop, buyer):
    for store_id in (None, 'ocho', 0, -3, True):
        response = client.post(URL, json={'store_id': store_id, 'items': []},
                               headers=_auth(buyer))
        assert response.status_code == 400
        assert _error_of(response) == 'STORE_REQUIRED'

    # Sin body JSON tampoco revienta.
    assert client.post(URL, data='no-json', headers=_auth(buyer)).status_code == 400


def test_carrito_vacio(client, shop, buyer):
    store, _, _ = shop
    response = client.post(URL, json={'store_id': store.id, 'items': [], 'delivery': dict(NEAR)},
                           headers=_auth(buyer))

    assert response.status_code == 400
    assert _error_of(response) == 'CART_EMPTY'


def test_carrito_demasiado_grande(client, shop, buyer):
    store, product, _ = shop
    items = [{'product_id': product.id + i, 'quantity': 1} for i in range(51)]

    response = client.post(URL, json={'store_id': store.id, 'items': items,
                                      'delivery': dict(NEAR)}, headers=_auth(buyer))

    assert response.status_code == 400
    assert _error_of(response) == 'CART_TOO_LARGE'


def test_quantity_invalida(client, shop, buyer):
    store, product, _ = shop
    response = client.post(URL, json=_body(store, product, quantity=2.5), headers=_auth(buyer))

    assert response.status_code == 400
    assert _error_of(response) == 'INVALID_ITEM'


def test_producto_agotado(client, db, shop, buyer):
    store, product, _ = shop
    product.is_sold_out = True
    db.session.commit()

    response = client.post(URL, json=_body(store, product), headers=_auth(buyer))

    assert response.status_code == 400
    assert _error_of(response) == 'INVALID_ITEM'


def test_producto_de_otra_tienda(client, db, shop, buyer):
    store, _, _ = shop
    otra = _store(name='Otra Tienda', slug='otra-tienda')
    db.session.add(otra)
    db.session.flush()
    ajeno = Product(
        restaurant_id=otra.id,
        category=Category(restaurant_id=otra.id, name='Cat', sort_order=1, is_active=True),
        name='Ceviche', price=20000, is_active=True,
    )
    db.session.add(ajeno)
    db.session.commit()

    response = client.post(URL, json={'store_id': store.id, 'items': [
        {'product_id': ajeno.id, 'quantity': 1}], 'delivery': dict(NEAR)}, headers=_auth(buyer))

    assert response.status_code == 400
    assert _error_of(response) == 'CART_STORE_MISMATCH'


def test_modificador_de_otro_producto(client, db, shop, buyer):
    store, product, _ = shop
    otro = Product(
        restaurant_id=store.id,
        category=Category(restaurant_id=store.id, name='Extras', sort_order=2, is_active=True),
        name='Gyoza', price=8000, is_active=True,
    )
    db.session.add(otro)
    db.session.flush()
    ajeno = Modifier(restaurant_id=store.id, product=otro, name='Salsa',
                     extra_price=500, is_active=True)
    db.session.add(ajeno)
    db.session.commit()

    payload = _body(store, product)
    payload['items'][0]['modifier_ids'] = [ajeno.id]
    response = client.post(URL, json=payload, headers=_auth(buyer))

    assert response.status_code == 400
    assert _error_of(response) == 'INVALID_MODIFIER'


def test_delivery_requerido(client, shop, buyer):
    store, product, _ = shop
    payload = _body(store, product)
    payload.pop('delivery')

    response = client.post(URL, json=payload, headers=_auth(buyer))

    assert response.status_code == 400
    assert _error_of(response) == 'DELIVERY_REQUIRED'


def test_coordenadas_invalidas(client, shop, buyer):
    store, product, _ = shop
    for delivery in ({'lat': 'norte', 'lng': -75.57}, {'lat': 120, 'lng': -75.57}):
        response = client.post(URL, json=_body(store, product, delivery=delivery),
                               headers=_auth(buyer))
        assert response.status_code == 400
        assert _error_of(response) == 'INVALID_COORDINATES'


def test_direccion_de_otro_cliente(client, db, shop, buyer):
    store, product, _ = shop
    intruso = Customer(name='Intruso', phone='+573009998877')
    db.session.add(intruso)
    db.session.commit()
    address = CustomerAddress(
        customer_id=intruso.id, label='Ajena', address='Calle 9', location=STORE_POINT)
    db.session.add(address)
    db.session.commit()

    response = client.post(URL, json=_body(store, product, delivery={'address_id': address.id}),
                           headers=_auth(buyer))

    assert response.status_code == 404
    assert _error_of(response) == 'ADDRESS_NOT_FOUND'


def test_tienda_cerrada(client, db, shop, buyer):
    store, product, _ = shop
    store.is_open = False
    db.session.commit()

    response = client.post(URL, json=_body(store, product), headers=_auth(buyer))

    assert response.status_code == 409
    assert _error_of(response) == 'STORE_CLOSED'


def test_tienda_no_aprobada_o_no_habilitada(client, db, shop, buyer):
    store, product, _ = shop
    for changes in ({'marketplace_status': 'pending'}, {'marketplace_enabled': False, 'slug': 'x'}):
        store.marketplace_status = 'approved'
        store.marketplace_enabled = True
        for field, value in changes.items():
            setattr(store, field, value)
        db.session.commit()

        response = client.post(URL, json=_body(store, product), headers=_auth(buyer))
        assert response.status_code == 404
        assert _error_of(response) == 'STORE_NOT_FOUND'


def test_tienda_sin_geometria(client, db, shop, buyer):
    store, product, _ = shop
    store.location = None
    db.session.commit()

    response = client.post(URL, json=_body(store, product), headers=_auth(buyer))

    assert response.status_code == 422
    assert _error_of(response) == 'STORE_LOCATION_MISSING'


def test_minimo_de_la_zona(client, db, shop, buyer):
    store, product, _ = shop
    zone = DeliveryZone(city='Riosucio', name='Centro', base_fee=5000, min_order=30000,
                        is_active=True, polygon='POLYGON((0 0, 1 0, 1 1, 0 0))')
    db.session.add(zone)
    db.session.flush()
    store.zone_id = zone.id
    db.session.commit()

    corto = client.post(URL, json=_body(store, product, quantity=1), headers=_auth(buyer))
    alcanza = client.post(URL, json=_body(store, product, quantity=3), headers=_auth(buyer))

    assert corto.status_code == 400
    assert _error_of(corto) == 'MIN_ORDER_NOT_MET'
    assert alcanza.status_code == 200
    assert alcanza.get_json()['data']['subtotal'] == 36000


# ─────────────────────────────── OpenAPI ────────────────────────────────

def test_openapi_documenta_el_endpoint_y_su_seguridad(client):
    spec = client.get('/api/v1/marketplace/openapi.json').get_json()
    operation = spec['paths']['/cart/quote']['post']

    assert operation['operationId'] == 'quoteMarketplaceCart'
    assert operation['security'] == [{'BearerAuth': []}]
    assert operation['requestBody']['required'] is True
    assert operation['requestBody']['content']['application/json']['schema'] == {
        '$ref': '#/components/schemas/MarketplaceCartQuoteRequest'}
    assert set(operation['responses']) >= {'200', '400', '401', '404', '409', '422', '503'}
    schemas = spec['components']['schemas']
    assert 'MarketplaceCartQuoteRequest' in schemas
    assert 'MarketplaceCartQuote' in schemas


def test_openapi_no_documenta_campos_de_precio_en_el_request(client):
    spec = client.get('/api/v1/marketplace/openapi.json').get_json()
    schema = spec['components']['schemas']['MarketplaceCartQuoteRequest']
    item = schema['properties']['items']['items']

    assert set(item['properties']) == {'product_id', 'quantity', 'modifier_ids'}
    assert item['additionalProperties'] is False
    assert schema['additionalProperties'] is False
    assert item['properties']['quantity']['maximum'] == 99
