"""Regresión del switch Activo/Inactivo de Productos.

`PUT /products/<id>/status` es a lo que llama `toggleProduct()` en
`static/js/products.js`. La vista guardaba el cambio pero no devolvía respuesta
(el `return` había quedado como código muerto detrás de `toggle_sold_out`), así
que Flask lanzaba 500 y el front revertía el switch: el producto quedaba
apagado en la base de datos pero el usuario veía un error y el chip sin cambiar.
"""
import pytest
from flask import session
from flask_wtf.csrf import generate_csrf

from app.models import Product
from app.services.product_service import ProductService


@pytest.fixture
def producto(db, sample_restaurant, sample_category):
    product, error = ProductService.create_product(
        restaurant_id=sample_restaurant.id,
        category_id=sample_category.id,
        name='Hamburguesa Clásica',
        price=15000,
    )
    assert error is None
    return product


@pytest.fixture
def sesion_duena(app, client, sample_user):
    """Sesión de la dueña + token CSRF válido.

    El CSRF de la app se valida en un `before_request` manual que no mira
    `WTF_CSRF_ENABLED`, así que el token tiene que ir de verdad.
    """
    with app.test_request_context('/'):
        token = generate_csrf()
        raw = session['csrf_token']

    with client.session_transaction() as sess:
        sess['user_id'] = sample_user.id
        sess['username'] = sample_user.username
        sess['csrf_token'] = raw

    client.csrf_token = token
    return client


def _put_status(client, product_id, payload):
    return client.put(
        f'/products/{product_id}/status',
        json=payload,
        headers={
            'X-Requested-With': 'XMLHttpRequest',
            'X-CSRFToken': client.csrf_token,
        },
    )


class TestProductStatusToggle:
    def test_apagar_devuelve_200_y_guarda(self, db, sesion_duena, producto):
        """El caso que reventaba: el estado cambia → la vista debe responder."""
        response = _put_status(sesion_duena, producto.id, {'is_active': False})

        assert response.status_code == 200
        data = response.get_json()
        assert data['success'] is True
        assert data['is_active'] is False

        db.session.expire_all()
        assert db.session.get(Product, producto.id).is_active is False

    def test_volver_a_encender_devuelve_200(self, db, sesion_duena, producto):
        _put_status(sesion_duena, producto.id, {'is_active': False})
        response = _put_status(sesion_duena, producto.id, {'is_active': True})

        assert response.status_code == 200
        assert response.get_json()['is_active'] is True

        db.session.expire_all()
        assert db.session.get(Product, producto.id).is_active is True

    def test_sin_is_active_devuelve_400(self, db, sesion_duena, producto):
        response = _put_status(sesion_duena, producto.id, {})

        assert response.status_code == 400
        assert 'Datos inválidos' in response.get_json()['error']
