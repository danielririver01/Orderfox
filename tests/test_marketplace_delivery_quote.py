"""VLZ-55 [1.5]: cotización de entrega (promesa vs extendida, sin crear pedido)."""
from app.services.delivery_quote_service import (
    EXTENDED_BASE_FEE, PROMISE_BASE_FEE, HaversineRouteProvider, RouteResult,
    _cached_route, clear_route_cache, quote_delivery,
)

ORIGIN = (6.25, -75.57)  # Riosucio aprox


def test_route_cache_reusa_resultado_y_expira_por_ttl():
    class CountingProvider:
        def __init__(self):
            self.calls = 0

        def route(self, origin, destination):
            self.calls += 1
            return RouteResult(distance_km=3.0, duration_min=12)

    clear_route_cache()
    provider = CountingProvider()
    destination = (6.26, -75.57)
    first = _cached_route(provider, ORIGIN, destination, now=100.0)
    cached = _cached_route(provider, ORIGIN, destination, now=399.0)
    expired = _cached_route(provider, ORIGIN, destination, now=400.0)

    assert first is cached
    assert expired is not cached
    assert provider.calls == 2
    clear_route_cache()


def test_quote_promise_dentro_2km():
    # ~1 km al norte
    q = quote_delivery(ORIGIN, (6.259, -75.57), route_provider=HaversineRouteProvider())
    assert q['zone'] == 'promise'
    assert q['delivery_fee'] == PROMISE_BASE_FEE
    assert q['eta_min'] > 0


def test_quote_extendida_fuera_de_2km_sin_rechazo():
    # ~10 km -> extendida, con precio, nunca error 4xx por geografía
    q = quote_delivery(ORIGIN, (6.34, -75.57), route_provider=HaversineRouteProvider())
    assert q['zone'] == 'extended'
    assert q['delivery_fee'] >= EXTENDED_BASE_FEE


def test_quote_no_crea_pedido(client, db, sample_restaurant):
    from app.models import Order
    before = Order.query.count()
    resp = client.post('/api/v1/marketplace/delivery/quote', json={
        'store_id': sample_restaurant.id, 'lat': 6.259, 'lng': -75.57,
        'store_lat': 6.25, 'store_lng': -75.57,
    })
    # sample_restaurant no está aprobada -> 404, y desde luego no crea pedido
    assert resp.status_code == 404
    assert Order.query.count() == before


def test_quote_endpoint_valida_body(client):
    resp = client.post('/api/v1/marketplace/delivery/quote', json={})
    assert resp.status_code == 400
    invalid = client.post('/api/v1/marketplace/delivery/quote', json={
        'store_id': 1, 'lat': 'norte', 'lng': -75.57,
    })
    assert invalid.status_code == 400


def test_quote_endpoint_ok_con_tienda_aprobada(client, db):
    from tests.test_marketplace_api_discovery import _approved_store
    store = _approved_store('Tienda Quote')
    db.session.commit()
    store.location = 'POINT(-75.57 6.25)'
    db.session.commit()
    resp = client.post('/api/v1/marketplace/delivery/quote', json={
        'store_id': store.id, 'lat': 6.259, 'lng': -75.57,
    })
    assert resp.status_code == 200
    data = resp.get_json()['data']
    assert data['zone'] in ('promise', 'extended')
    assert data['delivery_fee'] > 0
