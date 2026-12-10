"""Desconectar impide reutilizar enlaces y solicita su cierre remoto durable."""

import re
import uuid
from datetime import timedelta

from sqlalchemy import select

from app.models import db
from app.models.mp_payment_binding import MPPaymentBinding
from app.models.mp_preference import MPPreferenceAttempt
from app.models.mp_preference_revocation import (
    MPPreferenceRevocation,
    MPPreferenceRevocationEvent,
)
from app.services import marketplace_mp_common as common
from app.services import marketplace_mp_credentials as credentials
from app.services.marketplace_mp_client import MPConnectError
from app.services.marketplace_mp_flow import operation
from app.services.marketplace_mp_preference_state import known_preference_ids
from app.services.marketplace_mp_recovery import _actor, _context
from app.services.marketplace_mp_revocation_client import expire


def enqueue_store(store_id, actor_id):
    """Dentro del lock del comercio y la transacción de desconexión, sin red."""
    rows = db.session.scalars(
        select(MPPreferenceAttempt)
        .join(MPPaymentBinding, MPPaymentBinding.id == MPPreferenceAttempt.binding_id)
        .where(MPPaymentBinding.restaurant_id == store_id)
    ).all()
    for row in rows:
        if db.session.get(MPPreferenceRevocation, row.id) is None:
            db.session.add(
                MPPreferenceRevocation(
                    attempt_id=row.id, actor_id=actor_id, created_at=common.now()
                )
            )


_ids = known_preference_ids


def _confirmed(identifier):
    return set(
        db.session.scalars(
            select(MPPreferenceRevocationEvent.provider_preference_id).where(
                MPPreferenceRevocationEvent.attempt_id == identifier,
                MPPreferenceRevocationEvent.outcome == "confirmed",
            )
        ).all()
    )


def _result(row, job):
    ids = _ids(row)
    # Sin ID no hay evidencia de ausencia remota, ni siquiera ante POST fallido.
    status = "confirmed" if ids and ids <= _confirmed(row.id) else "pending"
    if job.claim_id and job.claimed_at > common.now() - timedelta(minutes=2):
        status = "processing"
    return {"attempt_id": row.id, "status": status, "environment": "sandbox"}


@operation
def process(identifier, *, scheduled=False, deadline=None):
    """Uso interno: solo trabaja sobre intención autorizada YA persistida.

    No recibe IDs de proveedor/credenciales del request ni crea preferencias.
    Un lease durable evita dos workers; al expirar se consulta GET antes del PUT.
    """
    job = db.session.scalar(
        select(MPPreferenceRevocation)
        .where(MPPreferenceRevocation.attempt_id == identifier)
        .with_for_update(skip_locked=scheduled)
        .execution_options(populate_existing=True)
    )
    if job is None:
        db.session.rollback()
        return None
    row = db.session.get(MPPreferenceAttempt, identifier, populate_existing=True)
    if scheduled and job.next_attempt_at and job.next_attempt_at > common.now():
        db.session.rollback()
        return None
    result = _result(row, job)
    if result["status"] in ("confirmed", "processing"):
        if scheduled and result["status"] == "confirmed":
            job.next_attempt_at = common.now() + timedelta(days=1)
            db.session.commit()
        else:
            db.session.rollback()
        return result
    tried = dict(
        db.session.execute(
            select(
                MPPreferenceRevocationEvent.provider_preference_id,
                MPPreferenceRevocationEvent.id,
            )
            .where(MPPreferenceRevocationEvent.attempt_id == identifier)
            .order_by(MPPreferenceRevocationEvent.id)
        ).all()
    )
    # Un candidato inválido no debe impedir cerrar otros candidatos propios.
    ids = sorted(
        _ids(row) - _confirmed(identifier),
        key=lambda value: (tried.get(value, 0), value),
    )
    if not ids:
        if scheduled:
            job.next_attempt_at = common.now() + timedelta(minutes=15)
            db.session.commit()
        else:
            db.session.rollback()
        return result
    claim = uuid.uuid4().hex
    job.claim_id, job.claimed_at = claim, common.now()
    job.next_attempt_at = job.claimed_at + timedelta(minutes=2)
    binding = db.session.get(MPPaymentBinding, row.binding_id)
    credential_id, store_id, payload = (
        binding.credential_id,
        binding.restaurant_id,
        row.request_payload,
    )
    from app.services.marketplace_mp_preference_state import payload_digest

    if payload_digest(payload) != row.request_sha256:
        raise MPConnectError("Snapshot original no verificable")
    db.session.commit()  # Intención y claim visibles antes de cualquier solicitud.
    # Una llamada acotada por ejecución evita multiplicar el plazo HTTP.
    identifier_remote = ids[0]
    try:
        tokens = credentials.for_existing_payment(credential_id, store_id)
        db.session.rollback()
        if deadline is None:
            expire(identifier_remote, payload, tokens)
        else:
            expire(identifier_remote, payload, tokens, deadline=deadline)
        outcome = "confirmed"
    except MPConnectError:
        outcome = "unavailable"
    except ValueError:
        outcome = "invalid"
    job = db.session.scalar(
        select(MPPreferenceRevocation)
        .where(MPPreferenceRevocation.attempt_id == identifier)
        .with_for_update()
        .execution_options(populate_existing=True)
    )
    if job.claim_id == claim:
        db.session.add(
            MPPreferenceRevocationEvent(
                attempt_id=identifier,
                provider_preference_id=identifier_remote,
                outcome=outcome,
                created_at=common.now(),
            )
        )
        job.claim_id = job.claimed_at = None
        if outcome == "confirmed":
            job.retry_count = 0
            # Un ID nuevo descubierto tarde vuelve a activarse vía process().
            job.next_attempt_at = common.now() + (
                timedelta(days=1)
                if _ids(row) <= _confirmed(identifier) | {identifier_remote}
                else timedelta()
            )
        else:
            job.retry_count = min(job.retry_count + 1, 16)
            seconds = (
                3600
                if outcome == "invalid"
                else min(60 * 2 ** (job.retry_count - 1), 3600)
            )
            untried = (
                _ids(row) - _confirmed(identifier) - {identifier_remote}
            ) - tried.keys()
            if untried:
                seconds = 0  # Un candidato fallido no retrasa los aún no consultados.
            job.next_attempt_at = common.now() + timedelta(seconds=seconds)
        db.session.commit()
    row = db.session.get(MPPreferenceAttempt, identifier, populate_existing=True)
    result = _result(row, job)
    db.session.rollback()
    return result


@operation
def revoke(identifier, *, actor_id):
    # No permite solicitar cierre de un comercio conectado: solo reintenta la cola.
    _context(identifier, actor_id)
    if db.session.get(MPPreferenceRevocation, identifier) is None:
        raise ValueError("No hay solicitud de cierre persistida")
    db.session.rollback()
    result = process(identifier)
    _context(identifier, actor_id)  # No revelar datos a un actor revocado en vuelo.
    db.session.rollback()
    return result


def pending(*, actor_id, after=None):
    common.clean_session()
    actor = _actor(actor_id)
    if after is not None and (
        not isinstance(after, str) or not re.fullmatch(r"[0-9a-f]{32}", after)
    ):
        raise ValueError("Cursor de cierres inválido")
    query = (
        select(MPPreferenceAttempt, MPPreferenceRevocation)
        .join(
            MPPreferenceRevocation,
            MPPreferenceRevocation.attempt_id == MPPreferenceAttempt.id,
        )
        .join(MPPaymentBinding, MPPaymentBinding.id == MPPreferenceAttempt.binding_id)
    )
    if actor.role == "owner":
        query = query.where(MPPaymentBinding.restaurant_id == actor.restaurant_id)
    if after is not None:
        query = query.where(MPPreferenceAttempt.id > after)
    # Incluye confirmados: evita ocultar trabajo pendiente detrás de un filtro local.
    return [
        _result(row, job)
        for row, job in db.session.execute(
            query.order_by(MPPreferenceAttempt.id).limit(50)
        ).all()
    ]


def process_store(store_id):
    ids = db.session.scalars(
        select(MPPreferenceRevocation.attempt_id)
        .join(
            MPPreferenceAttempt,
            MPPreferenceAttempt.id == MPPreferenceRevocation.attempt_id,
        )
        .join(MPPaymentBinding, MPPaymentBinding.id == MPPreferenceAttempt.binding_id)
        .where(MPPaymentBinding.restaurant_id == store_id)
        .order_by(MPPreferenceRevocation.created_at)
    ).all()
    db.session.rollback()
    for identifier in ids:
        row = db.session.get(MPPreferenceAttempt, identifier)
        actionable = bool(_ids(row) - _confirmed(identifier))
        db.session.rollback()
        if actionable:
            process(identifier)
            break  # Una operación remota acotada; el resto sigue en la cola.
