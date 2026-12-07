"""VLZ-57 P2: contexto de entrega compartido del marketplace.

Centraliza lo que antes vivía inline en `api_marketplace.delivery_quote()`:
búsqueda de la tienda pública, origen leído de la geometría persistida
(nunca del cliente), pertenencia a la zona de promesa y elección del
proveedor de rutas.

Cotizar NUNCA crea pedido. Lo usan tanto `POST /delivery/quote` como el
carrito (`marketplace_cart_service`), para no duplicar el camino
PostGIS/SQLite ni las reglas de disponibilidad.
"""
import math
import re

from flask import current_app
from sqlalchemy import func
from sqlalchemy.exc import SQLAlchemyError

from app.models import CustomerAddress, DeliveryZone, Restaurant, db
from app.services import delivery_quote_service
from app.services.delivery_quote_service import (
    HaversineRouteProvider,
    RouteProviderError,
    quote_delivery,
)

COORDINATE_ERROR_MESSAGE = 'Coordenadas inválidas'
_UNRESOLVED = object()


class DeliveryContextError(RuntimeError):
    """Fallo de resolución de entrega con su traducción HTTP.

    `status` y `code` son los que la API pública debe devolver; el endpoint
    legacy de cotización solo usa `message` para no cambiar su contrato.
    """

    def __init__(self, message, code, status):
        super().__init__(message)
        self.message = message
        self.code = code
        self.status = status


def invalid_coordinates(message=COORDINATE_ERROR_MESSAGE):
    return DeliveryContextError(message, 'INVALID_COORDINATES', 400)


def parse_coordinates(lat, lng):
    """Convierte a float y exige valores finitos. Devuelve `(lat, lng)`."""
    try:
        lat, lng = float(lat), float(lng)
    except (TypeError, ValueError):
        raise invalid_coordinates() from None
    if not (math.isfinite(lat) and math.isfinite(lng)):
        raise invalid_coordinates()
    return lat, lng


def validate_coordinates(lat, lng):
    """Rango geográfico válido. Devuelve `(lat, lng)`."""
    if not (-90 <= float(lat) <= 90 and -180 <= float(lng) <= 180):
        raise invalid_coordinates()
    return float(lat), float(lng)


def resolve_store(store_id):
    """Tienda habilitada y aprobada, o None (el llamador decide el 404)."""
    return Restaurant.query.filter(
        Restaurant.id == store_id,
        Restaurant.marketplace_enabled.is_(True),
        Restaurant.marketplace_status == 'approved',
    ).first()


def _parse_wkt_point(value):
    """POINT(x y) en WKT -> (lat, lng). SQLite de tests no simula PostGIS."""
    match = re.fullmatch(r'\s*POINT\s*\(\s*(-?[0-9.]+)\s+(-?[0-9.]+)\s*\)\s*', str(value), re.IGNORECASE)
    if not match:
        return None
    return float(match.group(2)), float(match.group(1))


def _coordinates(model, row_id, location):
    """(lat, lng) persistidos en `model.location`, vía PostGIS o WKT.

    En PostGIS se lee con ST_Y/ST_X en SQL: nunca se confía en coordenadas
    enviadas por el cliente, producirían tarifas manipulables.
    """
    if location is None:
        return None
    if db.engine.dialect.name == 'postgresql':
        y, x = db.session.query(
            func.ST_Y(model.location), func.ST_X(model.location)
        ).filter(model.id == row_id).one()
        if x is None or y is None:
            return None
        return float(y), float(x)
    return _parse_wkt_point(location)


def store_origin(store):
    """Coordenadas del comercio según su geometría guardada, o None."""
    return _coordinates(Restaurant, store.id, store.location)


def address_coordinates(address):
    """Coordenadas de una dirección del cliente, o None."""
    return _coordinates(CustomerAddress, address.id, address.location)


def store_promise_zone(store, lat, lng, zone_id=None):
    """True/False si la zona de la tienda cubre el punto; None sin PostGIS.

    None deja que `quote_delivery` aplique su fallback por distancia (solo
    ocurre en la suite SQLite, que no simula polígonos).
    """
    if db.engine.dialect.name != 'postgresql':
        return None
    zone_id = store.zone_id if zone_id is None else zone_id
    if zone_id is None:
        return False
    return bool(db.session.query(func.ST_Covers(
        DeliveryZone.polygon,
        func.ST_SetSRID(func.ST_MakePoint(float(lng), float(lat)), 4326),
    )).filter(
        DeliveryZone.id == zone_id,
        DeliveryZone.is_active.is_(True),
    ).scalar())


def resolve_route_provider():
    """Proveedor de rutas configurado; 503 si no hay API key en producción."""
    api_key = current_app.config.get('GOOGLE_ROUTES_API_KEY')
    if api_key:
        return delivery_quote_service.GoogleRoutesProvider(api_key)
    if current_app.testing:
        # Fallback geométrico únicamente para tests automatizados.
        return HaversineRouteProvider()
    current_app.logger.error('GOOGLE_ROUTES_API_KEY falta; no se cotiza con distancia aproximada')
    raise DeliveryContextError('Cotización de rutas no disponible', 'ROUTE_UNAVAILABLE', 503)


def resolve_pricing(store):
    from app.services.pilot_publication_service import published_pricing
    try:
        return published_pricing(store.zone_id)
    except (ValueError, SQLAlchemyError):
        current_app.logger.warning('Configuración de precios no disponible para store_id=%s', store.id)
        raise DeliveryContextError('La tarifa no está disponible; consulta de nuevo', 'PRICING_UNAVAILABLE', 503) from None


def resolve_delivery_quote(store, lat, lng, *, pricing=_UNRESOLVED):
    """Cotización completa (zona, distancia, tarifa, ETA) para un punto.

    Lanza `DeliveryContextError` con el status HTTP que corresponde:
    400 coordenadas inválidas, 422 tienda sin geometría, 503 rutas caídas.
    """
    lat, lng = validate_coordinates(lat, lng)
    origin = store_origin(store)
    if origin is None:
        raise DeliveryContextError(
            'Ubicación de la tienda no disponible', 'STORE_LOCATION_MISSING', 422)
    pricing = resolve_pricing(store) if pricing is _UNRESOLVED else pricing
    provider = resolve_route_provider()
    promise_zone = (False if pricing and pricing['force_extended'] else
                    store_promise_zone(store, lat, lng, pricing['zone_id'] if pricing else None))
    try:
        quote = quote_delivery(origin, (lat, lng), route_provider=provider,
                               in_promise_zone=promise_zone, tariffs=pricing['tariffs'] if pricing else None)
        if pricing:
            quote['pricing_version'] = pricing['pricing_version']
        return quote
    except RouteProviderError:
        current_app.logger.warning('Google Routes no disponible al cotizar store_id=%s', store.id)
        raise DeliveryContextError(
            'No se pudo calcular la ruta; intenta de nuevo', 'ROUTE_UNAVAILABLE', 503) from None
