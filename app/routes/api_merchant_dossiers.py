"""API privada de expedientes. La validación del piloto es manual."""
import json
from functools import wraps

from flask import Blueprint, jsonify, make_response, request
from flask_jwt_extended import jwt_required

from app.models import db
from app.models.merchant_dossier import MerchantDossier
from app.services import merchant_dossier_service as service
from app.utils.jwt_auth import get_current_user_jwt

dossiers_bp = Blueprint('merchant_dossiers', __name__)


def _operation(summary, *, upload=False, body=False, binary=False):
    operation = {
        'summary': summary, 'security': [{'BearerAuth': []}],
        'responses': {
            '200': {'description': 'Operación realizada'},
            '400': {'description': 'Datos inválidos o expediente no disponible'},
            '401': {'description': 'JWT requerido'},
            '403': {'description': 'Rol no autorizado'},
        },
    }
    if upload:
        operation['requestBody'] = {'required': True, 'content': {'multipart/form-data': {'schema': {
            'type': 'object', 'required': ['legal_name', 'document_id', 'device', *service.KINDS],
            'properties': {
                **{key: {'type': 'string'} for key in ('legal_name', 'document_id', 'device')},
                **{key: {'type': 'string', 'format': 'binary'} for key in service.KINDS},
            },
        }}}}
        operation['responses']['201'] = {'description': 'Borrador privado creado'}
    if body:
        operation['requestBody'] = {'required': True, 'content': {'application/json': {
            'schema': {'type': 'object'},
        }}}
    if binary:
        operation['responses']['200']['content'] = {'application/pdf': {
            'schema': {'type': 'string', 'format': 'binary'},
        }}
    return operation


DOSSIER_PATHS = {
    '/merchant/contract': {'get': _operation('Contrato definitivo vigente')},
    '/merchant/dossiers': {
        'get': _operation('Expedientes propios'),
        'post': _operation('Crear expediente privado con documentos de hasta 3 MB', upload=True),
    },
    '/merchant/dossiers/{dossier_id}/otp': {'post': _operation('Enviar OTP al correo de la cuenta')},
    '/merchant/dossiers/{dossier_id}/accept': {'post': _operation('Aceptar con accepted=true, code y contract_hash', body=True)},
    '/merchant/dossiers/{dossier_id}/receipt': {'get': _operation('Constancia PDF del acuerdo aceptado', binary=True)},
    '/operator/dossiers': {'get': _operation('Expedientes pendientes, hasta 100 por consulta')},
    '/operator/dossiers/{dossier_id}/review': {'post': _operation('Registrar checks y reason de la revisión manual', body=True)},
    '/operator/dossiers/{dossier_id}/documents/{kind}': {'get': _operation('Descargar documento privado')},
}
for _path, _item in DOSSIER_PATHS.items():
    if '{dossier_id}' in _path:
        _item['parameters'] = [{
            'name': 'dossier_id', 'in': 'path', 'required': True, 'schema': {'type': 'integer'},
        }]
    if '{kind}' in _path:
        _item['parameters'].append({
            'name': 'kind', 'in': 'path', 'required': True,
            'schema': {'type': 'string', 'enum': list(service.KINDS)},
        })


def endpoint(role):
    def decorate(fn):
        @wraps(fn)
        @jwt_required()
        def wrapped(*args, **kwargs):
            actor = get_current_user_jwt()
            if actor is None or actor.role != role:
                return jsonify(success=False, message='Acceso no autorizado'), 403
            try:
                return fn(actor, *args, **kwargs)
            except ValueError as exc:
                db.session.rollback()
                return jsonify(success=False, message=str(exc)), 400
        return wrapped
    return decorate


def _summary(row):
    return {
        'id': row.id, 'status': row.status, 'reason': row.reason,
        'accepted_at': row.accepted_at.isoformat() if row.accepted_at else None,
        'reviewed_at': row.reviewed_at.isoformat() if row.reviewed_at else None,
        'evidence': json.loads(row.snapshot),
        'checks': json.loads(row.checks) if row.checks else None,
    }


@dossiers_bp.after_request
def private_response(response):
    response.headers['Cache-Control'] = 'no-store'
    response.headers['X-Content-Type-Options'] = 'nosniff'
    return response


@dossiers_bp.get('/merchant/contract')
@endpoint('owner')
def contract(actor):
    return jsonify(success=True, data=service.contract())


@dossiers_bp.post('/merchant/dossiers')
@endpoint('owner')
def create(actor):
    if any(len(request.files.getlist(key)) != 1 for key in request.files):
        raise ValueError('Cada tipo de documento debe enviarse una sola vez')
    row = service.create(actor, request.form, request.files)
    return jsonify(success=True, data=_summary(row)), 201


@dossiers_bp.get('/merchant/dossiers')
@endpoint('owner')
def list_own(actor):
    rows = MerchantDossier.query.filter_by(owner_id=actor.id).order_by(MerchantDossier.id.desc()).all()
    return jsonify(success=True, data=[_summary(row) for row in rows])


@dossiers_bp.post('/merchant/dossiers/<int:dossier_id>/otp')
@endpoint('owner')
def code(actor, dossier_id):
    service.send_code(actor, dossier_id)
    return jsonify(success=True, data={'sent': True})


@dossiers_bp.post('/merchant/dossiers/<int:dossier_id>/accept')
@endpoint('owner')
def accept(actor, dossier_id):
    body = request.get_json(silent=True)
    if not isinstance(body, dict) or body.get('accepted') is not True:
        raise ValueError('Confirma expresamente la aceptación del contrato')
    row = service.accept(actor, dossier_id, str(body.get('code', '')), body.get('contract_hash'))
    return jsonify(success=True, data=_summary(row))


@dossiers_bp.get('/operator/dossiers')
@endpoint('operator')
def queue(actor):
    rows = MerchantDossier.query.filter_by(status='pending').order_by(MerchantDossier.id).limit(100).all()
    return jsonify(success=True, data=[_summary(row) for row in rows])


@dossiers_bp.get('/merchant/dossiers/<int:dossier_id>/receipt')
@endpoint('owner')
def receipt(actor, dossier_id):
    from app.services.merchant_dossier_receipt import render_receipt

    row = service.owner_dossier(actor, dossier_id)
    if row is None:
        return jsonify(success=False, message='Expediente no encontrado'), 404
    response = make_response(render_receipt(row))
    response.mimetype = 'application/pdf'
    response.headers['Content-Disposition'] = f'attachment; filename="velzia-{row.id}.pdf"'
    return response


@dossiers_bp.post('/operator/dossiers/<int:dossier_id>/review')
@endpoint('operator')
def review(actor, dossier_id):
    body = request.get_json(silent=True)
    if not isinstance(body, dict):
        return jsonify(success=False, message='Se requiere una decisión JSON'), 400
    row = service.review(actor, dossier_id, body.get('checks'), body.get('reason'))
    return jsonify(success=True, data=_summary(row))


@dossiers_bp.get('/operator/dossiers/<int:dossier_id>/documents/<kind>')
@endpoint('operator')
def document(actor, dossier_id, kind):
    row = db.session.get(MerchantDossier, dossier_id)
    if row is None:
        return jsonify(success=False, message='Expediente no encontrado'), 404
    raw, mime = service.document_bytes(row, kind)
    response = make_response(raw)
    response.headers['Content-Type'] = mime
    response.headers['Content-Disposition'] = 'attachment'
    return response
