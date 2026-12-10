"""Intentos OAuth persistidos; claim confirmado antes del único POST externo."""
import hmac
import secrets
import uuid
from datetime import timedelta
from functools import wraps
from urllib.parse import urlsplit

from flask import current_app

from app.models import db
from app.models.mp_connect import MPConnection, MPCredential, MPOAuthAttempt
from app.services import marketplace_mp_common as common
from app.services.marketplace_mp_client import (
    MPConnectClient,
    MPConnectError,
    persisted_scopes,
    pkce_pair,
)

CALLBACK = '/api/v1/marketplace/merchant/mp/callback'
BROWSER = '/api/v1/marketplace/merchant/mp/browser'


def operation(fn):
    @wraps(fn)
    def wrapped(*args, **kwargs):
        common.clean_session()
        if db.engine.dialect.name != 'postgresql':
            raise MPConnectError('Connect requiere transacciones PostgreSQL')
        try:
            return fn(*args, **kwargs)
        except Exception:
            db.session.rollback()
            raise
    return wrapped


def connection(store_id):
    row = db.session.get(MPConnection, store_id, populate_existing=True)
    if row is None:
        row = MPConnection(restaurant_id=store_id, generation=0, status='disconnected', updated_at=common.now())
        db.session.add(row)
        db.session.flush()
    return row


def cancel_attempts(store_id, status):
    for attempt in MPOAuthAttempt.query.filter(MPOAuthAttempt.restaurant_id == store_id,
                                               MPOAuthAttempt.status.in_(['pending', 'processing'])).all():
        attempt.status = status
        attempt.state_ciphertext = attempt.verifier_ciphertext = None


@operation
def begin(actor_id):
    common.enabled()
    actor = common.owner(actor_id)
    store = common.lock_store(actor.restaurant_id)
    common.approved(store)
    verifier, challenge = pkce_pair()
    state, ticket = secrets.token_urlsafe(32), secrets.token_urlsafe(32)
    # Comprobar configuración antes de crear un intento o invalidar el anterior.
    MPConnectClient().authorization_url(state, challenge)
    redirect = urlsplit(current_app.config['MP_CONNECT_REDIRECT_URI'])
    if redirect.path != CALLBACK:
        raise MPConnectError('Configura la ruta fija de retorno Connect')
    row = connection(store.id)
    row.generation += 1
    row.updated_at = common.now()
    cancel_attempts(store.id, 'superseded')
    identifier = uuid.uuid4().hex
    attempt = MPOAuthAttempt(id=identifier, restaurant_id=store.id, actor_id=actor.id,
                             generation=row.generation, state_hash=common.digest(state),
                             ticket_hash=common.digest(ticket), status='pending', created_at=common.now(),
                             expires_at=common.now()+timedelta(minutes=10),
                             state_ciphertext=common.seal(state, common.context(store.id, identifier, 'state')),
                             verifier_ciphertext=common.seal(verifier, common.context(store.id, identifier, 'verifier')))
    db.session.add(attempt)
    db.session.flush()
    common.audit(store.id, actor.id, 'started', identifier)
    db.session.commit()
    return {'browser_url': f'{redirect.scheme}://{redirect.netloc}{BROWSER}?ticket={ticket}',
            'expires_at': attempt.expires_at.isoformat()}


def pending(value, field):
    attempt = MPOAuthAttempt.query.filter_by(**{field: common.digest(value)}).first()
    if attempt is None:
        raise ValueError('Intento OAuth inválido o vencido')
    common.lock_store(attempt.restaurant_id)
    attempt = db.session.get(MPOAuthAttempt, attempt.id, populate_existing=True)
    row = connection(attempt.restaurant_id)
    if attempt.status != 'pending' or attempt.expires_at <= common.now() or row.generation != attempt.generation:
        raise ValueError('Intento OAuth inválido, vencido o consumido')
    common.owner(attempt.actor_id, attempt.restaurant_id)
    return attempt


@operation
def bind_browser(ticket):
    common.enabled()
    attempt = pending(ticket, 'ticket_hash')
    if attempt.bound_at is not None:
        raise ValueError('El enlace de inicio ya fue utilizado')
    common.approved(common.lock_store(attempt.restaurant_id))
    state = common.unseal(attempt.state_ciphertext, common.context(attempt.restaurant_id, attempt.id, 'state'))
    verifier = common.unseal(attempt.verifier_ciphertext, common.context(attempt.restaurant_id, attempt.id, 'verifier'))
    # PKCE se genera siempre a partir del verifier persistido, nunca desde el móvil.
    import base64
    import hashlib
    challenge = base64.urlsafe_b64encode(hashlib.sha256(verifier.encode()).digest()).rstrip(b'=').decode()
    url = MPConnectClient().authorization_url(state, challenge)
    nonce = secrets.token_urlsafe(32)
    attempt.nonce_hash, attempt.bound_at = common.digest(nonce), common.now()
    common.audit(attempt.restaurant_id, attempt.actor_id, 'browser_bound', attempt.id)
    cookie = 'mp_oauth_' + attempt.id
    db.session.commit()
    return url, cookie, nonce


@operation
def finish(state, cookies, *, code=None, error=None):
    common.enabled()
    attempt = pending(state, 'state_hash')
    cookie = cookies.get('mp_oauth_'+attempt.id)
    if not attempt.nonce_hash or not hmac.compare_digest(attempt.nonce_hash, common.digest(cookie)):
        raise ValueError('El retorno no corresponde al navegador iniciador')
    common.approved(common.lock_store(attempt.restaurant_id))
    if (code is not None and error is not None) or (not code and not error):
        raise ValueError('Respuesta OAuth inválida')
    if code is not None and (not isinstance(code, str) or not 1 <= len(code) <= 4096
                             or any(ord(c) <= 32 or ord(c) >= 127 for c in code)):
        raise ValueError('Código de autorización inválido')
    verifier = common.unseal(attempt.verifier_ciphertext, common.context(attempt.restaurant_id, attempt.id, 'verifier'))
    identifier, store_id, actor_id, generation = attempt.id, attempt.restaurant_id, attempt.actor_id, attempt.generation
    attempt.consumed_at = common.now()
    attempt.state_ciphertext = attempt.verifier_ciphertext = None
    attempt.status = ('denied' if error == 'access_denied' else 'failed') if error else 'processing'
    common.audit(store_id, actor_id, attempt.status, identifier)
    db.session.commit()  # Ningún rollback posterior puede volver a gastar el código.
    if error:
        return {'status': attempt.status}
    try:
        tokens = MPConnectClient().exchange(code, verifier)
    except MPConnectError as exc:
        tokens, outcome = None, 'uncertain' if exc.uncertain else 'failed'
    else:
        outcome = 'connected'
    common.lock_store(store_id)
    attempt = db.session.get(MPOAuthAttempt, identifier, populate_existing=True)
    row = connection(store_id)
    if attempt.status != 'processing' or row.generation != generation:
        # Desconectar o iniciar otro intento invalida cualquier respuesta en vuelo.
        return {'status': attempt.status}
    try:
        common.owner(actor_id, store_id)
        common.approved(common.lock_store(store_id))
    except ValueError:
        tokens, outcome = None, 'cancelled'
    if tokens:
        credential_id = uuid.uuid4().hex
        credential = MPCredential(id=credential_id, restaurant_id=store_id, seller_id=tokens.seller_id,
                                  access_ciphertext=common.seal(tokens.access_token, common.context(store_id, credential_id, 'access')),
                                  refresh_ciphertext=common.seal(tokens.refresh_token, common.context(store_id, credential_id, 'refresh')),
                                  scopes=persisted_scopes(tokens.scopes), refresh_state='ready',
                                  created_at=common.now(), expires_at=common.now()+timedelta(seconds=tokens.expires_in))
        db.session.add(credential)
        db.session.flush()
        row.credential_id, row.status, row.updated_at = credential_id, 'connected', common.now()
    attempt.status = outcome
    common.audit(store_id, actor_id, outcome, identifier)
    db.session.commit()
    return {'status': outcome}
