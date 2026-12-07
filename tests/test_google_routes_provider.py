"""Google Routes adapter: parsing, headers, and controlled provider errors."""
import pytest

from app.services.delivery_quote_service import (
    GoogleRoutesProvider,
    RouteProviderError,
)


class FakeResponse:
    def __init__(self, payload, status=200):
        self.payload = payload
        self.status = status

    def raise_for_status(self):
        if self.status >= 400:
            import requests
            raise requests.HTTPError('provider failure')

    def json(self):
        return self.payload


def test_google_routes_sends_pin_and_returns_road_distance_and_eta():
    calls = []

    def post(url, **kwargs):
        calls.append((url, kwargs))
        return FakeResponse({'routes': [{'distanceMeters': 4750, 'duration': '901s'}]})

    provider = GoogleRoutesProvider('server-secret-key', http_post=post)
    result = provider.route((5.42, -75.73), (5.43, -75.72))

    assert result.distance_km == 4.75
    assert result.duration_min == 16
    url, request = calls[0]
    assert url == GoogleRoutesProvider.URL
    assert request['headers']['X-Goog-Api-Key'] == 'server-secret-key'
    assert request['headers']['X-Goog-FieldMask'] == 'routes.distanceMeters,routes.duration'
    assert request['json']['origin']['location']['latLng'] == {
        'latitude': 5.42, 'longitude': -75.73,
    }
    assert request['json']['travelMode'] == 'DRIVE'
    # COTIZACIONES.md aprueba Essentials; tráfico dispara SKU Pro.
    assert request['json']['routingPreference'] == 'TRAFFIC_UNAWARE'
    assert set(request['json']) == {
        'origin', 'destination', 'travelMode', 'routingPreference',
        'computeAlternativeRoutes', 'languageCode', 'units',
    }
    assert request['timeout'] <= 10


def test_google_routes_sin_resulto_devuelve_error_controlado():
    provider = GoogleRoutesProvider('key', http_post=lambda *a, **k: FakeResponse({'routes': []}))
    with pytest.raises(RouteProviderError, match='no encontró una ruta'):
        provider.route((5.42, -75.73), (5.43, -75.72))


def test_google_routes_sin_api_key_falla_configuracion():
    with pytest.raises(RouteProviderError, match='no está configurada'):
        GoogleRoutesProvider(None)


def test_google_routes_preserves_one_meter_over_the_included_kilometers():
    from app.services.delivery_quote_service import clear_route_cache, quote_delivery

    provider = GoogleRoutesProvider('synthetic', http_post=lambda *a, **k: FakeResponse({
        'routes': [{'distanceMeters': 2001, 'duration': '300s'}],
    }))
    clear_route_cache()
    try:
        result = quote_delivery((5.42, -75.73), (5.43, -75.72), route_provider=provider,
                                in_promise_zone=True, tariffs={
                                    'promise': {'base_cop': 5000, 'included_meters': 2000, 'per_started_km_cop': 700},
                                })
        assert result['distance_km'] == 2.001
        assert result['delivery_fee'] == 5700
    finally:
        clear_route_cache()


def test_endpoint_usa_google_routes_si_hay_api_key(app, client, db, monkeypatch):
    from app.models import Restaurant
    from app.services import delivery_quote_service

    store = Restaurant(
        name='Tienda Google', slug='tienda-google', whatsapp_phone='3000000000',
        marketplace_enabled=True, marketplace_status='approved', location='POINT(-75.73 5.42)',
    )
    db.session.add(store)
    db.session.commit()

    class Provider:
        def __init__(self, key):
            assert key == 'test-google-key'

        def route(self, origin, destination):
            assert origin == (5.42, -75.73)
            assert destination == (5.43, -75.72)
            from app.services.delivery_quote_service import RouteResult
            return RouteResult(3.0, 12)

    monkeypatch.setattr(delivery_quote_service, 'GoogleRoutesProvider', Provider)
    monkeypatch.setitem(app.config, 'GOOGLE_ROUTES_API_KEY', 'test-google-key')
    response = client.post('/api/v1/marketplace/delivery/quote', json={
        'store_id': store.id, 'lat': 5.43, 'lng': -75.72,
    })
    assert response.status_code == 200
    assert response.get_json()['data']['distance_km'] == 3.0
