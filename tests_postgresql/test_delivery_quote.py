"""VLZ-55: HTTP y geometría reales; solo el proveedor externo es sintético."""
import pytest

from app.services import delivery_quote_service as routes

pytestmark = pytest.mark.integration


def test_postgis_quote_coverage_cache_and_no_order(scenario, monkeypatch):
    calls = []

    class FixedRoutes:
        def __init__(self, api_key):
            assert api_key == 'synthetic-routes-only'

        def route(self, origin, destination):
            calls.append((origin, destination))
            return routes.RouteResult(distance_km=5.72, duration_min=22)

    monkeypatch.setattr(routes, 'GoogleRoutesProvider', FixedRoutes)
    routes.clear_route_cache()
    before = scenario.observe()
    # Interior, frontera (ST_Covers) y exterior del polígono persistido.
    # Misma ruta sintética: la clasificación depende del polígono, no de km.
    cases = [(6.26, 'promise', 7800), (6.28, 'promise', 7800),
             (6.30, 'extended', 10100)]
    try:
        with scenario.app.test_client() as client:
            for index, (lat, zone, fee) in enumerate(cases, start=1):
                body = {'store_id': scenario.store_id, 'lat': lat, 'lng': -75.57,
                        'store_lat': 0, 'store_lng': 0}
                first = client.post('/api/v1/marketplace/delivery/quote', json=body)
                assert first.status_code == 200, first.get_json()
                assert first.get_json()['data'] == {
                    'zone': zone, 'distance_km': 5.72, 'delivery_fee': fee,
                    'eta_min': 52, 'currency': 'COP',
                }
                repeated = client.post('/api/v1/marketplace/delivery/quote', json=body)
                assert repeated.status_code == 200
                assert repeated.get_json() == first.get_json()
                assert len(calls) == index  # Nuevo destino sí llama; repetido usa caché.
                assert calls[-1] == ((6.25, -75.57), (lat, -75.57))
                after = scenario.observe()  # Conexión independiente, fuera del request.
                assert {k: v for k, v in after.items() if k != 'backend'} == {
                    k: v for k, v in before.items() if k != 'backend'
                }
    finally:
        routes.clear_route_cache()
