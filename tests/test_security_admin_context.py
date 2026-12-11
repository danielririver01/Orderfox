"""Autorización administrativa y prioridad de identidad entre superficies."""
import pytest
from flask_jwt_extended import create_access_token
from tests.catalog_support import catalog  # noqa: F401


@pytest.mark.parametrize('role', ['waiter', 'cashier'])
@pytest.mark.parametrize('transport', ['session', 'jwt'])
@pytest.mark.parametrize('method,path,payload', [
    ('POST', '/api/dashboard/cancel-account', {'confirmation': 'CANCELAR'}),
    ('POST', '/dashboard/cancel-account', {}),
    ('POST', '/dashboard/resume-subscription', {}),
    ('POST', '/dashboard/toggle-status', {'is_open': False}),
    ('POST', '/api/dashboard/toggle-status', {'is_open': False}),
    ('POST', '/api/tables', {'name': 'Injected'}),
    ('GET', '/api/reservations', None),
    ('GET', '/api/reservations/settings', None),
])
def test_staff_cannot_access_owner_administration(catalog, role, transport, method, path, payload):
    from app.models import Restaurant, Table
    catalog.authorize(role, transport=transport)
    restaurant = catalog.db.session.get(Restaurant, catalog.teams['a']['store'])
    before = (restaurant.subscription_state, restaurant.is_open, Table.query.count())
    result = catalog.client.open(path, method=method, headers=catalog.headers, json=payload)
    catalog.db.session.expire_all()
    assert result.status_code == 403, result.get_data(as_text=True)
    assert (restaurant.subscription_state, restaurant.is_open, Table.query.count()) == before


@pytest.mark.parametrize('path', ['/api/orders', '/api/tables', '/api/dashboard/overview'])
@pytest.mark.parametrize('role', ['waiter', 'cashier'])
def test_deactivated_staff_cannot_use_active_required_endpoints(catalog, role, path):
    from app.models import User
    catalog.authorize(role)
    catalog.db.session.get(User, catalog.employees[role]).is_active = False
    catalog.db.session.commit()
    response = catalog.client.get(path, headers=catalog.headers)
    assert response.status_code == 403


@pytest.mark.parametrize('path', ['/orders/', '/dashboard/tables/', '/dashboard/reservations/', '/dashboard/'])
def test_web_bearer_and_foreign_cookie_do_not_mix(catalog, path):
    catalog.authorize(team='b')
    catalog.headers['Authorization'] = 'Bearer ' + create_access_token(identity=str(catalog.teams['a']['owner']))
    response = catalog.client.get(path, headers=catalog.headers)
    assert response.status_code == 403
