"""VLZ-57 [1.7]: carrito y checkout del marketplace.

Expone cotización firmada y confirmación idempotente sin cobro.

Errores con el contrato del marketplace: `{"success": false, "error_code": ...,
"message": ...}` y el status de `CartError`.
"""

from flask import Blueprint, jsonify, request

from app.models import CustomerAddress
from app.services.marketplace_address_service import save_address, serialize_address
from app.services.marketplace_cart_service import (
    FREE_DELIVERY_THRESHOLD,
    MAX_CART_LINES,
    MAX_LINE_QUANTITY,
    SERVICE_FEE,
    CartError,
    build_quote,
)
from app.services.marketplace_checkout_service import (
    checkout,
    checkout_result,
    sign_quote,
)
from app.services.marketplace_delivery_context import resolve_store
from app.utils.jwt_auth import get_current_customer_jwt

checkout_bp = Blueprint('checkout', __name__)

AUTH_REQUIRED_MESSAGE = 'Se requiere una cuenta de cliente activa'


def _error(code, message, status):
    return jsonify({'success': False, 'error_code': code, 'message': message}), status


def _active_customer():
    customer = get_current_customer_jwt()
    return customer if customer is not None and customer.is_active else None


@checkout_bp.get('/cart/addresses')
def cart_addresses():
    customer = _active_customer()
    if customer is None:
        return _error('CUSTOMER_AUTH_REQUIRED', AUTH_REQUIRED_MESSAGE, 401)

    addresses = CustomerAddress.query.filter_by(customer_id=customer.id).order_by(
        CustomerAddress.is_default.desc(), CustomerAddress.id).all()
    return jsonify({'success': True, 'data': [serialize_address(address) for address in addresses]})


@checkout_bp.post('/cart/addresses')
@checkout_bp.patch('/cart/addresses/<int:address_id>')
def write_address(address_id=None):
    customer = _active_customer()
    if customer is None:
        return _error('CUSTOMER_AUTH_REQUIRED', AUTH_REQUIRED_MESSAGE, 401)
    try:
        address = save_address(customer, request.get_json(silent=True), address_id)
    except ValueError as exc:
        return _error('INVALID_ADDRESS', str(exc), 400)
    if address is None:
        return _error('ADDRESS_NOT_FOUND', 'Dirección no encontrada', 404)
    return jsonify({'success': True, 'data': serialize_address(address)}), 201 if address_id is None else 200


@checkout_bp.post('/cart/quote')
def quote_cart():
    """Cotiza el carrito sin crear pedido (domicilio, zona, ETA y total)."""
    customer = _active_customer()
    if customer is None:
        return _error('CUSTOMER_AUTH_REQUIRED', AUTH_REQUIRED_MESSAGE, 401)

    body = request.get_json(silent=True)
    payload = body if isinstance(body, dict) else {}
    store_id = payload.get('store_id')
    # `bool` es subclase de `int`: se rechaza explícitamente.
    if isinstance(store_id, bool) or not isinstance(store_id, int) or store_id <= 0:
        return _error('STORE_REQUIRED', 'Indica la tienda del carrito', 400)
    store = resolve_store(store_id)
    if store is None:
        return _error('STORE_NOT_FOUND', 'Tienda no encontrada', 404)

    data, error = build_quote(store, customer, payload)
    if error is not None:
        return _error(error.code, error.message, error.status)
    data['quote_token'] = sign_quote(customer, payload, data)
    return jsonify({'success': True, 'data': data})


@checkout_bp.post('/orders')
def create_order():
    customer = _active_customer()
    if customer is None:
        return _error('CUSTOMER_AUTH_REQUIRED', AUTH_REQUIRED_MESSAGE, 401)
    try:
        order, created = checkout(customer, request.get_json(silent=True),
                                  request.headers.get('Idempotency-Key', ''))
    except CartError as exc:
        return _error(exc.code, exc.message, exc.status)
    return jsonify({'success': True, 'data': checkout_result(order, created)}), 201 if created else 200


# ─────────────────────────────── OpenAPI ────────────────────────────────

_cart_modifier_schema = {
    'type': 'object', 'required': ['id', 'name', 'price'],
    'properties': {
        'id': {'type': 'integer'},
        'name': {'type': 'string'},
        'price': {'type': 'integer', 'minimum': 0},
    },
}

_cart_item_schema = {
    'type': 'object',
    'required': ['product_id', 'name', 'unit_price', 'quantity', 'modifiers', 'subtotal'],
    'properties': {
        'product_id': {'type': 'integer'},
        'name': {'type': 'string'},
        'unit_price': {'type': 'integer', 'description': 'Producto + modificadores, por unidad'},
        'quantity': {'type': 'integer', 'minimum': 1, 'maximum': MAX_LINE_QUANTITY},
        'modifiers': {'type': 'array', 'items': _cart_modifier_schema},
        'subtotal': {'type': 'integer'},
    },
}

_cart_delivery_schema = {
    'type': 'object',
    'required': ['zone', 'distance_km', 'eta_min', 'quoted_delivery_fee',
                 'charged_delivery_fee', 'free_delivery', 'free_delivery_threshold'],
    'properties': {
        'zone': {'type': 'string', 'enum': ['promise', 'extended']},
        'distance_km': {'type': 'number'},
        'eta_min': {'type': 'integer'},
        'quoted_delivery_fee': {'type': 'integer', 'description': 'Tarifa cotizada antes del umbral'},
        'charged_delivery_fee': {'type': 'integer', 'description': 'Lo que paga el cliente'},
        'free_delivery': {'type': 'boolean'},
        'free_delivery_threshold': {'type': 'integer',
                                    'description': 'Umbral evaluado solo sobre productos'},
        'pricing_version': {'$ref': '#/components/schemas/MarketplacePricingVersion'},
    },
}

CHECKOUT_SCHEMAS = {
    'MarketplacePricingVersion': {
        'type': 'object', 'description': 'Referencia opcional de reglas publicadas; no expone comisiones.',
        'required': ['configuration_id', 'publication_id', 'version', 'manifest_sha256', 'zone_id'],
        'properties': {'configuration_id': {'type': 'integer'}, 'publication_id': {'type': 'integer'},
                       'version': {'type': 'string'}, 'manifest_sha256': {'type': 'string'},
                       'zone_id': {'type': 'integer'}},
    },
    'MarketplaceCartQuoteRequest': {
        'type': 'object',
        'required': ['store_id', 'items', 'delivery'],
        'additionalProperties': False,
        'properties': {
            'store_id': {'type': 'integer', 'minimum': 1},
            'items': {
                'type': 'array', 'minItems': 1, 'maxItems': MAX_CART_LINES,
                'items': {
                    'type': 'object', 'required': ['product_id'], 'additionalProperties': False,
                    'properties': {
                        'product_id': {'type': 'integer', 'minimum': 1},
                        'quantity': {'type': 'integer', 'minimum': 1, 'maximum': MAX_LINE_QUANTITY},
                        'modifier_ids': {'type': 'array', 'uniqueItems': True,
                                         'items': {'type': 'integer', 'minimum': 1}},
                    },
                },
            },
            'delivery': {
                'type': 'object',
                'description': 'address_id tiene prioridad; lat/lng si no hay dirección guardada',
                'properties': {
                    'address_id': {'type': 'integer', 'minimum': 1},
                    'lat': {'type': 'number', 'minimum': -90, 'maximum': 90},
                    'lng': {'type': 'number', 'minimum': -180, 'maximum': 180},
                },
            },
        },
    },
    'MarketplaceCartQuote': {
        'type': 'object',
        'required': ['store', 'items', 'subtotal', 'delivery', 'service_fee', 'total', 'currency'],
        'properties': {
            'store': {'type': 'object', 'properties': {
                'id': {'type': 'integer'}, 'name': {'type': 'string'},
                'is_open': {'type': 'boolean'}}},
            'items': {'type': 'array', 'items': _cart_item_schema},
            'subtotal': {'type': 'integer', 'description': 'Suma de productos; base del umbral'},
            'delivery': _cart_delivery_schema,
            'service_fee': {'type': 'integer', 'enum': [SERVICE_FEE]},
            'total': {'type': 'integer', 'description': 'productos + domicilio cobrado + servicio'},
            'currency': {'type': 'string', 'enum': ['COP']},
        },
    },
}

_cart_quote_ref = {'$ref': '#/components/schemas/MarketplaceCartQuote'}

CHECKOUT_PATHS = {
    '/cart/quote': {'post': {
        'operationId': 'quoteMarketplaceCart',
        'summary': 'Cotizar el carrito (sin crear pedido)',
        'description': ('Valida tienda, productos y modificadores, y devuelve el total con '
                        'domicilio. Domicilio gratis desde '
                        f'${FREE_DELIVERY_THRESHOLD} en productos. Nunca crea pedido.'),
        'security': [{'BearerAuth': []}],
        'requestBody': {'required': True, 'content': {'application/json': {'schema': {
            '$ref': '#/components/schemas/MarketplaceCartQuoteRequest'}}}},
        'responses': {
            '200': {'description': 'Cotización del carrito',
                    'content': {'application/json': {'schema': {
                        'type': 'object', 'required': ['success', 'data'],
                        'properties': {'success': {'type': 'boolean'}, 'data': _cart_quote_ref}}}}},
            '400': {'description': 'Carrito, coordenadas o modificadores inválidos '
                                   '(`CART_EMPTY`, `CART_TOO_LARGE`, `INVALID_ITEM`, '
                                   '`CART_STORE_MISMATCH`, `INVALID_MODIFIER`, '
                                   '`DELIVERY_REQUIRED`, `INVALID_COORDINATES`, '
                                   '`MIN_ORDER_NOT_MET`, `STORE_REQUIRED`)'},
            '401': {'description': 'Sin JWT de cliente activo (`CUSTOMER_AUTH_REQUIRED`)'},
            '404': {'description': 'Tienda no encontrada o dirección ajena '
                                   '(`STORE_NOT_FOUND`, `ADDRESS_NOT_FOUND`)'},
            '409': {'description': 'La tienda está cerrada ahora (`STORE_CLOSED`)'},
            '422': {'description': 'La tienda no tiene geometría registrada '
                                   '(`STORE_LOCATION_MISSING`)'},
            '503': {'description': 'Proveedor de rutas no disponible (`ROUTE_UNAVAILABLE`)'},
        },
    }},
}

CHECKOUT_SCHEMAS['MarketplaceCartQuote']['properties']['quote_token'] = {'type': 'string'}
CHECKOUT_SCHEMAS['MarketplaceCartQuote']['required'].append('quote_token')
CHECKOUT_SCHEMAS['MarketplaceCartQuoteRequest']['properties']['delivery']['properties']['address'] = {
    'type': 'string', 'maxLength': 500,
}
CHECKOUT_SCHEMAS['MarketplaceCheckoutRequest'] = {
    **CHECKOUT_SCHEMAS['MarketplaceCartQuoteRequest'],
    'required': ['store_id', 'items', 'delivery', 'quote_token'],
    'properties': {
        **CHECKOUT_SCHEMAS['MarketplaceCartQuoteRequest']['properties'],
        'quote_token': {'type': 'string'},
        'notes': {'type': 'string', 'maxLength': 500},
    },
}
CHECKOUT_SCHEMAS['MarketplaceCheckoutResult'] = {
    'type': 'object', 'properties': {
        'created': {'type': 'boolean'}, 'order': {'type': 'object', 'properties': {
            'id': {'type': 'integer'}, 'order_number': {'type': 'string'},
            'status': {'type': 'string'}, 'created_at': {'type': 'string', 'format': 'date-time'},
        }}, 'totals': _cart_quote_ref,
    },
}
CHECKOUT_PATHS['/orders'] = {'post': {
    'operationId': 'createMarketplaceOrder', 'summary': 'Confirmar pedido propio sin cobro',
    'security': [{'BearerAuth': []}],
    'parameters': [{'name': 'Idempotency-Key', 'in': 'header', 'required': True,
                    'schema': {'type': 'string', 'pattern': '^[A-Za-z0-9_-]{1,64}$'}}],
    'requestBody': {'required': True, 'content': {'application/json': {
        'schema': {'$ref': '#/components/schemas/MarketplaceCheckoutRequest'}}}},
    'responses': {
        code: {'description': description, 'content': {'application/json': {'schema': {
            'type': 'object', 'properties': {'success': {'type': 'boolean'},
                'data': {'$ref': '#/components/schemas/MarketplaceCheckoutResult'}},
        }}}}
        for code, description in {'200': 'Pedido ya creado', '201': 'Pedido creado'}.items()
    } | {code: {'description': description} for code, description in {
        '400': 'Contenido o clave inválidos', '401': 'Cliente activo requerido',
        '404': 'Tienda o dirección no encontrada', '409': 'Cotización cambió, venció o tienda cerrada',
        '422': 'Ubicación no disponible', '503': 'Proveedor de rutas no disponible',
    }.items()},
}}

# VLZ-52: extensión compatible de la lista de direcciones existente.
CHECKOUT_SCHEMAS['MarketplaceAddressInput'] = {
    'type': 'object', 'required': ['label', 'address', 'lat', 'lng'],
    'properties': {
        'label': {'type': 'string', 'minLength': 1, 'maxLength': 80},
        'address': {'type': 'string', 'minLength': 1},
        'instructions': {'type': 'string', 'nullable': True},
        'lat': {'type': 'number', 'minimum': -90, 'maximum': 90},
        'lng': {'type': 'number', 'minimum': -180, 'maximum': 180},
    },
    'description': 'Ubicación explícita del pin; cliente y zona se resuelven en servidor.',
}
CHECKOUT_SCHEMAS['MarketplaceAddress'] = {
    'type': 'object', 'properties': {
        **CHECKOUT_SCHEMAS['MarketplaceAddressInput']['properties'],
        'id': {'type': 'integer'}, 'is_default': {'type': 'boolean'},
        'has_coordinates': {'type': 'boolean'},
        'lat': {'type': 'number', 'nullable': True},
        'lng': {'type': 'number', 'nullable': True},
    },
}


def _address_operation(editing):
    schema = CHECKOUT_SCHEMAS['MarketplaceAddressInput']
    if editing:
        schema = {**schema, 'required': [], 'minProperties': 1,
                  'description': 'Cambios parciales; lat y lng deben enviarse juntos.'}
    return {
        'operationId': 'editMarketplaceAddress' if editing else 'createMarketplaceAddress',
        'summary': 'Editar dirección propia' if editing else 'Guardar dirección propia',
        'security': [{'BearerAuth': []}],
        'requestBody': {'required': True, 'content': {'application/json': {'schema': schema}}},
        'responses': {
            '200' if editing else '201': {
                'description': 'Dirección guardada', 'content': {'application/json': {'schema': {
                    'type': 'object', 'properties': {'success': {'type': 'boolean'},
                        'data': {'$ref': '#/components/schemas/MarketplaceAddress'}},
                }}}},
            '400': {'description': 'Dirección o pin inválidos (`INVALID_ADDRESS`)'},
            '401': {'description': 'Cliente activo requerido (`CUSTOMER_AUTH_REQUIRED`)'},
            **({'404': {'description': 'Dirección ajena o inexistente (`ADDRESS_NOT_FOUND`)'}} if editing else {}),
        },
    }


CHECKOUT_PATHS['/cart/addresses'] = {
    'get': {'operationId': 'listMarketplaceAddresses', 'summary': 'Listar direcciones propias',
        'security': [{'BearerAuth': []}], 'responses': {
            '200': {'description': 'Direcciones propias', 'content': {'application/json': {'schema': {
                'type': 'object', 'properties': {'success': {'type': 'boolean'}, 'data': {
                    'type': 'array', 'items': {'$ref': '#/components/schemas/MarketplaceAddress'}}},
            }}}}, '401': {'description': 'Cliente activo requerido'},
        }},
    'post': _address_operation(False),
}
CHECKOUT_PATHS['/cart/addresses/{address_id}'] = {
    'parameters': [{'name': 'address_id', 'in': 'path', 'required': True,
                    'schema': {'type': 'integer', 'minimum': 1}}],
    'patch': _address_operation(True),
}
