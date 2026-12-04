"""Lectura privada de M02 y descarte explícito de borradores no aceptados."""
from app.models import BusinessHour, Restaurant, RestaurantMarketplaceCategory, db
from app.services import merchant_dossier_service
from app.services.marketplace_delivery_context import store_origin


def profile(owner):
    store = owner.restaurant
    if store is None:
        raise ValueError('La cuenta no tiene un comercio asociado')
    coordinates = store_origin(store)
    return {
        'store_id': store.id, 'name': store.name, 'email': owner.email,
        'address': store.address, 'lat': coordinates[0] if coordinates else None,
        'lng': coordinates[1] if coordinates else None,
        'published': bool(store.marketplace_enabled), 'status': store.marketplace_status,
        'reason': store.marketplace_status_reason,
        'category_ids': [row.category_id for row in RestaurantMarketplaceCategory.query.filter_by(
            restaurant_id=store.id).order_by(RestaurantMarketplaceCategory.category_id).all()],
        'business_hours': [{'weekday': h.weekday, 'opens_at': h.opens_at.strftime('%H:%M'),
                            'closes_at': h.closes_at.strftime('%H:%M')}
                           for h in BusinessHour.query.filter_by(restaurant_id=store.id).order_by(
                               BusinessHour.weekday, BusinessHour.opens_at).all()],
    }


def discard_draft(owner, dossier_id):
    db.session.query(Restaurant).filter_by(id=owner.restaurant_id).with_for_update().one()
    row = merchant_dossier_service.owner_dossier(owner, dossier_id, lock=True)
    if row is None or row.status != 'draft' or row.accepted_at or row.seal:
        raise ValueError('Solo puedes descartar un borrador propio sin aceptación')
    db.session.delete(row)
    db.session.commit()
