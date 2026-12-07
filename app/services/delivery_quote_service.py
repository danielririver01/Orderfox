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
from decimal import ROUND_CEILING, Decimal

import requests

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
    """Estimación solo para tests/desarrollo: no sigue calles reales."""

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


class RouteProviderError(RuntimeError):
    """Configuración, respuesta o disponibilidad del proveedor de rutas."""


class GoogleRoutesProvider:
    """Proveedor de rutas en automóvil mediante Google Routes API v2."""
    URL = 'https://routes.googleapis.com/directions/v2:computeRoutes'
    FIELD_MASK = 'routes.distanceMeters,routes.duration'

    def __init__(self, api_key, timeout=8, http_post=None):
        if not api_key:
            raise RouteProviderError('Google Routes API no está configurada')
        self.api_key = api_key
        self.timeout = timeout
        self.http_post = http_post or requests.post

    def route(self, origin, destination) -> RouteResult:
        lat1, lng1 = origin
        lat2, lng2 = destination
        payload = {
            'origin': {'location': {'latLng': {'latitude': lat1, 'longitude': lng1}}},
            'destination': {'location': {'latLng': {'latitude': lat2, 'longitude': lng2}}},
            'travelMode': 'DRIVE',
            # Presupuesto aprobado: Essentials. El tráfico activa SKU Pro.
            'routingPreference': 'TRAFFIC_UNAWARE',
            'computeAlternativeRoutes': False,
            'languageCode': 'es-CO',
            'units': 'METRIC',
        }
        try:
            response = self.http_post(
                self.URL,
                json=payload,
                headers={'X-Goog-Api-Key': self.api_key,
                         'X-Goog-FieldMask': self.FIELD_MASK,
                         'Content-Type': 'application/json'},
                timeout=self.timeout,
            )
            response.raise_for_status()
            routes = response.json().get('routes') or []
            if not routes:
                raise RouteProviderError('Google Routes no encontró una ruta para esos puntos')
            route = routes[0]
            meters = float(route['distanceMeters'])
            duration = route['duration']
            seconds = float(duration[:-1]) if isinstance(duration, str) and duration.endswith('s') else float(duration)
            if not math.isfinite(meters) or not math.isfinite(seconds) or meters <= 0 or seconds < 0:
                raise ValueError('ruta inválida')
            return RouteResult(distance_km=meters / 1000,
                               duration_min=math.ceil(seconds / 60))
        except RouteProviderError:
            raise
        except (requests.RequestException, KeyError, TypeError, ValueError) as exc:
            raise RouteProviderError('No se pudo obtener una ruta de Google Routes') from exc


def _fee(base, per_km, distance_km):
    if distance_km <= PROMISE_MAX_KM:
        return base
    extra = math.ceil(distance_km - PROMISE_MAX_KM)
    return base + extra * per_km


def quote_delivery(store_location, customer_location, route_provider=None, in_promise_zone=None, tariffs=None):
    """Cotiza entrega. Coordenadas (lat, lng).

    Producción pasa `in_promise_zone` calculado contra el polígono PostGIS.
    None conserva el fallback por distancia para callers legacy/tests aislados.
    """
    provider = route_provider or HaversineRouteProvider()
    route = _cached_route(provider, store_location, customer_location)
    promise = (route.distance_km <= PROMISE_MAX_KM
               if in_promise_zone is None else bool(in_promise_zone))
    zone = 'promise' if promise else 'extended'
    if tariffs is not None:
        rule = tariffs[zone]
        extra = max(Decimal(0), Decimal(str(route.distance_km)) * 1000 - rule['included_meters'])
        started_km = int((extra / 1000).to_integral_value(rounding=ROUND_CEILING))
        fee = rule['base_cop'] + started_km * rule['per_started_km_cop']
    elif zone == 'promise':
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
