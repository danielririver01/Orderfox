"""VLZ-54 backend: publicación gradual sin suscripción ni aprobación universal."""
from flask_jwt_extended import create_access_token

from app.models import (
    BusinessHour, MarketplaceCategory, RestaurantMarketplaceCategory, db,
)


def _token(app, user):
    with app.test_request_context('/'):
        return create_access_token(identity=str(user.id), additional_claims={'actor': 'user'})


def _payload(category_id):
    return {
        'address': 'Calle 10 # 5-20', 'lat': 5.421, 'lng': -75.73,
        'category_ids': [category_id],
        'business_hours': [{'weekday': 0, 'opens_at': '08:00', 'closes_at': '18:00'}],
    }


def test_onboarding_publica_comercio_valido_sin_cambiar_plan(client, app, db, sample_user, sample_restaurant):
    category = MarketplaceCategory(name='Comida', slug='comida-onboarding')
    db.session.add(category)
    db.session.commit()
    token = _token(app, sample_user)

    response = client.put('/api/v1/marketplace/merchant/onboarding', json=_payload(category.id),
                          headers={'Authorization': f'Bearer {token}'})
    assert response.status_code == 200
    assert response.get_json()['data']['published'] is True
    assert sample_restaurant.marketplace_status == 'approved'
    assert sample_restaurant.marketplace_enabled is True
    assert sample_restaurant.address == 'Calle 10 # 5-20'
    assert sample_restaurant.plan_type == 'emprendedor'
    assert RestaurantMarketplaceCategory.query.filter_by(
        restaurant_id=sample_restaurant.id, category_id=category.id
    ).count() == 1
    assert BusinessHour.query.filter_by(restaurant_id=sample_restaurant.id).count() == 1


def test_onboarding_idempotente_reemplaza_horarios_no_duplica(client, app, db, sample_user, sample_restaurant):
    category = MarketplaceCategory(name='Panadería', slug='panaderia-onboarding')
    db.session.add(category)
    db.session.commit()
    token = _token(app, sample_user)
    headers = {'Authorization': f'Bearer {token}'}
    client.put('/api/v1/marketplace/merchant/onboarding', json=_payload(category.id), headers=headers)
    changed = _payload(category.id)
    changed['business_hours'][0]['opens_at'] = '09:00'
    response = client.put('/api/v1/marketplace/merchant/onboarding', json=changed, headers=headers)
    assert response.status_code == 200
    assert BusinessHour.query.filter_by(restaurant_id=sample_restaurant.id).count() == 1
    assert BusinessHour.query.filter_by(restaurant_id=sample_restaurant.id).first().opens_at.hour == 9


def test_onboarding_invalido_no_guarda_cambios(client, app, db, sample_user, sample_restaurant):
    token = _token(app, sample_user)
    before = sample_restaurant.address
    enabled_before = sample_restaurant.marketplace_enabled
    response = client.put('/api/v1/marketplace/merchant/onboarding', json={
        **_payload(999999), 'lat': 500,
    }, headers={'Authorization': f'Bearer {token}'})
    assert response.status_code == 400
    assert sample_restaurant.address == before
    assert sample_restaurant.marketplace_enabled == enabled_before


def test_onboarding_requiere_owner_autenticado(client, app, db, sample_user):
    assert client.put('/api/v1/marketplace/merchant/onboarding', json={}).status_code == 401
    sample_user.role = 'cashier'
    db.session.commit()
    token = _token(app, sample_user)
    response = client.put('/api/v1/marketplace/merchant/onboarding', json={},
                          headers={'Authorization': f'Bearer {token}'})
    assert response.status_code == 403
