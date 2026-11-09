"""Cache TTL de rutas para VLZ-55."""
from app.services import delivery_quote_service as service


class CountingProvider:
    def __init__(self):
        self.calls = 0

    def route(self, origin, destination):
        self.calls += 1
        return service.RouteResult(distance_km=3.0, duration_min=12)


def test_ruta_reutiliza_cache_y_expira_por_ttl(monkeypatch):
    service.clear_route_cache()
    provider = CountingProvider()
    ticks = iter([100.0, 101.0, 100.0 + service.ROUTE_CACHE_TTL_SECONDS + 1])
    monkeypatch.setattr(service.time, 'monotonic', lambda: next(ticks))
    args = ((1.0, 2.0), (3.0, 4.0))
    service.quote_delivery(*args, route_provider=provider)
    service.quote_delivery(*args, route_provider=provider)
    service.quote_delivery(*args, route_provider=provider)
    assert provider.calls == 2
    service.clear_route_cache()
