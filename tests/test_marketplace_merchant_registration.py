"""Comercio solo marketplace: identidad verificada y ningún plan SaaS activado."""
from unittest.mock import Mock, patch

from app.models import Restaurant, User

URL = '/api/v1/marketplace/merchant/register'
BODY = {'clerk_token': 'synthetic-token', 'store_name': 'Comercio sintético', 'phone': '3000000000'}


def clerk_user(email='new-merchant@example.test', verified=True):
    return Mock(status_code=200, json=lambda: {
        'primary_email_address_id': 'test-email',
        'email_addresses': [{'id': 'test-email', 'email_address': email,
                             'verification': {'status': 'verified' if verified else 'unverified'}}],
    })


def test_new_merchant_registration_never_requires_or_grants_saas_subscription(client, app, db):
    app.config['CLERK_SECRET_KEY'] = 'synthetic-backend-secret'
    with patch('app.services.token_service.TokenService.verify_clerk_jwt', return_value='clerk-new-merchant'), \
            patch('requests.get', return_value=clerk_user()) as api:
        response = client.post(URL, json={**BODY, 'email': 'spoofed@example.test', 'role': 'operator'})
        assert response.status_code == 201
        result = response.get_json()['data']
        again = client.post(URL, json=BODY)
        assert again.status_code == 200
        assert again.get_json()['data']['store_id'] == result['store_id']
    owner = User.query.filter_by(clerk_id='clerk-new-merchant').one()
    assert owner.role == 'owner' and owner.email == 'new-merchant@example.test'
    store = db.session.get(Restaurant, result['store_id'])
    assert store.marketplace_enabled is False and store.marketplace_status == 'none'
    assert store.is_active is False and store.subscription_expires_at is None
    assert owner.token_wallet is None
    assert api.call_count == 1


def test_merchant_registration_rejects_invalid_identity_and_unverified_email(client, app, db):
    app.config['CLERK_SECRET_KEY'] = 'synthetic-backend-secret'
    before = (User.query.count(), Restaurant.query.count())
    with patch('app.services.token_service.TokenService.verify_clerk_jwt', return_value=None):
        assert client.post(URL, json=BODY).status_code == 401
    with patch('app.services.token_service.TokenService.verify_clerk_jwt', return_value='unverified-clerk'), \
            patch('requests.get', return_value=clerk_user(verified=False)):
        assert client.post(URL, json=BODY).status_code == 403
    assert (User.query.count(), Restaurant.query.count()) == before


def test_registration_does_not_link_other_accounts_or_change_existing_roles(client, app, db, sample_user):
    app.config['CLERK_SECRET_KEY'] = 'synthetic-backend-secret'
    previous = (sample_user.clerk_id, sample_user.role, sample_user.restaurant_id)
    with patch('app.services.token_service.TokenService.verify_clerk_jwt', return_value='different-clerk'), \
            patch('requests.get', return_value=clerk_user(sample_user.email)):
        assert client.post(URL, json=BODY).status_code == 409
    assert (sample_user.clerk_id, sample_user.role, sample_user.restaurant_id) == previous
