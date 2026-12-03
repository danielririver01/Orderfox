"""Direcciones propias del cliente, con ubicación explícita y sin geocodificar texto."""
from decimal import Decimal

from geoalchemy2.elements import WKTElement
from sqlalchemy import func

from app.models import CustomerAddress, DeliveryZone, db
from app.services.marketplace_delivery_context import (
    DeliveryContextError,
    address_coordinates,
    parse_coordinates,
    validate_coordinates,
)


def serialize_address(address):
    coordinates = address_coordinates(address)
    return {'id': address.id, 'label': address.label, 'address': address.address,
            'instructions': address.instructions, 'is_default': address.is_default,
            'has_coordinates': coordinates is not None,
            'lat': coordinates[0] if coordinates else None,
            'lng': coordinates[1] if coordinates else None}


def _validated(data, creating):
    if not isinstance(data, dict):
        raise ValueError('Se requiere un objeto JSON')  # noqa: TRY004 -- Validación HTTP 400.
    values = {}
    for field, maximum in (('label', 80), ('address', None)):
        if creating or field in data:
            value = data.get(field)
            if not isinstance(value, str) or not value.strip() or (maximum and len(value.strip()) > maximum):
                raise ValueError('Indica una etiqueta y una dirección válidas')
            values[field] = value.strip()
    if 'instructions' in data:
        value = data['instructions']
        if value is not None and not isinstance(value, str):
            raise ValueError('Las indicaciones deben ser texto')
        values['instructions'] = value.strip() if value is not None else None
    coordinates = None
    if creating or 'lat' in data or 'lng' in data:
        if 'lat' not in data or 'lng' not in data or isinstance(data['lat'], bool) or isinstance(data['lng'], bool):
            raise ValueError('Confirma ambas coordenadas del pin')
        try:
            coordinates = validate_coordinates(*parse_coordinates(data['lat'], data['lng']))
        except DeliveryContextError:
            raise ValueError('Coordenadas del pin inválidas') from None
    if not values and coordinates is None:
        raise ValueError('Indica los cambios de la dirección')
    return values, coordinates


def save_address(customer, data, address_id=None):
    creating = address_id is None
    row = None if creating else CustomerAddress.query.filter_by(
        id=address_id, customer_id=customer.id).with_for_update().first()
    if not creating and row is None:
        return None
    values, coordinates = _validated(data, creating)
    if creating:
        row = CustomerAddress(customer_id=customer.id, is_default=False)
    try:
        for field, value in values.items():
            setattr(row, field, value)
        if coordinates is not None:
            lat, lng = coordinates
            # WKT sin exponentes, conservando la precisión del float recibido.
            row.location = f'POINT({Decimal(str(lng)):f} {Decimal(str(lat)):f})'
            row.zone_id = None  # Fuera de promesa sigue siendo una dirección válida.
            if db.engine.dialect.name == 'postgresql':
                row.location = WKTElement(row.location, srid=4326)
                zone = db.session.query(DeliveryZone.id).filter(
                    DeliveryZone.is_active.is_(True),
                    func.ST_Covers(DeliveryZone.polygon,
                        func.ST_SetSRID(func.ST_MakePoint(lng, lat), 4326)),
                ).order_by(DeliveryZone.id).first()
                row.zone_id = zone[0] if zone else None
        if creating:
            db.session.add(row)
        db.session.commit()
    except Exception:
        db.session.rollback()
        raise
    return row
