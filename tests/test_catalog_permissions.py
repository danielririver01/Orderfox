"""Administración de catálogo reservada al dueño: web y API deben respetarla."""
import pytest

from tests.catalog_cases import API_CASES, WEB_CASES
from tests.catalog_support import catalog  # noqa: F401


@pytest.mark.parametrize('role', ['waiter', 'cashier'])
def test_real_employee_pin_login_cannot_bypass_owner_catalog_via_api(catalog, role):
    employee = catalog.employee(role)
    catalog.authorize('anonymous')
    response = catalog.client.post('/empleado/' + catalog.teams['a']['slug'],
                                   data={'pin': '3847'}, headers=catalog.headers)
    assert response.status_code == 302
    with catalog.client.session_transaction() as cookie:
        assert cookie['employee_id'] == employee
        assert 'user_id' not in cookie
    # Control: la misma sesión está bloqueada por la vía del panel del dueño.
    web = catalog.client.get(f"/products/{catalog.teams['a']['product']}/edit", headers=catalog.headers)
    assert web.status_code == 403
    before = catalog.observe()
    action = next(case for case in API_CASES if case.name == 'product_edit')
    response = catalog.request(action)
    catalog.expect_rejected(response, 403, before)


@pytest.mark.parametrize('role', ['waiter', 'cashier'])
@pytest.mark.parametrize('case', [case for case in API_CASES if case.mutation], ids=lambda case: case.name)
def test_employee_cannot_mutate_owner_catalog_through_api(catalog, case, role):
    catalog.authorize(role)
    before = catalog.observe()
    catalog.expect_rejected(catalog.request(case), 403, before)


@pytest.mark.parametrize('role', ['waiter', 'cashier'])
@pytest.mark.parametrize('resource,key', [('products', 'hidden'), ('categories', 'hidden_category')])
def test_employee_cannot_read_hidden_owner_catalog(catalog, role, resource, key):
    catalog.authorize(role)
    before = catalog.observe()
    response = catalog.client.get(f"/api/{resource}/{catalog.teams['a'][key]}", headers=catalog.headers)
    catalog.expect_rejected(response, 403, before)


@pytest.mark.parametrize('role', ['waiter', 'cashier'])
@pytest.mark.parametrize('case', WEB_CASES, ids=lambda case: case.name)
def test_employee_is_blocked_from_owner_web_catalog(catalog, case, role):
    catalog.authorize(role)
    before = catalog.observe()
    catalog.expect_rejected(catalog.request(case), 403, before)


@pytest.mark.parametrize('role', ['waiter', 'cashier'])
def test_deactivated_employee_cookie_cannot_mutate_catalog(catalog, role):
    from app.models import User
    catalog.authorize(role)
    user = catalog.db.session.get(User, catalog.employees[role])
    user.is_active = False
    catalog.db.session.commit()
    before = catalog.observe()
    action = next(case for case in API_CASES if case.name == 'product_edit')
    catalog.expect_rejected(catalog.request(action), 403, before)


@pytest.mark.parametrize('surface', ['api', 'web'])
def test_owner_without_modifier_feature_cannot_create_extras(catalog, surface):
    from app.models import Restaurant
    catalog.authorize()
    store = catalog.db.session.get(Restaurant, catalog.teams['a']['store'])
    store.plan_type = 'emprendedor'
    catalog.db.session.commit()
    case = next(case for case in (API_CASES if surface == 'api' else WEB_CASES) if case.name == 'modifier_create')
    before = catalog.observe()
    catalog.expect_rejected(catalog.request(case), 403, before)


@pytest.mark.parametrize('role', ['waiter', 'cashier'])
@pytest.mark.parametrize('transport', ['session', 'jwt'])
@pytest.mark.parametrize('case', API_CASES, ids=lambda case: case.name)
def test_employee_cannot_access_any_administrative_api(catalog, case, role, transport):
    # Las listas también contienen elementos inactivos, no son el menú público.
    catalog.authorize(role, transport=transport)
    before = catalog.observe()
    catalog.expect_rejected(catalog.request(case), 403, before)


@pytest.mark.parametrize('role', ['waiter', 'cashier'])
@pytest.mark.parametrize('transport', ['session', 'jwt'])
@pytest.mark.parametrize('method', ['POST', 'PATCH'])
def test_swap_photo_is_owner_only(catalog, monkeypatch, role, transport, method):
    from app.services.auto_photo_service import AutoPhotoService
    called = []
    monkeypatch.setattr(AutoPhotoService, 'swap_suggested', lambda *args: called.append(args))
    catalog.authorize(role, transport=transport)
    before = catalog.observe()
    for prefix in ('/api/products/', '/products/'):
        response = catalog.client.open(f"{prefix}{catalog.teams['a']['product']}/swap-photo",
                                       method=method, headers=catalog.headers)
        catalog.expect_rejected(response, 403, before)
    assert not called


@pytest.mark.parametrize('transport', ['session', 'jwt'])
@pytest.mark.parametrize('role', ['owner', 'waiter', 'cashier'])
def test_deactivated_identity_cannot_access_catalog(catalog, transport, role):
    from app.models import User
    catalog.authorize(role, transport=transport)
    identity = catalog.teams['a']['owner'] if role == 'owner' else catalog.employees[role]
    catalog.db.session.get(User, identity).is_active = False
    catalog.db.session.commit()
    before = catalog.observe()
    for path in ('/api/products', '/api/categories'):
        catalog.expect_rejected(catalog.client.get(path, headers=catalog.headers), 403, before)


def test_employee_bearer_cannot_borrow_owner_session(catalog):
    from flask_jwt_extended import create_access_token
    employee = catalog.employee('waiter')
    catalog.authorize('owner')
    catalog.headers['Authorization'] = 'Bearer ' + create_access_token(identity=str(employee))
    before = catalog.observe()
    for path in ('/api/products', '/api/categories'):
        catalog.expect_rejected(catalog.client.get(path, headers=catalog.headers), 403, before)


def test_operator_and_marketplace_token_cannot_access_merchant_catalog(catalog):
    from app.models import User
    from flask_jwt_extended import create_access_token
    operator = User(username='Synthetic operator', email='operator@example.test',
                    password='not-a-real-password', role='operator', restaurant_id=None)
    catalog.db.session.add(operator)
    catalog.db.session.commit()
    before = catalog.observe()
    catalog.authorize('owner')  # ningún token puede recurrir a la cookie del dueño
    for identity in (str(operator.id), 'customer:1', '9999999'):
        catalog.headers['Authorization'] = 'Bearer ' + create_access_token(identity=identity)
        for path in ('/api/products', '/api/categories'):
            catalog.expect_rejected(catalog.client.get(path, headers=catalog.headers), 403, before)


@pytest.mark.parametrize('path', ['/api/products', '/api/categories'])
def test_cors_preflight_does_not_require_credentials(catalog, path):
    catalog.authorize('anonymous')
    before = catalog.observe()
    response = catalog.client.options(path, headers={
        'Origin': 'http://localhost:3000', 'Access-Control-Request-Method': 'POST',
        'Access-Control-Request-Headers': 'authorization,content-type',
    })
    assert response.status_code == 200
    assert response.headers['Access-Control-Allow-Origin'] == 'http://localhost:3000'
    assert catalog.observe() == before
