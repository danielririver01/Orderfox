"""Opt-in del comercio: guarda datos, sin publicar antes de verificar (VLZ-54)."""
from datetime import time

from geoalchemy2.elements import WKTElement

from app.models import (
    BusinessHour,
    DeliveryZone,
    MarketplaceCategory,
    MarketplaceModerationEvent,
    RestaurantMarketplaceCategory,
    db,
)


def _parse_time(value):
    if not isinstance(value, str):
        raise ValueError('Cada horario requiere horas en formato HH:MM')  # noqa: TRY004 - contrato de validación HTTP 400
    try:
        return time.fromisoformat(value)
    except ValueError as exc:
        raise ValueError('Hora inválida; use formato HH:MM') from exc


def validate_onboarding(data):
    """Valida completamente antes de modificar el restaurante."""
    if not isinstance(data, dict):
        raise ValueError('Se requiere un objeto JSON')  # noqa: TRY004 - contrato de validación HTTP 400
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
            raise ValueError('Formato de horario inválido')  # noqa: TRY004 - contrato de validación HTTP 400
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


def submit_store(owner, data):
    """Guarda configuración validada y deja la vitrina pendiente de revisión."""
    restaurant = owner.restaurant
    if restaurant is None:
        raise ValueError('La cuenta no tiene un comercio asociado')
    # Mismo orden de bloqueo que creación/aceptación/revisión de expedientes.
    # Un perfil bajo revisión no puede cambiar mediante otro cliente ni en carrera.
    from app.models.merchant_dossier import MerchantDossier
    restaurant = db.session.query(type(restaurant)).filter_by(id=restaurant.id).populate_existing().with_for_update().one()
    if MerchantDossier.query.filter(
        MerchantDossier.restaurant_id == restaurant.id,
        MerchantDossier.status.in_(('draft', 'pending', 'approved')),
    ).first():
        raise ValueError('Descarta el borrador antes de editar; un expediente aceptado no se modifica durante la revisión')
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
        if db.engine.dialect.name == 'postgresql':
            from sqlalchemy import func
            matching_zone = db.session.query(DeliveryZone.id).filter(
                DeliveryZone.is_active.is_(True),
                func.ST_Covers(
                    DeliveryZone.polygon,
                    func.ST_SetSRID(func.ST_MakePoint(lng, lat), 4326),
                ),
            ).order_by(DeliveryZone.id).first()
            restaurant.zone_id = matching_zone[0] if matching_zone else None
        was_rejected = restaurant.marketplace_status == 'rejected'
        was_pending = restaurant.marketplace_status == 'pending'
        restaurant.marketplace_enabled = False
        restaurant.marketplace_status = 'pending'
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
        if not was_pending:
            db.session.add(MarketplaceModerationEvent(
                restaurant_id=restaurant.id,
                actor_user_id=owner.id,
                action='resubmitted' if was_rejected else 'submitted',
                reason=None,
            ))
        db.session.commit()
    except Exception:
        db.session.rollback()
        raise
    return restaurant


def pending_review_queue():
    """Tiendas que todavía no son visibles y esperan revisión del operador."""
    from app.models import Restaurant
    return Restaurant.query.filter_by(marketplace_status='pending').order_by(Restaurant.id).all()


def review_store(operator, store_id, decision, reason):
    """Aprueba/rechaza una solicitud pendiente y guarda actor y motivo."""
    from app.models import Restaurant
    if decision not in ('approved', 'rejected'):
        raise ValueError('decision debe ser approved o rejected')
    if not isinstance(reason, str) or not reason.strip():
        raise ValueError('El motivo es obligatorio')
    if len(reason.strip()) > 2000:
        raise ValueError('El motivo es demasiado largo')
    restaurant = Restaurant.query.filter_by(id=store_id, marketplace_status='pending').first()
    if restaurant is None:
        return None
    from app.models.merchant_dossier import MerchantDossier
    if MerchantDossier.query.filter_by(restaurant_id=store_id).first():
        raise ValueError('Revisa el expediente digital y todas sus comprobaciones antes de publicar')
    try:
        restaurant.marketplace_status = decision
        restaurant.marketplace_enabled = decision == 'approved'
        restaurant.marketplace_status_reason = None if decision == 'approved' else reason.strip()
        db.session.add(MarketplaceModerationEvent(
            restaurant_id=restaurant.id,
            actor_user_id=operator.id,
            action=decision,
            reason=reason.strip(),
        ))
        db.session.commit()
    except Exception:
        db.session.rollback()
        raise
    return restaurant
