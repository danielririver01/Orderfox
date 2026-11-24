"""Matriz HTTP del catálogo real: API y panel web, sin nuevas rutas."""
from dataclasses import dataclass, field


@dataclass(frozen=True)
class Case:
    name: str
    method: str
    path: str
    payload: dict = field(default_factory=dict)
    json: bool = False
    status: int = 200

    @property
    def mutation(self):
        return self.method != 'GET'

    @property
    def resource(self):
        return '{' in self.path


PRODUCT = {'name': 'CREATED-PRODUCT', 'price': '17000', 'category_id': '{category}', 'is_active': 'true'}
EDIT_PRODUCT = {**PRODUCT, 'name': 'UPDATED-PRODUCT'}
CATEGORY = {'name': 'CREATED-CATEGORY', 'description': 'Synthetic', 'is_active': 'true'}
EDIT_CATEGORY = {**CATEGORY, 'name': 'UPDATED-CATEGORY'}
EXTRA = {'name': 'CREATED-EXTRA', 'extra_price': 700}
OFF = {'is_active': False}
REORDER = {'sort_order': 2}

API_CASES = [
    Case('product_list', 'GET', '/api/products'),
    Case('product_get', 'GET', '/api/products/{product}'),
    Case('product_create', 'POST', '/api/products', PRODUCT, status=201),
    Case('product_edit', 'PUT', '/api/products/{product}', EDIT_PRODUCT),
    Case('product_delete', 'DELETE', '/api/products/{product}'),
    Case('product_toggle', 'PATCH', '/api/products/{product}/toggle', OFF, True),
    Case('modifier_list', 'GET', '/api/products/{product}/modifiers'),
    Case('modifier_create', 'POST', '/api/products/{product}/modifiers', EXTRA, True, 201),
    Case('modifier_toggle', 'PATCH', '/api/products/modifiers/{modifier}/toggle', {}, True),
    Case('modifier_delete', 'DELETE', '/api/products/modifiers/{modifier}'),
    Case('category_list', 'GET', '/api/categories'),
    Case('category_get', 'GET', '/api/categories/{category}'),
    Case('category_create', 'POST', '/api/categories', CATEGORY, status=201),
    Case('category_edit', 'PUT', '/api/categories/{category}', EDIT_CATEGORY),
    Case('category_delete', 'DELETE', '/api/categories/{empty}'),
    Case('category_toggle', 'PATCH', '/api/categories/{category}/toggle', OFF, True),
    Case('category_reorder', 'PATCH', '/api/categories/{category}/reorder', REORDER, True),
]

WEB_CASES = [
    Case('product_list', 'GET', '/products/'),
    Case('product_get', 'GET', '/products/{product}/edit'),
    Case('product_category', 'GET', '/products/category/{category}'),
    Case('product_create', 'POST', '/products/create', PRODUCT, status=302),
    Case('product_edit', 'POST', '/products/{product}/edit', EDIT_PRODUCT, status=302),
    Case('product_delete', 'DELETE', '/products/{product}/delete', status=302),
    Case('product_toggle', 'PATCH', '/products/{product}/toggle', OFF, True),
    Case('product_status', 'GET', '/products/{product}/status'),
    Case('product_set_status', 'PUT', '/products/{product}/status', OFF, True),
    Case('product_sold_out', 'PATCH', '/products/{product}/sold-out', {'is_sold_out': True}, True),
    Case('modifier_list', 'GET', '/products/{product}/api/modifiers'),
    Case('modifier_create', 'POST', '/products/{product}/api/modifiers', EXTRA, True, 201),
    Case('modifier_toggle', 'PATCH', '/products/api/modifiers/{modifier}/toggle', {}, True),
    Case('modifier_delete', 'DELETE', '/products/api/modifiers/{modifier}'),
    Case('category_list', 'GET', '/categories/'),
    Case('category_get', 'GET', '/categories/{category}/edit'),
    Case('category_create', 'POST', '/categories/create', CATEGORY, status=302),
    Case('category_edit', 'POST', '/categories/{category}/edit', EDIT_CATEGORY, status=302),
    Case('category_delete', 'DELETE', '/categories/{empty}/delete', status=302),
    Case('category_toggle', 'PATCH', '/categories/{category}/toggle', OFF, True),
    Case('category_status', 'GET', '/categories/{category}/status'),
    Case('category_set_status', 'PUT', '/categories/{category}/status', OFF, True),
    Case('category_reorder', 'PATCH', '/categories/{category}/reorder', REORDER, True),
]
