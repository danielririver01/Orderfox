"""VLZ-55 [1.5]: cotización de entrega (promesa vs extendida).

Cotizar NUNCA crea pedido. Fuera de la zona de promesa se devuelve
"extended" con precio/tiempo (cobertura sin muro, nunca rechazo geográfico).

Tarifas TARIFAS-V1 (VLZ-104): promesa $5.000 hasta 2 km + $700/km adicional
iniciado; extendida $6.500 hasta 2 km + $900/km adicional iniciado.
"""
import math
import time
from collections import OrderedDict
from dataclasses import dataclass

PROMISE_BASE_FEE = 5000
PROMISE_PER_KM = 700
EXTENDED_BASE_FEE = 6500
EXTENDED_PER_KM = 900
PROMISE_MAX_KM = 2.0
ETA_BASE_MIN = 20
ETA_MIN_PER_KM = 4
ETA_CUSHION_MIN = 10  # colchón prudente
ROUTE_CACHE_TTL_SECONDS = 300
ROUTE_CACHE_MAX_ENTRIES = 1024
_route_cache = OrderedDict()


def _cached_route(provider, origin, destination, now=None):
    """Cachea resultados de ruta por proveedor y coordenadas (TTL 5 min).

    Cache en proceso: reduce llamadas repetidas del proveedor en una instancia.
    En despliegues multi-worker debe respaldarse con cache compartido (Redis).
    """
    key = (type(provider).__name__, tuple(round(float(x), 5) for x in origin),
           tuple(round(float(x), 5) for x in destination))
    now = time.monotonic() if now is None else now
    item = _route_cache.get(key)
    if item and now - item[0] < ROUTE_CACHE_TTL_SECONDS:
        _route_cache.move_to_end(key)
        return item[1]
    if item:
        del _route_cache[key]
    result = provider.route(origin, destination)
    _route_cache[key] = (now, result)
    while len(_route_cache) > ROUTE_CACHE_MAX_ENTRIES:
        _route_cache.popitem(last=False)
    return result


def clear_route_cache():
    """Vacía cache de ruta (útil en tests y cambios de proveedor)."""
    _route_cache.clear()


@dataclass
class RouteResult:
    distance_km: float
    duration_min: int


class HaversineRouteProvider:
    """Fallback sin API key: distancia en línea recta con factor de ruta 1.3."""

    def route(self, origin, destination) -> RouteResult:
        lat1, lon1 = origin
        lat2, lon2 = destination
        r = 6371.0
        p1, p2 = math.radians(lat1), math.radians(lat2)
        dp, dl = math.radians(lat2 - lat1), math.radians(lon2 - lon1)
        a = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
        straight = 2 * r * math.asin(math.sqrt(a))
        distance = straight * 1.3
        return RouteResult(distance_km=round(distance, 2),
                           duration_min=int(distance * ETA_MIN_PER_KM))


def _fee(base, per_km, distance_km):
    if distance_km <= PROMISE_MAX_KM:
        return base
    extra = math.ceil(distance_km - PROMISE_MAX_KM)
    return base + extra * per_km


def quote_delivery(store_location, customer_location, route_provider=None, in_promise_zone=None):
    """Cotiza entrega. Coordenadas (lat, lng).

    Producción pasa `in_promise_zone` calculado contra el polígono PostGIS.
    None conserva el fallback por distancia para callers legacy/tests aislados.
    """
    provider = route_provider or HaversineRouteProvider()
    route = _cached_route(provider, store_location, customer_location)
    promise = (route.distance_km <= PROMISE_MAX_KM
               if in_promise_zone is None else bool(in_promise_zone))
    zone = 'promise' if promise else 'extended'
    if zone == 'promise':
        fee = _fee(PROMISE_BASE_FEE, PROMISE_PER_KM, route.distance_km)
    else:
        fee = _fee(EXTENDED_BASE_FEE, EXTENDED_PER_KM, route.distance_km)
    eta = route.duration_min + ETA_BASE_MIN + ETA_CUSHION_MIN
    return {
        'zone': zone,
        'distance_km': route.distance_km,
        'delivery_fee': fee,
        'eta_min': eta,
        'currency': 'COP',
    }
