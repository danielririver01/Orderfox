"""Recuperación autorizada, append-only, de POST incierto; nunca crea otro."""

import re

from sqlalchemy import and_, exists, or_, select

from app.models import Order, User, db
from app.models.mp_payment_binding import MPPaymentBinding
from app.models.mp_preference import MPPreferenceAttempt
from app.models.mp_preference_recovery import (
    MPPreferenceRecovery,
    MPPreferenceRecoveryEvent,
)
from app.services import marketplace_mp_common as common
from app.services import marketplace_mp_credentials as credentials
from app.services import marketplace_mp_preference_state as state
from app.services.marketplace_mp_client import MPConnectError
from app.services.marketplace_mp_flow import operation
from app.services.marketplace_mp_preference_reader import MPPreferenceReader


def _actor(actor_id, store_id=None):
    if type(actor_id) is not int:
        raise PermissionError("Se requiere actor autorizado")
    actor = db.session.get(User, actor_id, populate_existing=True)
    if actor is None or not actor.is_active:
        raise PermissionError("Se requiere actor activo")
    operator = actor.role == "operator" and actor.restaurant_id is None
    owner = actor.role == "owner" and actor.restaurant_id is not None
    if not operator and (
        not owner or (store_id is not None and actor.restaurant_id != store_id)
    ):
        raise PermissionError("Actor sin acceso al comercio")
    return actor


def _event(attempt_id, actor_id, outcome, ids=()):
    db.session.add(
        MPPreferenceRecoveryEvent(
            attempt_id=attempt_id,
            actor_id=actor_id,
            outcome=outcome,
            candidate_ids=list(ids),
            created_at=common.now(),
        )
    )


def _context(identifier, actor_id, *, lock=False):
    if not isinstance(identifier, str) or not re.fullmatch(r"[0-9a-f]{32}", identifier):
        raise ValueError("Intento inválido")
    row = db.session.get(MPPreferenceAttempt, identifier, populate_existing=True)
    if row is None:
        raise ValueError("Intento no disponible")
    if lock:
        db.session.scalar(
            select(Order).where(Order.id == row.order_id).with_for_update()
        )
        row = db.session.get(MPPreferenceAttempt, identifier, populate_existing=True)
    binding = db.session.get(MPPaymentBinding, row.binding_id, populate_existing=True)
    _actor(actor_id, binding.restaurant_id)
    if state.payload_digest(row.request_payload) != row.request_sha256:
        raise MPConnectError("El snapshot original no es verificable")
    return row, binding


def _usable(row, binding):
    from app.services.marketplace_mp_checkout import _guard_current, _paid

    try:
        common.enabled()
        order = db.session.get(Order, row.order_id, populate_existing=True)
        _guard_current(order, binding, row.request_payload)
        receipt = state.recovered(row)
        return (
            row.status != "blocked"
            and not _paid(row.order_id)
            and row.expires_at > common.now()
            and not state.has_hold(row.order_id)
            and not (receipt and receipt.expired)
        )
    except (ValueError, MPConnectError):
        return False


@operation
def recover(identifier, *, actor_id):
    common.enabled()
    row, binding = _context(identifier, actor_id, lock=True)
    existing = state.recovered(row)
    if existing:
        usable = _usable(row, binding)
        db.session.rollback()
        return {
            "outcome": "already_resolved",
            "attempt_id": identifier,
            "usable_for_checkout": usable,
        }
    if row.status not in ("processing", "uncertain"):
        db.session.rollback()
        return {
            "outcome": "not_required",
            "attempt_id": identifier,
            "usable_for_checkout": False,
        }
    tokens = credentials.for_existing_payment(
        binding.credential_id, binding.restaurant_id
    )
    payload = row.request_payload
    db.session.rollback()  # Sin bloqueo ni transacción durante la red.
    try:
        search = MPPreferenceReader().find(payload, tokens)
    except MPConnectError:
        row, binding = _context(identifier, actor_id, lock=True)
        _event(identifier, actor_id, "unavailable")
        db.session.commit()
        raise
    row, binding = _context(identifier, actor_id, lock=True)
    existing = state.recovered(row)
    if existing:
        usable = _usable(row, binding)
        db.session.rollback()
        return {
            "outcome": "already_resolved",
            "attempt_id": identifier,
            "usable_for_checkout": usable,
        }
    ids = tuple(match.preference_id for match in search.matches) + search.invalid_ids
    if not search.complete:
        outcome = "incomplete"
    elif search.invalid_ids:
        outcome = "invalid"
    elif len(search.matches) > 1:
        outcome = "ambiguous"
    elif not search.matches:
        outcome = "not_found"
    else:
        receipt = search.matches[0]
        another = db.session.scalar(
            select(MPPreferenceAttempt.id).where(
                MPPreferenceAttempt.order_id == row.order_id,
                MPPreferenceAttempt.id != row.id,
                MPPreferenceAttempt.status.in_(
                    ("processing", "ready", "uncertain", "blocked")
                ),
            )
        )
        if another or (
            row.provider_preference_id is not None
            and row.provider_preference_id != receipt.preference_id
        ):
            outcome = "ambiguous"
        else:
            outcome = "found"
            db.session.add(
                MPPreferenceRecovery(
                    attempt_id=identifier,
                    provider_preference_id=receipt.preference_id,
                    checkout_url=receipt.checkout_url,
                    expired=receipt.expired,
                    request_sha256=row.request_sha256,
                    actor_id=actor_id,
                    created_at=common.now(),
                )
            )
    _event(identifier, actor_id, outcome, ids)
    db.session.flush()
    usable = outcome == "found" and _usable(row, binding)
    db.session.commit()
    from app.services.marketplace_mp_revocation import process

    process(identifier)  # Un ID descubierto tarde también debe cerrarse.
    return {
        "outcome": outcome,
        "attempt_id": identifier,
        "candidate_ids": list(ids),
        "usable_for_checkout": usable,
    }


def pending(*, actor_id):
    common.clean_session()
    actor = _actor(actor_id)
    query = (
        select(MPPreferenceAttempt, MPPaymentBinding)
        .join(MPPaymentBinding, MPPaymentBinding.id == MPPreferenceAttempt.binding_id)
        .outerjoin(
            MPPreferenceRecovery,
            MPPreferenceRecovery.attempt_id == MPPreferenceAttempt.id,
        )
        .where(
            or_(
                and_(
                    MPPreferenceAttempt.status.in_(("processing", "uncertain")),
                    MPPreferenceRecovery.attempt_id.is_(None),
                ),
                MPPreferenceAttempt.status == "blocked",
                exists(
                    select(MPPreferenceRecoveryEvent.id).where(
                        MPPreferenceRecoveryEvent.attempt_id == MPPreferenceAttempt.id,
                        MPPreferenceRecoveryEvent.outcome.in_(("ambiguous", "invalid")),
                    )
                ),
            ),
        )
    )
    if actor.role == "owner":
        query = query.where(MPPaymentBinding.restaurant_id == actor.restaurant_id)
    rows = db.session.execute(
        query.order_by(MPPreferenceAttempt.created_at).limit(50)
    ).all()
    result = []
    for r, b in rows:
        proof = db.session.scalar(
            select(MPPreferenceRecoveryEvent)
            .where(
                MPPreferenceRecoveryEvent.attempt_id == r.id,
                MPPreferenceRecoveryEvent.outcome.in_(("ambiguous", "invalid")),
            )
            .order_by(MPPreferenceRecoveryEvent.id.desc())
            .limit(1)
        )
        known = state.recovered(r)
        ids = sorted(
            set(
                (proof.candidate_ids if proof else [])
                + ([r.provider_preference_id] if r.provider_preference_id else [])
                + ([known.provider_preference_id] if known else [])
            )
        )
        reason, action = "PREVIOUS_POST_UNCONFIRMED", "LOOKUP_PROVIDER"
        if proof or len(ids) > 1:
            reason, action = "PREFERENCE_REVIEW_REQUIRED", "REVIEW_MATCHES"
        elif r.status == "blocked":
            reason, action = "CHECKOUT_NO_LONGER_AVAILABLE", "REVOKE_PREFERENCE"
        result.append(
            {
                "attempt_id": r.id,
                "order_id": r.order_id,
                "restaurant_id": b.restaurant_id,
                "status": state.public_result(r)["status"],
                "created_at": r.created_at.isoformat(),
                "expires_at": r.expires_at.isoformat(),
                "reason_code": reason,
                "action_code": action,
                "candidate_ids": ids,
            }
        )
    return result
