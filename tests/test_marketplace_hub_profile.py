"""Hub M02–M05: perfil privado, reanudación y protección del expediente aceptado."""
# ruff: noqa: F811
import pytest
from flask_jwt_extended import create_access_token

from app.models import MarketplaceModerationEvent
from tests.test_marketplace_merchant_dossiers import (  # noqa: F401
    _accept,
    _checks,
    _create,
    setup,
)

ROOT = '/api/v1/marketplace'


def headers(app, actor):
    with app.test_request_context():
        token = create_access_token(identity=str(actor.id), additional_claims={'actor': 'user'})
    return {'Authorization': 'Bearer ' + token}


def test_owner_profile_is_private_and_uses_persisted_business_data(setup, app, client):
    owner, operator, category = setup
    url = ROOT + '/merchant/profile'
    assert client.get(url).status_code == 401
    assert client.get(url, headers=headers(app, operator)).status_code == 403
    response = client.get(url, headers=headers(app, owner))
    assert response.status_code == 200
    assert 'no-store' in response.headers['Cache-Control']
    data = response.get_json()['data']
    assert data['store_id'] == owner.restaurant_id
    assert data['name'] == owner.restaurant.name
    assert data['email'] == owner.email
    assert (data['lat'], data['lng']) == (5, -75)
    assert data['category_ids'] == [category.id]
    assert data['business_hours'] == [{'weekday': 0, 'opens_at': '08:00', 'closes_at': '18:00'}]
    assert data['published'] is False


@pytest.mark.parametrize('state', ['draft', 'pending', 'approved'])
def test_onboarding_cannot_change_profile_while_dossier_is_in_flight(setup, app, client, state):
    owner, operator, category = setup
    row = _create(owner)
    if state in ('pending', 'approved'):
        row = _accept(owner, row)
    if state == 'approved':
        from app.services import merchant_dossier_service as service
        service.review(operator, row.id, _checks(), 'Revisión sintética favorable')
    store = owner.restaurant
    before = (store.address, store.marketplace_enabled, store.marketplace_status,
              MarketplaceModerationEvent.query.count())
    response = client.put(ROOT + '/merchant/onboarding', headers=headers(app, owner), json={
        'address': 'Cambio no autorizado tras expediente', 'lat': 5.4, 'lng': -75.7,
        'category_ids': [category.id],
        'business_hours': [{'weekday': 0, 'opens_at': '10:00', 'closes_at': '20:00'}],
    })
    assert response.status_code == 400
    assert (store.address, store.marketplace_enabled, store.marketplace_status,
            MarketplaceModerationEvent.query.count()) == before


def test_owner_can_discard_only_an_unaccepted_draft(setup, app, client, db):
    from app.models.merchant_dossier import MerchantDossier, MerchantDossierDocument
    owner, operator, _ = setup
    row = _create(owner)
    url = ROOT + f'/merchant/dossiers/{row.id}'
    assert client.delete(url).status_code == 401
    assert client.delete(url, headers=headers(app, operator)).status_code == 403
    response = client.delete(url, headers=headers(app, owner))
    assert response.status_code == 200
    assert db.session.get(MerchantDossier, row.id) is None
    assert MerchantDossierDocument.query.count() == 0
    accepted = _accept(owner, _create(owner))
    response = client.delete(ROOT + f'/merchant/dossiers/{accepted.id}', headers=headers(app, owner))
    assert response.status_code == 400
    assert db.session.get(MerchantDossier, accepted.id).status == 'pending'
    assert MerchantDossierDocument.query.count() == 4
