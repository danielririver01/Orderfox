"""Lectura privada de pedidos marketplace para el cliente móvil."""

from flask import Blueprint, jsonify, request

from app.services.marketplace_order_history_service import (
    customer_order,
    customer_orders,
)
from app.utils.jwt_auth import get_current_customer_jwt

orders_bp = Blueprint('customer_orders', __name__)


def _active_customer():
    customer = get_current_customer_jwt()
    return customer if customer is not None and customer.is_active else None


def _serialize(order):
    return {
        'id': order.id,
        'order_number': order.order_number,
        'store_id': order.restaurant_id,
        'store_name': order.restaurant.name,
        'status': order.status,
        'total': order.total,
        'created_at': order.created_at.isoformat() if order.created_at else None,
        'items': [
            {'name': item.product_name, 'quantity': item.quantity,
             'image_url': item.product.image_url if item.product is not None else None}
            for item in order.items
        ],
    }


@orders_bp.get('/orders')
def list_customer_orders():
    customer = _active_customer()
    if customer is None:
        return jsonify({'success': False, 'error': 'Se requiere una cuenta de cliente activa'}), 401

    raw_before = request.args.get('before_id')
    if raw_before is not None and (
        len(raw_before) > 10 or not raw_before.isascii() or not raw_before.isdecimal()
        or not 1 <= int(raw_before) <= 2_147_483_647
    ):
        return jsonify({'success': False, 'error': 'before_id debe ser un entero positivo'}), 400
    orders, next_cursor = customer_orders(customer.id, int(raw_before) if raw_before else None)
    return jsonify({'success': True, 'data': {
        'orders': [_serialize(order) for order in orders], 'next_cursor': next_cursor,
    }})


@orders_bp.get('/orders/<int:order_id>')
def get_customer_order(order_id):
    customer = _active_customer()
    if customer is None:
        return jsonify({'success': False, 'error': 'Se requiere una cuenta de cliente activa'}), 401
    order = customer_order(customer.id, order_id)
    if order is None:
        return jsonify({'success': False, 'error': 'Pedido no encontrado'}), 404
    return jsonify({'success': True, 'data': _serialize(order)})


ORDER_SCHEMAS = {
    'CustomerOrder': {
        'type': 'object',
        'required': ['id', 'order_number', 'store_id', 'store_name', 'status', 'total',
                     'created_at', 'items'],
        'properties': {
            'id': {'type': 'integer'},
            'order_number': {'type': 'string'},
            'store_id': {'type': 'integer',
                         'description': 'Comercio del pedido; permite repetir la compra en su ficha.'},
            'store_name': {'type': 'string'},
            'status': {'type': 'string'},
            'total': {'type': 'integer', 'description': 'Total pagado en pesos colombianos.'},
            'created_at': {'type': 'string', 'format': 'date-time', 'nullable': True},
            'items': {'type': 'array', 'items': {'type': 'object', 'required': ['name', 'quantity'],
                'properties': {
                    'name': {'type': 'string'},
                    'quantity': {'type': 'integer'},
                    'image_url': {'type': 'string', 'nullable': True,
                                  'description': 'Foto del producto en el catálogo; null si ya no existe.'},
                }}},
        },
    },
}

_order_ref = {'$ref': '#/components/schemas/CustomerOrder'}
ORDER_PATHS = {
    '/orders': {'get': {
        'operationId': 'listCustomerMarketplaceOrders', 'summary': 'Listar pedidos propios',
        'security': [{'BearerAuth': []}],
        'parameters': [{'name': 'before_id', 'in': 'query', 'schema': {'type': 'integer', 'minimum': 1}}],
        'responses': {
            '200': {'description': 'Pedidos propios, de más reciente a más antiguo',
                'content': {'application/json': {'schema': {'type': 'object', 'properties': {
                    'success': {'type': 'boolean'}, 'data': {'type': 'object', 'properties': {
                        'orders': {'type': 'array', 'items': _order_ref},
                        'next_cursor': {'type': 'integer', 'nullable': True},
                    }},
                }}}}},
            '400': {'description': 'Cursor inválido'},
            '401': {'description': 'Se requiere una cuenta de cliente activa'},
        },
    }},
    '/orders/{order_id}': {'get': {
        'operationId': 'getCustomerMarketplaceOrder', 'summary': 'Consultar pedido propio',
        'security': [{'BearerAuth': []}],
        'parameters': [{'name': 'order_id', 'in': 'path', 'required': True, 'schema': {'type': 'integer'}}],
        'responses': {
            '200': {'description': 'Pedido propio',
                'content': {'application/json': {'schema': {'type': 'object', 'properties': {
                    'success': {'type': 'boolean'}, 'data': _order_ref,
                }}}}},
            '401': {'description': 'Se requiere una cuenta de cliente activa'},
            '404': {'description': 'Pedido marketplace propio no encontrado'},
        },
    }},
}
