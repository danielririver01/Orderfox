"""Credenciales cifradas: nuevos cobros, historial y renovación serializada."""
from datetime import timedelta

from flask import current_app

from app.models import db
from app.models.mp_connect import MPConnection, MPCredential
from app.services import marketplace_mp_common as common
from app.services.marketplace_mp_client import (
    MPConnectClient,
    MPConnectError,
    OAuthTokens,
    persisted_scopes,
)
from app.services.marketplace_mp_flow import cancel_attempts, connection, operation


def public_status(store_id):
    row = db.session.get(MPConnection, store_id, populate_existing=True)
    credential = db.session.get(MPCredential, row.credential_id, populate_existing=True) if row and row.credential_id else None
    connected = bool(row and row.status == 'connected')
    usable = bool(connected and credential and credential.restaurant_id == store_id
                 and credential.refresh_state == 'ready' and credential.expires_at > common.now())
    return {'status': ('reconnect_required' if connected and not usable else row.status) if row else 'disconnected',
            'connected': connected, 'ready_for_sandbox_payments': usable and current_app.config.get('MP_CONNECT_REQUESTS_ENABLED') is True,
            'environment': 'sandbox', 'expires_at': credential.expires_at.isoformat() if credential and connected else None}


@operation
def disconnect(actor_id):
    from app.services.marketplace_mp_revocation import enqueue_store, process_store

    actor = common.owner(actor_id)
    store_id = actor.restaurant_id
    common.lock_store(store_id)
    row = connection(store_id)
    row.generation += 1
    row.status, row.updated_at = 'disconnected', common.now()
    cancel_attempts(actor.restaurant_id, 'cancelled')
    common.audit(actor.restaurant_id, actor_id, 'disconnected')
    enqueue_store(store_id, actor_id)
    # No borrar/revocar credenciales históricas: los pagos previos siguen referenciándolas.
    db.session.commit()
    process_store(store_id)
    return public_status(store_id)


def _read(credential):
    if (credential is None or credential.refresh_state != 'ready'
            or credential.expires_at <= common.now()):
        raise MPConnectError('La credencial requiere reconexión o recuperación')
    return OAuthTokens(common.unseal(credential.access_ciphertext, common.context(credential.restaurant_id, credential.id, 'access')),
                       common.unseal(credential.refresh_ciphertext, common.context(credential.restaurant_id, credential.id, 'refresh')),
                       credential.seller_id, int((credential.expires_at-common.now()).total_seconds()),
                       frozenset(credential.scopes.split()))


def for_new_payment(store_id):
    """Solo uso servidor; el futuro creador de pagos debe llamarlo bajo su propia guarda."""
    common.enabled()
    common.approved(common.lock_store(store_id))
    row = db.session.get(MPConnection, store_id, populate_existing=True)
    if row is None or row.status != 'connected' or not row.credential_id:
        raise MPConnectError('Conecta Mercado Pago antes de cobrar en línea')
    credential = db.session.get(MPCredential, row.credential_id, populate_existing=True)
    if credential is None or credential.restaurant_id != store_id:
        raise MPConnectError('La credencial no pertenece al comercio')
    return _read(credential)


def for_existing_payment(credential_id, store_id):
    """IDs SOLO del pago persistido/autorizado, nunca del request. No es endpoint."""
    common.enabled()
    credential = db.session.get(MPCredential, credential_id, populate_existing=True)
    if credential is None or credential.restaurant_id != store_id:
        raise MPConnectError('La credencial no corresponde al pago previo')
    return _read(credential)


@operation
def refresh(actor_id):
    common.enabled()
    actor = common.owner(actor_id)
    common.approved(common.lock_store(actor.restaurant_id))
    row = connection(actor.restaurant_id)
    if row.status != 'connected' or not row.credential_id:
        raise MPConnectError('Conecta Mercado Pago antes de renovar')
    return _rotate(row.credential_id, actor.restaurant_id, actor_id)


@operation
def refresh_existing_payment(credential_id, store_id, *, actor_id):
    """Uso interno con IDs del pago autorizado. Sin endpoint ni reactivación.

    El futuro servicio de reembolso debe autorizar el pago antes de invocarlo.
    Un propietario activo puede renovar la cuenta histórica aun desconectada.
    """
    common.enabled()
    common.owner(actor_id, store_id)
    common.lock_store(store_id)
    return _rotate(credential_id, store_id, actor_id)


def _rotate(identifier, store_id, actor_id):
    credential = db.session.get(MPCredential, identifier, populate_existing=True)
    if credential is None or credential.restaurant_id != store_id or credential.refresh_state != 'ready':
        raise MPConnectError('La renovación está en curso o necesita recuperación')
    refresh_token = common.unseal(credential.refresh_ciphertext, common.context(credential.restaurant_id, credential.id, 'refresh'))
    seller_id = credential.seller_id
    credential.refresh_state = 'processing'
    common.audit(store_id, actor_id, 'refreshing')
    db.session.commit()
    try:
        tokens = MPConnectClient().refresh(refresh_token, expected_seller_id=seller_id)
    except MPConnectError:
        common.lock_store(store_id)
        credential = db.session.get(MPCredential, identifier, populate_existing=True)
        credential.refresh_state = 'uncertain'
        common.audit(store_id, actor_id, 'refresh_uncertain')
    else:
        common.lock_store(store_id)
        credential = db.session.get(MPCredential, identifier, populate_existing=True)
        credential.access_ciphertext = common.seal(tokens.access_token, common.context(store_id, identifier, 'access'))
        credential.refresh_ciphertext = common.seal(tokens.refresh_token, common.context(store_id, identifier, 'refresh'))
        credential.expires_at = common.now()+timedelta(seconds=tokens.expires_in)
        credential.scopes, credential.refresh_state = persisted_scopes(tokens.scopes), 'ready'
        common.audit(store_id, actor_id, 'refreshed')
    # Actualizar el historial no vuelve a conectar una cuenta desconectada en vuelo.
    db.session.commit()
    return public_status(store_id)
