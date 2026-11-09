"""La zona de promesa es geográfica; no se determina solo por km."""
from app.services.delivery_quote_service import RouteResult, clear_route_cache, quote_delivery


class FixedRoute:
    def __init__(self, distance):
        self.distance = distance

    def route(self, origin, destination):
        return RouteResult(self.distance, 15)


def test_destino_en_poligono_promise_sigue_promise_aunque_supere_2km():
    clear_route_cache()
    result = quote_delivery((1, 1), (1.1, 1.1), route_provider=FixedRoute(4.0),
                            in_promise_zone=True)
    assert result['zone'] == 'promise'
    assert result['delivery_fee'] == 5000 + 2 * 700


def test_fuera_del_poligono_es_extended_aunque_este_cerca():
    clear_route_cache()
    result = quote_delivery((1, 1), (1.001, 1.001), route_provider=FixedRoute(1.0),
                            in_promise_zone=False)
    assert result['zone'] == 'extended'
    assert result['delivery_fee'] == 6500
