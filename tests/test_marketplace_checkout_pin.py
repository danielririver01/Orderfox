"""VLZ-57: el punto aceptado se congela aunque su tarifa coincida con otro pin."""
# Fixtures compartidas por nombre.
# ruff: noqa: F811
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import CustomerAddress, Order
from app.services import delivery_quote_service as routes
from tests.test_marketplace_checkout import _auth, _body, buyer, shop  # noqa: F401

ORDERS = '/api/v1/marketplace/orders'
ADDRESSES = '/api/v1/marketplace/cart/addresses'
QUOTES = '/api/v1/marketplace/cart/quote'


def _saved(db, buyer):
    row = CustomerAddress(customer_id=buyer.id, label='Casa de prueba',
                          address='Dirección sintética', location='POINT(-75.57 6.259)')
    db.session.add(row)
    db.session.commit()
    return row.id


def _snapshot(db, order_id):
    with Session(db.engine) as observer:
        return observer.scalar(select(Order.delivery_address_snapshot).where(Order.id == order_id))


def test_saved_pin_is_frozen_and_replay_ignores_later_address_edits(client, db, shop, buyer):
    address_id = _saved(db, buyer)
    store, product, _ = shop
    # Un pin enviado junto al ID no sustituye la geometría guardada del cliente.
    body = _body(store, product, delivery={'address_id': address_id, 'lat': 0, 'lng': 0})
    headers = {**_auth(buyer), 'Idempotency-Key': 'saved-pin-freeze'}
    quote = client.post(QUOTES, json=body, headers=headers)
    assert quote.status_code == 200
    body['quote_token'] = quote.get_json()['data']['quote_token']
    created = client.post(ORDERS, json=body, headers=headers)
    assert created.status_code == 201
    order_id = created.get_json()['data']['order']['id']
    snapshot = _snapshot(db, order_id)
    assert (snapshot.get('lat'), snapshot.get('lng')) == (6.259, -75.57)
    assert client.patch(f'{ADDRESSES}/{address_id}', json={'lat': 6.34, 'lng': -75.57}, headers=headers).status_code == 200
    replay = client.post(ORDERS, json={}, headers=headers)
    assert replay.status_code == 200
    assert replay.get_json()['data']['order']['id'] == order_id
    assert _snapshot(db, order_id) == snapshot
    with Session(db.engine) as observer:
        assert len(observer.scalars(select(Order.id).where(Order.customer_id == buyer.id)).all()) == 1


def test_moved_saved_pin_requires_new_quote_even_when_all_amounts_match(client, app, db, shop, buyer, monkeypatch):
    class SameRoadQuote:
        def __init__(self, key):
            assert key == 'synthetic-same-route'

        def route(self, origin, destination):
            return routes.RouteResult(distance_km=1.5, duration_min=8)

    monkeypatch.setattr(routes, 'GoogleRoutesProvider', SameRoadQuote)
    monkeypatch.setitem(app.config, 'GOOGLE_ROUTES_API_KEY', 'synthetic-same-route')
    routes.clear_route_cache()
    try:
        address_id = _saved(db, buyer)
        store, product, _ = shop
        body = _body(store, product, delivery={'address_id': address_id})
        headers = {**_auth(buyer), 'Idempotency-Key': 'saved-pin-stale'}
        original = client.post(QUOTES, json=body, headers=headers)
        assert original.status_code == 200
        first = original.get_json()['data']
        body['quote_token'] = first['quote_token']
        changed = client.patch(f'{ADDRESSES}/{address_id}', json={'lat': 6.260, 'lng': -75.57}, headers=headers)
        assert changed.status_code == 200
        fresh = client.post(QUOTES, json=body, headers=headers)
        assert fresh.status_code == 200
        latest = fresh.get_json()['data']
        assert latest['delivery'] == first['delivery'] and latest['total'] == first['total']
        response = client.post(ORDERS, json=body, headers=headers)
        assert response.status_code == 409, response.get_json()
        assert response.get_json()['error_code'] == 'CART_CHANGED'
        with Session(db.engine) as observer:
            assert observer.scalars(select(Order.id).where(Order.customer_id == buyer.id)).all() == []
    finally:
        routes.clear_route_cache()
