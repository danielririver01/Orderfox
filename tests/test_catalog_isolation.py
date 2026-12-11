"""Aislamiento por comercio: controles propios, recursos ajenos y anónimos."""
import pytest

from tests.catalog_cases import API_CASES, WEB_CASES
from tests.catalog_support import catalog  # noqa: F401


@pytest.mark.parametrize('transport', ['session', 'jwt'])
@pytest.mark.parametrize('case', API_CASES, ids=lambda case: case.name)
def test_owner_api_controls_persist_only_in_own_store(catalog, case, transport):
    catalog.authorize(transport=transport)
    before, foreign = catalog.observe(), catalog.observe('b')
    response = catalog.request(case)
    assert response.status_code == case.status, response.get_data(as_text=True)
    assert catalog.observe('b') == foreign
    catalog.expect_success(case, before)
    if not case.mutation:
        assert 'PRIVATE-PRODUCT-B' not in response.get_data(as_text=True)
        assert 'PUBLIC-PRODUCT-B' not in response.get_data(as_text=True)
        marker = {'product': 'PRODUCT', 'category': 'CATEGORY', 'modifier': 'EXTRA'}[case.name.split('_')[0]]
        assert 'PUBLIC-' + marker + '-A' in response.get_data(as_text=True)


@pytest.mark.parametrize('case', WEB_CASES, ids=lambda case: case.name)
def test_owner_web_controls_persist_only_in_own_store(catalog, case):
    catalog.authorize()
    before, foreign = catalog.observe(), catalog.observe('b')
    response = catalog.request(case)
    assert response.status_code == case.status, response.get_data(as_text=True)
    assert catalog.observe('b') == foreign
    catalog.expect_success(case, before)
    if not case.mutation:
        body = response.get_data(as_text=True)
        assert all(marker not in body for marker in ('PRIVATE-PRODUCT-B', 'PRIVATE-CATEGORY-B',
                                                      'PUBLIC-PRODUCT-B', 'PUBLIC-CATEGORY-B', 'PUBLIC-EXTRA-B'))
        if case.name.endswith('_status'):
            assert response.get_json()['id'] == catalog.teams['a'][case.name.split('_')[0]]
        else:
            marker = {'product': 'PRODUCT', 'category': 'CATEGORY', 'modifier': 'EXTRA'}[case.name.split('_')[0]]
            assert 'PUBLIC-' + marker + '-A' in body


@pytest.mark.parametrize('transport', ['session', 'jwt'])
@pytest.mark.parametrize('case', [case for case in API_CASES if case.resource], ids=lambda case: case.name)
def test_owner_api_cannot_read_or_mutate_foreign_ids(catalog, case, transport):
    catalog.authorize(transport=transport)
    before = catalog.observe()
    response = catalog.request(case, target='b')
    catalog.expect_rejected(response, 404, before)
    assert 'PRIVATE-PRODUCT-B' not in response.get_data(as_text=True)
    assert 'PRIVATE-CATEGORY-B' not in response.get_data(as_text=True)
    assert 'PUBLIC-EXTRA-B' not in response.get_data(as_text=True)


@pytest.mark.parametrize('case', [case for case in WEB_CASES if case.resource], ids=lambda case: case.name)
def test_owner_web_cannot_read_or_mutate_foreign_ids(catalog, case):
    catalog.authorize()
    before = catalog.observe()
    catalog.expect_rejected(catalog.request(case, target='b'), 404, before)


@pytest.mark.parametrize('case', [case for case in API_CASES if case.resource], ids=lambda case: case.name)
def test_foreign_and_nonexistent_api_resources_are_indistinguishable(catalog, case):
    catalog.authorize(transport='jwt')
    catalog.teams['missing'] = {**catalog.teams['a'], **dict.fromkeys(
        ('product', 'category', 'modifier', 'empty'), 9999999)}
    before = catalog.observe()
    foreign = catalog.request(case, target='b')
    missing = catalog.request(case, target='missing')
    catalog.expect_rejected(foreign, 404, before)
    catalog.expect_rejected(missing, 404, before)
    assert foreign.get_json() == missing.get_json()


@pytest.mark.parametrize('case', API_CASES, ids=lambda case: case.name)
def test_anonymous_api_request_is_rejected_without_changes(catalog, case):
    catalog.authorize('anonymous')
    before = catalog.observe()
    catalog.expect_rejected(catalog.request(case), 401, before)


@pytest.mark.parametrize('case', WEB_CASES, ids=lambda case: case.name)
def test_anonymous_web_request_is_rejected_without_changes(catalog, case):
    catalog.authorize('anonymous')
    before = catalog.observe()
    # El before_request de dueño rechaza primero con 403 para solicitudes AJAX.
    catalog.expect_rejected(catalog.request(case), 403, before)


@pytest.mark.parametrize('transport', ['session', 'jwt'])
@pytest.mark.parametrize('operation', ['product_create', 'product_edit'])
def test_api_foreign_category_cannot_be_assigned_to_own_product(catalog, transport, operation):
    catalog.authorize(transport=transport)
    case = next(case for case in API_CASES if case.name == operation)
    payload = {**case.payload, 'category_id': str(catalog.teams['b']['category'])}
    before = catalog.observe()
    catalog.expect_rejected(catalog.request(case, payload=payload), 400, before)


@pytest.mark.parametrize('operation', ['product_create', 'product_edit'])
def test_web_foreign_category_is_invalid_form_and_does_not_persist(catalog, operation):
    catalog.authorize()
    case = next(case for case in WEB_CASES if case.name == operation)
    payload = {**case.payload, 'category_id': str(catalog.teams['b']['category'])}
    before = catalog.observe()
    # WTForms muestra el formulario inválido (200), no una redirección de éxito.
    catalog.expect_rejected(catalog.request(case, payload=payload), 200, before)


@pytest.mark.parametrize('operation', ['product_create', 'category_create', 'modifier_create'])
@pytest.mark.parametrize('transport', ['session', 'jwt'])
def test_creation_ignores_injected_restaurant_and_parent_fields(catalog, operation, transport):
    catalog.authorize(transport=transport, claims={'restaurant_id': catalog.teams['b']['store']})
    case = next(case for case in API_CASES if case.name == operation)
    payload = {**case.payload, 'restaurant_id': catalog.teams['b']['store'],
               'product_id': catalog.teams['b']['product'], 'user_id': catalog.teams['b']['owner']}
    before, foreign = catalog.observe(), catalog.observe('b')
    response = catalog.request(case, payload=payload)
    assert response.status_code == 201
    catalog.expect_success(case, before)
    assert catalog.observe('b') == foreign


@pytest.mark.parametrize('operation', ['product_list', 'category_list'])
@pytest.mark.parametrize('transport', ['session', 'jwt'])
def test_private_lists_are_scoped_even_when_query_requests_other_store(catalog, operation, transport):
    catalog.authorize(transport=transport)
    path = next(case.path for case in API_CASES if case.name == operation)
    before = catalog.observe()
    response = catalog.client.get(path + f"?restaurant_id={catalog.teams['b']['store']}", headers=catalog.headers)
    assert response.status_code == 200
    kind = operation.split('_')[0]
    items = response.get_json()['data']['products' if kind == 'product' else 'categories']
    assert {row['id'] for row in items} == {row['id'] for row in catalog.observe('a')[kind]}
    assert catalog.observe() == before


@pytest.mark.parametrize('transport', ['session', 'jwt'])
def test_foreign_category_filter_cannot_leak_private_products(catalog, transport):
    catalog.authorize(transport=transport)
    before = catalog.observe()
    response = catalog.client.get(f"/api/products?category_id={catalog.teams['b']['category']}",
                                  headers=catalog.headers)
    assert response.status_code == 200
    assert response.get_json()['data']['products'] == []
    assert catalog.observe() == before


def test_bearer_identity_takes_precedence_over_another_owner_cookie(catalog):
    catalog.authorize(team='b')
    from flask_jwt_extended import create_access_token
    catalog.headers['Authorization'] = 'Bearer ' + create_access_token(identity=str(catalog.teams['a']['owner']))
    before = catalog.observe()
    for kind in ('product', 'category'):
        resource = 'products' if kind == 'product' else 'categories'
        foreign = catalog.client.get(f"/api/{resource}/{catalog.teams['b'][kind]}", headers=catalog.headers)
        catalog.expect_rejected(foreign, 404, before)
        own = catalog.client.get(f"/api/{resource}/{catalog.teams['a'][kind]}", headers=catalog.headers)
        assert own.status_code == 200 and own.get_json()['data']['id'] == catalog.teams['a'][kind]


def test_invalid_bearer_cannot_fall_back_to_owner_cookie(catalog):
    catalog.authorize()
    catalog.headers['Authorization'] = 'Bearer invalid-token'
    before = catalog.observe()
    for path in ('/api/products', '/api/categories'):
        catalog.expect_rejected(catalog.client.get(path, headers=catalog.headers), 401, before)


@pytest.mark.parametrize('team', ['a', 'b'])
def test_public_menu_is_visible_without_private_catalog_information(catalog, team):
    catalog.authorize('anonymous')
    before = catalog.observe()
    response = catalog.client.get('/api/public/menu/' + catalog.teams[team]['slug'])
    assert response.status_code == 200
    text = response.get_data(as_text=True)
    assert 'PUBLIC-PRODUCT-' + team.upper() in text
    assert 'PRIVATE-PRODUCT-' not in text
    assert 'PRIVATE-CATEGORY-' not in text
    assert all(key not in text for key in ('pin_hash', 'clerk_id', 'ntfy_topic', 'subscription_expires_at'))
    assert catalog.observe() == before


def test_service_resource_resolution_and_invalid_relations_are_scoped(catalog):
    from app.services.category_service import CategoryService
    from app.services.product_service import ProductService
    a, b = catalog.teams['a'], catalog.teams['b']
    before = catalog.observe()
    assert ProductService.get_product(a['store'], b['product']) is None
    assert ProductService.get_modifier(a['store'], b['modifier']) is None
    assert CategoryService.get_category(a['store'], b['category']) is None
    assert ProductService.get_modifiers_for_product(a['store'], b['product']) == []
    product, error = ProductService.create_product(a['store'], b['category'], 'Rejected', 1)
    assert product is None and error == 'Categoría inválida'
    modifier, error = ProductService.create_modifier(a['store'], b['product'], 'Rejected')
    assert modifier is None and error == 'Producto no encontrado'
    assert catalog.observe() == before


@pytest.mark.parametrize('case', [case for case in WEB_CASES if case.resource], ids=lambda case: case.name)
def test_web_bearer_cannot_use_a_different_owner_cookie(catalog, case):
    from flask_jwt_extended import create_access_token
    catalog.authorize(team='b')
    catalog.headers['Authorization'] = 'Bearer ' + create_access_token(identity=str(catalog.teams['a']['owner']))
    before = catalog.observe()
    catalog.expect_rejected(catalog.request(case, target='b'), 403, before)


@pytest.mark.parametrize('path', ['/products/', '/categories/'])
def test_web_bearer_rejects_different_owner_cookie_before_render(catalog, path):
    from flask_jwt_extended import create_access_token
    catalog.authorize(team='b')
    catalog.headers['Authorization'] = 'Bearer ' + create_access_token(identity=str(catalog.teams['a']['owner']))
    before = catalog.observe()
    catalog.expect_rejected(catalog.client.get(path, headers=catalog.headers), 403, before)


def test_web_bearer_with_matching_owner_cookie_is_allowed(catalog):
    from flask_jwt_extended import create_access_token
    catalog.authorize(team='a')
    catalog.headers['Authorization'] = 'Bearer ' + create_access_token(identity=str(catalog.teams['a']['owner']))
    before = catalog.observe()
    response = catalog.client.get('/products/', headers=catalog.headers)
    assert response.status_code == 200
    assert 'PUBLIC-PRODUCT-A' in response.get_data(as_text=True)
    assert catalog.observe() == before
