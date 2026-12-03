"""Formas de solicitud y alias administrativos que deben respetar el rol dueño."""
import json

import pytest

from tests.catalog_support import catalog  # noqa: F401


@pytest.mark.parametrize('resource,key', [('products', 'hidden'), ('categories', 'hidden_category')])
@pytest.mark.parametrize('role', ['waiter', 'cashier'])
def test_plain_browser_api_get_is_json_forbidden(catalog, resource, key, role):
    catalog.authorize(role)
    before = catalog.observe()
    response = catalog.client.get(f"/api/{resource}/{catalog.teams['a'][key]}",
                                  headers={'Accept': 'text/html'})
    catalog.expect_rejected(response, 403, before)
    assert response.is_json and response.json['error'] == 'forbidden'
    assert 'Location' not in response.headers


@pytest.mark.parametrize('transport', ['session', 'jwt'])
def test_inactive_owner_cannot_read_private_catalog(catalog, transport):
    from app.models import User
    catalog.authorize(transport=transport)
    user = catalog.db.session.get(User, catalog.teams['a']['owner'])
    user.is_active = False
    catalog.db.session.commit()
    before = catalog.observe()
    response = catalog.client.get(f"/api/products/{catalog.teams['a']['hidden']}", headers=catalog.headers)
    catalog.expect_rejected(response, 403, before)


@pytest.mark.parametrize('method', ['PATCH', 'POST'])
@pytest.mark.parametrize('role', ['waiter', 'cashier'])
def test_employee_cannot_swap_photo_through_either_alias(catalog, method, role):
    catalog.authorize(role)
    before = catalog.observe()
    response = catalog.client.open(f"/api/products/{catalog.teams['a']['product']}/swap-photo",
                                   method=method, headers=catalog.headers)
    catalog.expect_rejected(response, 403, before)


@pytest.mark.parametrize('method', ['PATCH', 'POST'])
@pytest.mark.parametrize('transport', ['session', 'jwt'])
def test_owner_can_swap_existing_photo_without_external_services(catalog, method, transport):
    from app.models import Product
    catalog.authorize(transport=transport)
    product = catalog.db.session.get(Product, catalog.teams['a']['product'])
    product.is_auto_image = True
    product.image_url = 'https://example.test/original.jpg'
    product.suggested_image_pool = json.dumps(['https://example.test/replacement.jpg'])
    catalog.db.session.commit()
    before_other = catalog.observe('b')
    response = catalog.client.open(f'/api/products/{product.id}/swap-photo', method=method, headers=catalog.headers)
    assert response.status_code == 200 and response.json['success'] is True
    row = next(row for row in catalog.observe('a')['product'] if row['id'] == product.id)
    assert row['image_url'] == 'https://example.test/replacement.jpg'
    assert row['suggested_image_pool'] is None
    assert catalog.observe('b') == before_other
