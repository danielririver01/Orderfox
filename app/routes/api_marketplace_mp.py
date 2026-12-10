"""Conectar MP: sesión propietaria para inicio/estado; callback ligado al navegador."""
from functools import wraps
from urllib.parse import urlsplit

from flask import Blueprint, current_app, jsonify, redirect, request
from flask_jwt_extended import jwt_required
from sqlalchemy.exc import SQLAlchemyError

from app.models import db
from app.routes.marketplace_mp_contract import (
    AUTHORIZATION_SCHEMA,
    CONNECTION_SCHEMA,
    envelope,
)
from app.services import marketplace_mp_credentials as credentials
from app.services import marketplace_mp_flow as flow
from app.services.marketplace_mp_client import MPConnectError
from app.utils.jwt_auth import get_current_customer_jwt, get_current_user_jwt

mp_connect_bp = Blueprint('marketplace_mp_connect', __name__)


@mp_connect_bp.before_request
def private_telemetry():
    if current_app.config.get('SENTRY_DSN'):
        import sentry_sdk

        from app.services.marketplace_mp_privacy import scrub_event
        # Scope de la petición creado por la integración Flask, sin alterar el SaaS.
        sentry_sdk.get_isolation_scope().add_event_processor(scrub_event)


def safe(fn):
    @wraps(fn)
    def wrapped(*args, **kwargs):
        try:
            return fn(*args, **kwargs)
        except ValueError:
            db.session.rollback()
            return jsonify(success=False, error_code='MP_CONNECT_INVALID', message='Solicitud Connect inválida o vencida'), 400
        except (MPConnectError, SQLAlchemyError):
            db.session.rollback()
            return jsonify(success=False, error_code='MP_CONNECT_UNAVAILABLE', message='Connect no está disponible'), 503
    return wrapped


def owner_only(fn):
    @wraps(fn)
    @jwt_required()
    def wrapped(*args, **kwargs):
        actor = get_current_user_jwt()
        if actor is None or not actor.is_active or actor.role != 'owner' or actor.restaurant_id is None:
            return jsonify(success=False, message='Se requiere propietario activo'), 403
        return fn(actor.id, actor.restaurant_id, *args, **kwargs)
    return wrapped


def recovery_access(fn):
    @wraps(fn)
    @jwt_required()
    def wrapped(*args, **kwargs):
        actor = get_current_user_jwt()
        if actor is None or not actor.is_active or actor.role not in ('owner', 'operator'):
            return jsonify(success=False, error_code='MP_RECOVERY_FORBIDDEN'), 403
        try:
            return fn(actor.id, *args, **kwargs)
        except PermissionError:
            db.session.rollback()
            return jsonify(success=False, error_code='MP_RECOVERY_FORBIDDEN'), 403
    return wrapped


@mp_connect_bp.after_request
def private_response(response):
    response.headers['Cache-Control'] = 'no-store'
    response.headers['Referrer-Policy'] = 'no-referrer'
    response.headers['X-Content-Type-Options'] = 'nosniff'
    response.headers['X-Frame-Options'] = 'DENY'
    return response


@mp_connect_bp.post('/orders/<int:order_id>/payment-preference')
@safe
def create_payment_preference(order_id):
    from app.services.marketplace_mp_checkout import PreferenceConflict, begin

    customer = get_current_customer_jwt()
    if customer is None or not customer.is_active:
        return jsonify(success=False, error_code='CUSTOMER_AUTH_REQUIRED'), 401
    if request.get_json(silent=True) not in (None, {}):
        return jsonify(success=False, error_code='MP_PREFERENCE_INVALID'), 400
    try:
        data = begin(order_id, customer_id=customer.id, idempotency_key=request.headers.get('Idempotency-Key'))
    except PreferenceConflict:
        return jsonify(success=False, error_code='MP_PREFERENCE_CONFLICT'), 409
    return jsonify(success=True, data=data), 200 if data['status'] in ('ready', 'payment_recorded') else 202


@mp_connect_bp.get('/orders/<int:order_id>/payment-preference')
@safe
def payment_preference_status(order_id):
    from app.services.marketplace_mp_checkout import status

    customer = get_current_customer_jwt()
    if customer is None or not customer.is_active:
        return jsonify(success=False, error_code='CUSTOMER_AUTH_REQUIRED'), 401
    return jsonify(success=True, data=status(order_id, customer_id=customer.id))


@mp_connect_bp.get('/mp/preferences/recovery')
@recovery_access
@safe
def pending_preference_recoveries(actor_id):
    from app.services.marketplace_mp_recovery import pending

    return jsonify(success=True, data=pending(actor_id=actor_id))


@mp_connect_bp.get('/mp/preferences/revocations')
@recovery_access
@safe
def preference_revocations(actor_id):
    from app.services.marketplace_mp_revocation import pending

    return jsonify(success=True, data=pending(actor_id=actor_id, after=request.args.get('after')))


@mp_connect_bp.post('/mp/preferences/<attempt_id>/revoke')
@recovery_access
@safe
def revoke_preference(actor_id, attempt_id):
    from app.services.marketplace_mp_revocation import revoke

    if request.get_json(silent=True) not in (None, {}):
        return jsonify(success=False, error_code='MP_REVOCATION_INVALID'), 400
    data = revoke(attempt_id, actor_id=actor_id)
    return jsonify(success=True, data=data), 200 if data['status'] == 'confirmed' else 202


@mp_connect_bp.post('/mp/preferences/<attempt_id>/recover')
@recovery_access
@safe
def recover_payment_preference(actor_id, attempt_id):
    from app.services.marketplace_mp_recovery import recover

    if request.get_json(silent=True) not in (None, {}):
        return jsonify(success=False, error_code='MP_RECOVERY_INVALID'), 400
    return jsonify(success=True, data=recover(attempt_id, actor_id=actor_id))


@mp_connect_bp.post('/mp/payments/<binding_id>/notifications')
@safe
def payment_notification(binding_id):
    from app.services.marketplace_payment_notifications import receive
    from app.services.marketplace_webhook_signature import WebhookSignatureError

    values = request.args.getlist('data.id')
    if len(values) != 1:
        return jsonify(success=False, error_code='MP_NOTIFICATION_INVALID'), 400
    try:
        receive(binding_id, data_id=values[0], request_id=request.headers.get('X-Request-Id'),
                signature=request.headers.get('X-Signature'))
    except WebhookSignatureError:
        return jsonify(success=False, error_code='MP_NOTIFICATION_SIGNATURE'), 401
    return jsonify(success=True), 200


@mp_connect_bp.post('/merchant/mp/authorizations')
@owner_only
@safe
def begin(actor_id, store_id):
    return jsonify(success=True, data=flow.begin(actor_id)), 201


@mp_connect_bp.get('/merchant/mp')
@owner_only
@safe
def status(actor_id, store_id):
    return jsonify(success=True, data=credentials.public_status(store_id))


@mp_connect_bp.delete('/merchant/mp')
@owner_only
@safe
def disconnect(actor_id, store_id):
    return jsonify(success=True, data=credentials.disconnect(actor_id))


@mp_connect_bp.post('/merchant/mp/refresh')
@owner_only
@safe
def refresh(actor_id, store_id):
    return jsonify(success=True, data=credentials.refresh(actor_id))


@mp_connect_bp.get('/merchant/mp/browser')
@safe
def browser():
    if len(request.args.getlist('ticket')) != 1:
        raise ValueError('Ticket inválido')
    url, cookie, nonce = flow.bind_browser(request.args.get('ticket'))
    response = redirect(url, code=303)
    secure = urlsplit(current_app.config['MP_CONNECT_REDIRECT_URI']).scheme == 'https'
    response.set_cookie(cookie, nonce, max_age=600, secure=secure, httponly=True,
                        samesite='Lax', path=flow.CALLBACK)
    return response


@mp_connect_bp.get('/merchant/mp/callback')
@safe
def callback():
    if len(request.args.getlist('state')) != 1 or any(len(request.args.getlist(k)) > 1 for k in ('code', 'error')):
        raise ValueError('Parámetros OAuth inválidos')
    result = flow.finish(request.args.get('state'), request.cookies,
                         code=request.args.get('code'), error=request.args.get('error'))
    response = jsonify(success=True, data=result)
    for cookie in request.cookies:
        if cookie.startswith('mp_oauth_') and len(cookie) == 41:
            response.delete_cookie(cookie, path=flow.CALLBACK)
    return response


def _description(summary, *, public=False, data_schema=None, success='200'):
    result = {'summary': summary, 'security': [] if public else [{'BearerAuth': []}],
            'responses': {'200': {'description': 'Estado Connect sin credenciales'},
                          '400': {'description': 'Intento inválido, consumido o vencido'},
                          '401': {'description': 'JWT requerido'}, '403': {'description': 'Propietario no autorizado'},
                          '503': {'description': 'Connect no configurado o no disponible'}}}
    if data_schema is not None:
        result['responses'].pop('200', None)
        result['responses'][success] = {'description': 'Respuesta Connect sin credenciales',
            'content': {'application/json': {'schema': envelope(data_schema)}}}
    return result


MP_PATHS = {
    '/mp/preferences/revocations': {'get': _description('Consultar cierres solicitados sin enlaces ni credenciales')},
    '/mp/preferences/{attempt_id}/revoke': {'post': {**_description('Reintentar cierre solicitado al desconectar'),
        'parameters': [{'name': 'attempt_id', 'in': 'path', 'required': True,
                        'schema': {'type': 'string', 'pattern': '^[0-9a-f]{32}$'}}]}},
    '/mp/preferences/recovery': {'get': _description('Intentos inciertos del comercio propio o del operador')},
    '/mp/preferences/{attempt_id}/recover': {'post': {
        **_description('Recuperar consultando MP; nunca repite POST de creación'),
        'parameters': [{'name': 'attempt_id', 'in': 'path', 'required': True,
                        'schema': {'type': 'string', 'pattern': '^[0-9a-f]{32}$'}}],
        'responses': {'200': {'description': 'Resultado auditado de consulta'},
                      '400': {'description': 'Referencia inválida'}, '401': {'description': 'JWT requerido'},
                      '403': {'description': 'Sin permiso sobre el comercio'},
                      '503': {'description': 'Consulta no disponible; no se repitió el POST'}},
    }},
    '/orders/{order_id}/payment-preference': {
        'post': {**_description('Crear preferencia sandbox para el pedido propio'),
                 'parameters': [{'name': 'order_id', 'in': 'path', 'required': True, 'schema': {'type': 'integer'}},
                                {'name': 'Idempotency-Key', 'in': 'header', 'required': True,
                                 'schema': {'type': 'string', 'minLength': 16, 'maxLength': 128}}],
                 'responses': {'200': {'description': 'Enlace sandbox listo o pago ya registrado'},
                               '202': {'description': 'Intento persistido: procesando, incierto, fallido o bloqueado'},
                               '400': {'description': 'Entrada o pedido inválido'},
                               '401': {'description': 'Cliente activo requerido'},
                               '409': {'description': 'Conflicto de idempotencia o conexión'},
                               '503': {'description': 'Configuración o conexión no disponibles'}}},
        'get': {**_description('Consultar estado propio sin confiar en el retorno del navegador'),
                'parameters': [{'name': 'order_id', 'in': 'path', 'required': True, 'schema': {'type': 'integer'}}]},
    },
    '/mp/payments/{binding_id}/notifications': {'post': {
        **_description('Notificación firmada; consulta oficial del pago sandbox', public=True),
        'parameters': [{'name': 'binding_id', 'in': 'path', 'required': True,
                        'schema': {'type': 'string', 'pattern': '^[0-9a-f]{32}$'}},
                       {'name': 'data.id', 'in': 'query', 'required': True,
                        'schema': {'type': 'string', 'pattern': '^[1-9][0-9]{0,79}$'}},
                       {'name': 'X-Signature', 'in': 'header', 'required': True,
                        'schema': {'type': 'string'}},
                       {'name': 'X-Request-Id', 'in': 'header', 'required': True,
                        'schema': {'type': 'string'}}],
        'responses': {'200': {'description': 'Observación procesada o repetida'},
                      '400': {'description': 'Referencia o consulta inválida'},
                      '401': {'description': 'Firma no verificable'},
                      '503': {'description': 'Reintentar; proveedor o conciliación pendientes'}},
    }},
    '/merchant/mp': {'get': _description('Estado de conexión sandbox', data_schema=CONNECTION_SCHEMA),
                     'delete': _description('Desconectar nuevos cobros, conservando historial', data_schema=CONNECTION_SCHEMA)},
    '/merchant/mp/authorizations': {'post': _description('Crear intento OAuth de un solo uso', data_schema=AUTHORIZATION_SCHEMA, success='201')},
    '/merchant/mp/refresh': {'post': _description('Renovar credenciales cifradas en servidor', data_schema=CONNECTION_SCHEMA)},
    '/merchant/mp/browser': {'get': _description('Handoff de un solo uso al navegador', public=True)},
    '/merchant/mp/callback': {'get': _description('Retorno OAuth vinculado a state y cookie del navegador', public=True)},
}
