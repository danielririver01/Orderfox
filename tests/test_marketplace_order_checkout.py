"""Confirmación, congelación de valores e idempotencia por comprador."""
# Fixtures importadas se inyectan por nombre en los tests.
# ruff: noqa: F811
import pytest

from app.models import Customer, CustomerAddress, Order, OrderEvent
from tests.test_marketplace_checkout import _auth, _body, buyer, shop  # noqa: F401

URL = '/api/v1/marketplace/orders'


def test_saved_addresses_are_private_and_can_be_used_for_checkout(client, db, shop, buyer):
    other = Customer(name='Otro', phone='0000000')
    db.session.add(other)
    db.session.flush()
    db.session.add_all([
        CustomerAddress(customer_id=buyer.id, label='Oficina', address='Calle 2',
                        location='POINT(-75.57 6.259)'),
        CustomerAddress(customer_id=buyer.id, label='Casa', address='Calle 1',
                        location='POINT(-75.57 6.259)', is_default=True),
        CustomerAddress(customer_id=other.id, label='Privada', address='Calle 3',
                        location='POINT(-75.57 6.259)'),
    ])
    db.session.commit()

    path = '/api/v1/marketplace/cart/addresses'
    assert client.get(path).status_code == 401
    response = client.get(path, headers=_auth(buyer))
    assert response.status_code == 200
    addresses = response.get_json()['data']
    assert [item['label'] for item in addresses] == ['Casa', 'Oficina']
    assert addresses[0]['is_default'] and addresses[0]['has_coordinates']

    store, product, _ = shop
    body = _body(store, product, delivery={'address_id': addresses[1]['id']})
    quote = client.post('/api/v1/marketplace/cart/quote', json=body, headers=_auth(buyer))
    assert quote.status_code == 200
    body['quote_token'] = quote.get_json()['data']['quote_token']
    response = client.post(URL, json=body, headers={**_auth(buyer), 'Idempotency-Key': 'saved'})
    assert response.status_code == 201
    order = db.session.get(Order, response.get_json()['data']['order']['id'])
    assert order.delivery_address_snapshot['address'] == 'Calle 2'


def _quoted(client, shop, buyer):
    store, product, _ = shop
    body = _body(store, product)
    body['delivery']['address'] = 'Dirección de prueba'
    response = client.post('/api/v1/marketplace/cart/quote', json=body, headers=_auth(buyer))
    assert response.status_code == 200
    body['quote_token'] = response.get_json()['data']['quote_token']
    return body


def test_confirmed_order_visible_and_replay_keeps_snapshot(client, db, shop, buyer):
    store, product, _ = shop
    product.image_url = '/static/uploads/burger-demo.jpg'
    db.session.commit()
    body = _quoted(client, shop, buyer)
    headers = {**_auth(buyer), 'Idempotency-Key': 'order-123'}
    response = client.post(URL, json=body, headers=headers)
    assert response.status_code == 201
    data = response.get_json()['data']
    order = db.session.get(Order, data['order']['id'])
    assert order.channel == 'marketplace'
    assert order.customer_id == buyer.id
    assert order.paid_at is None
    assert order.total == data['totals']['total']
    assert order.delivery_address_snapshot['address'] == 'Dirección de prueba'
    assert len(order.items) == 1
    # El ítem conserva el vínculo con el producto del catálogo (imagen del historial).
    assert order.items[0].product_id == product.id
    listing = client.get(URL, headers=headers).get_json()['data']['orders']
    assert listing[0]['id'] == order.id
    assert listing[0]['total'] == order.total
    assert listing[0]['items'][0]['image_url'] == product.image_url
    # Replay precede a la validación del catálogo y al vencimiento del token.
    shop[0].is_open = False
    db.session.commit()
    replay = client.post(URL, json={}, headers=headers)
    assert replay.status_code == 200
    assert replay.get_json()['data'] == {**data, 'created': False}
    assert Order.query.count() == 1
    assert OrderEvent.query.count() == 1


@pytest.mark.parametrize('change', ['price', 'address', 'token', 'cart'])
def test_checkout_rejects_changed_quote(client, db, shop, buyer, change):
    body = _quoted(client, shop, buyer)
    if change == 'price':
        shop[1].price += 100
        db.session.commit()
    elif change == 'address':
        body['delivery']['address'] = 'Otra dirección'
    elif change == 'token':
        body['quote_token'] += 'changed'
    else:
        body['items'][0]['quantity'] += 1
    response = client.post(URL, json=body, headers={**_auth(buyer), 'Idempotency-Key': 'same'})
    assert response.status_code == 409
    assert Order.query.count() == 0


def test_checkout_identity_and_keys(client, db, shop, buyer):
    body = _quoted(client, shop, buyer)
    assert client.post(URL, json=body).status_code == 401
    assert client.post(URL, json=body, headers=_auth(buyer)).status_code == 400
    other = Customer(name='Otro', phone='0000000')
    db.session.add(other)
    db.session.commit()
    assert client.post(URL, json=body, headers={**_auth(other), 'Idempotency-Key': 'same'}).status_code == 409
    first = client.post(URL, json=body, headers={**_auth(buyer), 'Idempotency-Key': 'same'})
    assert first.status_code == 201
    second_body = _quoted(client, shop, other)
    assert client.post(URL, json=second_body, headers={**_auth(other), 'Idempotency-Key': 'same'}).status_code == 201
    assert Order.query.count() == 2


def test_checkout_can_add_address_after_seeing_shipping_cost(client, db, shop, buyer):
    store, product, _ = shop
    body = _body(store, product)
    headers = {**_auth(buyer), 'Idempotency-Key': 'location-first'}
    response = client.post('/api/v1/marketplace/cart/quote', json=body, headers=headers)
    assert response.status_code == 200
    body['quote_token'] = response.get_json()['data']['quote_token']
    assert client.post(URL, json=body, headers=headers).status_code == 400

    delivery = {**body['delivery'], 'address': 'Calle 50 #50-50'}
    moved = {**body, 'delivery': {**delivery, 'lat': delivery['lat'] + 0.01}}
    assert client.post(URL, json=moved, headers=headers).status_code == 409

    response = client.post(URL, json={**body, 'delivery': delivery}, headers=headers)
    assert response.status_code == 201
    order = db.session.get(Order, response.get_json()['data']['order']['id'])
    assert order.delivery_address_snapshot['address'] == delivery['address']


def test_checkout_openapi_keeps_order_history(client):
    paths = client.get('/api/v1/marketplace/openapi.json').get_json()['paths']
    assert {'get', 'post'} <= paths['/orders'].keys()


def test_store_menu_exposes_product_photo_and_active_extras(client, db, shop):
    store, product, modifier = shop
    product.image_url = '/static/uploads/ramen.jpg'
    db.session.commit()

    response = client.get(f'/api/v1/marketplace/stores/{store.id}')
    assert response.status_code == 200
    result = response.get_json()['data']['products'][0]
    assert result['image_url'] == product.image_url
    assert result['modifiers'] == [{'id': modifier.id, 'name': modifier.name, 'price': modifier.extra_price}]

    modifier.is_active = False
    db.session.commit()
    response = client.get(f'/api/v1/marketplace/stores/{store.id}')
    assert response.get_json()['data']['products'][0]['modifiers'] == []


def test_expired_quote_cannot_create_order(client, db, shop, buyer, monkeypatch):
    from itsdangerous import TimestampSigner

    body = _quoted(client, shop, buyer)
    timestamp = TimestampSigner.get_timestamp
    monkeypatch.setattr(TimestampSigner, 'get_timestamp', lambda self: timestamp(self) + 601)
    response = client.post(URL, json=body, headers={**_auth(buyer), 'Idempotency-Key': 'expired'})
    assert response.status_code == 409
    assert Order.query.count() == 0


def test_insert_collision_returns_winning_order(client, db, shop, buyer, monkeypatch):
    from app.services import marketplace_checkout_service as service

    body = _quoted(client, shop, buyer)
    headers = {**_auth(buyer), 'Idempotency-Key': 'race'}
    first = client.post(URL, json=body, headers=headers).get_json()['data']
    original = service._existing

    def missed_lookup(*args):
        monkeypatch.setattr(service, '_existing', original)

    monkeypatch.setattr(service, '_existing', missed_lookup)
    replay = client.post(URL, json=body, headers=headers)
    assert replay.status_code == 200
    assert replay.get_json()['data']['order']['id'] == first['order']['id']
    assert Order.query.count() == 1
    assert OrderEvent.query.count() == 1
