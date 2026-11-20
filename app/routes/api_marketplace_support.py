"""Contrato v1 para registrar y consultar casos de ayuda vinculados a un pedido."""

from flask import Blueprint, jsonify, request

from app.services.marketplace_support_service import (
    DESCRIPTION_LIMIT,
    IDEMPOTENCY_KEY_PATTERN,
    REASON_LIMIT,
    SupportKeyConflict,
    SupportOrderNotFound,
    list_cases,
    register_case,
)
from app.utils.jwt_auth import get_current_customer_jwt

support_bp = Blueprint('support', __name__)


def _serialize(case):
    return {
        'id': case.id,
        'order_id': case.original_order_id,
        'reason': case.reason,
        'description': case.description,
        'status': case.status,
        'created_at': case.created_at.isoformat(),
    }


@support_bp.route('/orders/<int:order_id>/support-requests', methods=['GET', 'POST'])
def order_support_requests(order_id):
    customer = get_current_customer_jwt()
    if customer is None or not customer.is_active:
        return jsonify({'success': False, 'error': 'Se requiere una cuenta de cliente activa'}), 401

    try:
        if request.method != 'POST':
            cases = list_cases(customer.id, order_id)
            return jsonify({'success': True, 'data': [_serialize(case) for case in cases]})

        case, created = register_case(
            customer.id, order_id, request.headers.get('Idempotency-Key', ''), request.get_json(silent=True),
        )
        return jsonify({'success': True, 'data': _serialize(case)}), 201 if created else 200
    except SupportOrderNotFound:
        return jsonify({'success': False, 'error': 'Pedido no encontrado'}), 404
    except SupportKeyConflict:
        return jsonify({'success': False, 'error': 'La clave ya se usó para un caso distinto'}), 409
    except ValueError as exc:
        return jsonify({'success': False, 'error': str(exc)}), 400


def _success_response(description, data_schema):
    return {
        'description': description,
        'content': {'application/json': {'schema': {
            'type': 'object',
            'required': ['success', 'data'],
            'properties': {'success': {'type': 'boolean'}, 'data': data_schema},
        }}},
    }


_case_schema = {'$ref': '#/components/schemas/MarketplaceSupportRequest'}
_input_properties = {
    'reason': {'type': 'string', 'minLength': 1, 'maxLength': REASON_LIMIT},
    'description': {'type': 'string', 'minLength': 1, 'maxLength': DESCRIPTION_LIMIT},
}
_common_errors = {
    '401': {'description': 'Se requiere una cuenta de cliente activa'},
    '404': {'description': 'Pedido marketplace propio no encontrado'},
}

SUPPORT_PATHS = {
    '/orders/{order_id}/support-requests': {
        'parameters': [{'name': 'order_id', 'in': 'path', 'required': True, 'schema': {'type': 'integer'}}],
        'get': {
            'operationId': 'listMarketplaceOrderSupportRequests',
            'summary': 'Consultar casos propios del pedido',
            'security': [{'BearerAuth': []}],
            'responses': {
                '200': _success_response('Casos propios', {'type': 'array', 'items': _case_schema}),
                **_common_errors,
            },
        },
        'post': {
            'operationId': 'createMarketplaceOrderSupportRequest',
            'summary': 'Registrar un caso para un pedido propio',
            'security': [{'BearerAuth': []}],
            'parameters': [{
                'name': 'Idempotency-Key', 'in': 'header', 'required': True,
                'schema': {'type': 'string', 'pattern': IDEMPOTENCY_KEY_PATTERN},
            }],
            'requestBody': {'required': True, 'content': {'application/json': {'schema': {
                'type': 'object', 'required': ['reason', 'description'],
                'additionalProperties': False, 'properties': _input_properties,
            }}}},
            'responses': {
                '200': _success_response('Caso ya registrado con la misma clave y contenido', _case_schema),
                '201': _success_response('Caso registrado', _case_schema),
                '400': {'description': 'Contenido o clave de idempotencia inválidos'},
                '409': {'description': 'Clave de idempotencia reutilizada con otro contenido'},
                **_common_errors,
            },
        },
    },
}
SUPPORT_SCHEMAS = {
    'MarketplaceSupportRequest': {
        'type': 'object',
        'required': ['id', 'order_id', 'reason', 'description', 'status', 'created_at'],
        'properties': {
            'id': {'type': 'integer'},
            'order_id': {'type': 'integer'},
            **_input_properties,
            'status': {'type': 'string'},
            'created_at': {'type': 'string', 'format': 'date-time'},
        },
    },
}
