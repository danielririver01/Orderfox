"""Alta gradual del comercio en marketplace (VLZ-54).

La publicación se habilita automáticamente tras validar los datos mínimos.
La moderación manual es una excepción y no forma parte de este endpoint.
"""
from datetime import time

from geoalchemy2.elements import WKTElement

from app.models import (
    BusinessHour, MarketplaceCategory, RestaurantMarketplaceCategory, db,
)


def _parse_time(value):
    if not isinstance(value, str):
        raise ValueError('Cada horario requiere horas en formato HH:MM')
    try:
        return time.fromisoformat(value)
    except ValueError as exc:
        raise ValueError('Hora inválida; use formato HH:MM') from exc


def validate_onboarding(data):
    """Valida completamente antes de modificar el restaurante."""
    if not isinstance(data, dict):
        raise ValueError('Se requiere un objeto JSON')
    address = data.get('address')
    if not isinstance(address, str) or not address.strip():
        raise ValueError('La dirección es obligatoria')
    if len(address.strip()) > 1000:
        raise ValueError('La dirección es demasiado larga')
    try:
        lat, lng = float(data['lat']), float(data['lng'])
    except (KeyError, TypeError, ValueError):
        raise ValueError('Pin de ubicación requerido (lat, lng)')
    if not (-90 <= lat <= 90 and -180 <= lng <= 180):
        raise ValueError('Coordenadas fuera de rango')

    category_ids = data.get('category_ids')
    if not isinstance(category_ids, list) or not category_ids:
        raise ValueError('Selecciona al menos una categoría')
    if any(type(cid) is not int or cid <= 0 for cid in category_ids):
        raise ValueError('category_ids debe contener IDs enteros positivos')
    if len(set(category_ids)) != len(category_ids):
        raise ValueError('No repitas categorías')

    hours_data = data.get('business_hours')
    if not isinstance(hours_data, list) or not hours_data:
        raise ValueError('Configura al menos un horario de atención')
    hours = []
    seen = set()
    for row in hours_data:
        if not isinstance(row, dict):
            raise ValueError('Formato de horario inválido')
        weekday = row.get('weekday')
        if type(weekday) is not int or not 0 <= weekday <= 6:
            raise ValueError('weekday debe ser un número de 0 (lunes) a 6 (domingo)')
        opens_at = _parse_time(row.get('opens_at'))
        closes_at = _parse_time(row.get('closes_at'))
        key = (weekday, opens_at, closes_at)
        if key in seen:
            raise ValueError('No repitas el mismo horario')
        seen.add(key)
        hours.append((weekday, opens_at, closes_at))
    return address.strip(), lat, lng, category_ids, hours


def publish_store(restaurant, data):
    """Guarda configuración validada y publica de forma idempotente."""
    address, lat, lng, category_ids, hours = validate_onboarding(data)
    found = {c.id for c in MarketplaceCategory.query.filter(
        MarketplaceCategory.id.in_(category_ids)
    ).all()}
    if found != set(category_ids):
        raise ValueError('Una o más categorías no existen')

    # WKTElement activa el bind GeoAlchemy en PostGIS; SQLite usa WKT texto.
    location = f'POINT({lng} {lat})'
    if db.engine.dialect.name == 'postgresql':
        location = WKTElement(location, srid=4326)

    try:
        restaurant.address = address
        restaurant.location = location
        restaurant.marketplace_enabled = True
        restaurant.marketplace_status = 'approved'
        restaurant.marketplace_status_reason = None

        RestaurantMarketplaceCategory.query.filter_by(
            restaurant_id=restaurant.id
        ).delete(synchronize_session=False)
        BusinessHour.query.filter_by(restaurant_id=restaurant.id).delete(
            synchronize_session=False
        )
        db.session.add_all([
            RestaurantMarketplaceCategory(restaurant_id=restaurant.id, category_id=cid)
            for cid in category_ids
        ])
        db.session.add_all([
            BusinessHour(restaurant_id=restaurant.id, weekday=weekday,
                         opens_at=opens, closes_at=closes)
            for weekday, opens, closes in hours
        ])
        db.session.commit()
    except Exception:
        db.session.rollback()
        raise
    return restaurant
