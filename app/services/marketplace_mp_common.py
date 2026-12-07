"""Guardas y cifrado con contexto para los servicios Connect."""
import base64
import hashlib
import json
import re
from datetime import datetime, timezone

from cryptography.fernet import Fernet, InvalidToken
from flask import current_app

from app.models import Restaurant, User, db
from app.models.mp_connect import MPConnectionEvent
from app.services.marketplace_mp_client import MPConnectError


def now():
    return datetime.now(timezone.utc)


def digest(value):
    if not isinstance(value, str) or not re.fullmatch(r'[A-Za-z0-9_-]{43,128}', value):
        raise ValueError('Intento OAuth inválido o vencido')
    return hashlib.sha256(value.encode()).hexdigest()


def cipher():
    key = current_app.config.get('MP_CONNECT_ENCRYPTION_KEY')
    if not isinstance(key, str) or len(key) < 32:
        raise MPConnectError('El almacenamiento privado Connect no está configurado')
    return Fernet(base64.urlsafe_b64encode(hashlib.sha256(key.encode()).digest()))


def seal(value, context):
    return cipher().encrypt(json.dumps({'context': context, 'value': value}).encode())


def context(store_id, identifier, purpose):
    return f'mp-connect:{store_id}:{identifier}:{purpose}'


def unseal(value, context):
    try:
        record = json.loads(cipher().decrypt(value))
        if record['context'] != context or not isinstance(record['value'], str):
            raise ValueError
        return record['value']
    except (InvalidToken, ValueError, KeyError, TypeError):
        raise MPConnectError('No se pudo verificar la credencial privada') from None


def enabled():
    if current_app.config.get('MP_CONNECT_REQUESTS_ENABLED') is not True:
        raise MPConnectError('Mercado Pago Connect no está habilitado')
    cipher()


def owner(actor_id, store_id=None):
    if type(actor_id) is not int or actor_id <= 0:
        raise ValueError('Se requiere propietario activo del comercio')
    actor = db.session.get(User, actor_id, populate_existing=True)
    if (actor is None or not actor.is_active or actor.role != 'owner' or actor.restaurant_id is None
            or (store_id is not None and actor.restaurant_id != store_id)):
        raise ValueError('Se requiere propietario activo del comercio')
    return actor


def lock_store(store_id):
    store = Restaurant.query.filter_by(id=store_id).with_for_update().populate_existing().first()
    if store is None:
        raise ValueError('Comercio no disponible')
    return store


def approved(store):
    if not store.marketplace_enabled or store.marketplace_status != 'approved':
        raise ValueError('El comercio debe estar aprobado antes de conectar cobros')


def audit(store_id, actor_id, kind, attempt_id=None):
    db.session.add(MPConnectionEvent(restaurant_id=store_id, actor_id=actor_id,
                                    kind=kind, attempt_id=attempt_id, created_at=now()))


def clean_session():
    if db.session.new or db.session.dirty or db.session.deleted:
        raise ValueError('La operación requiere una sesión sin escrituras pendientes')
