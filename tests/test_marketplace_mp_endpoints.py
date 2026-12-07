"""Permisos y privacidad sin proveedor ni persistencia OAuth sobre SQLite."""
from unittest.mock import patch

import pytest
from flask_jwt_extended import create_access_token


def bearer(identity):
    return {'Authorization': 'Bearer '+create_access_token(identity=identity)}


@pytest.mark.parametrize('method,path', [
    ('get', '/merchant/mp'), ('delete', '/merchant/mp'),
    ('post', '/merchant/mp/authorizations'), ('post', '/merchant/mp/refresh'),
])
def test_requires_authenticated_owner(client, db, method, path):
    with patch('requests.post') as network:
        response = getattr(client, method)('/api/v1/marketplace'+path)
    assert response.status_code == 401
    assert response.headers['Cache-Control'] == 'no-store'
    network.assert_not_called()


def test_customer_or_inactive_owner_cannot_use_connect(client, sample_user, db):
    with patch('requests.post') as network:
        customer = client.get('/api/v1/marketplace/merchant/mp', headers=bearer('customer:'+str(sample_user.id)))
        assert customer.status_code == 403
        sample_user.is_active = False
        db.session.commit()
        inactive = client.post('/api/v1/marketplace/merchant/mp/authorizations', headers=bearer(str(sample_user.id)))
        assert inactive.status_code == 403
    network.assert_not_called()


def test_disconnected_owner_status_and_disabled_connect_never_contact_provider(client, sample_user):
    headers = bearer(str(sample_user.id))
    with patch('requests.post') as network:
        status = client.get('/api/v1/marketplace/merchant/mp', headers=headers)
        assert status.status_code == 200 and status.json['data']['status'] == 'disconnected'
        start = client.post('/api/v1/marketplace/merchant/mp/authorizations', headers=headers)
        assert start.status_code == 503
        assert 'access_token' not in str(status.json) and 'refresh_token' not in str(status.json)
    network.assert_not_called()


@pytest.mark.parametrize('query', [{}, {'state': 'invalid', 'code': 'synthetic'},
                                 [('state', 'x'), ('state', 'y'), ('code', 'synthetic')]])
def test_callback_rejects_invalid_or_disabled_requests_without_redirect(client, query):
    with patch('requests.post') as network:
        response = client.get('/api/v1/marketplace/merchant/mp/callback', query_string=query)
        assert response.status_code in (400, 503)
        assert 'Location' not in response.headers
        assert response.headers['Referrer-Policy'] == 'no-referrer'
    network.assert_not_called()
