"""Lectura de estados recuperados sin alterar el claim de creación."""

import hashlib
import json
import re

from sqlalchemy import select

from app.models import db
from app.models.mp_preference import MPPreferenceAttempt
from app.models.mp_preference_recovery import (
    MPPreferenceRecovery,
    MPPreferenceRecoveryEvent,
)
from app.services import marketplace_mp_common as common


def payload_digest(payload):
    return hashlib.sha256(
        json.dumps(payload, sort_keys=True, separators=(",", ":")).encode()
    ).hexdigest()


def has_hold(order_id):
    return (
        db.session.scalar(
            select(MPPreferenceRecoveryEvent.id)
            .join(
                MPPreferenceAttempt,
                MPPreferenceAttempt.id == MPPreferenceRecoveryEvent.attempt_id,
            )
            .where(
                MPPreferenceAttempt.order_id == order_id,
                MPPreferenceRecoveryEvent.outcome.in_(("ambiguous", "invalid")),
            )
            .limit(1)
        )
        is not None
    )


def recovered(row):
    result = db.session.get(MPPreferenceRecovery, row.id)
    if result and result.request_sha256 != row.request_sha256:
        raise ValueError("La recuperación no coincide con el snapshot")
    return result


def known_preference_ids(row):
    values = [row.provider_preference_id] if row.provider_preference_id else []
    receipt = recovered(row)
    if receipt:
        values.append(receipt.provider_preference_id)
    for event in db.session.scalars(
        select(MPPreferenceRecoveryEvent).where(
            MPPreferenceRecoveryEvent.attempt_id == row.id,
            MPPreferenceRecoveryEvent.outcome.in_(("ambiguous", "invalid")),
        )
    ):
        if not isinstance(event.candidate_ids, list):
            raise ValueError("Candidatos no verificables")  # noqa: TRY004 -- Valor persistido inválido, error de dominio.
        values.extend(event.candidate_ids)
    if any(
        not isinstance(value, str) or not re.fullmatch(r"[A-Za-z0-9_-]{1,100}", value)
        for value in values
    ):
        raise ValueError("Referencia de preferencia no verificable")
    return set(values)


def public_result(row):
    result = {
        "status": row.status,
        "attempt_id": row.id,
        "environment": "sandbox",
        "expires_at": row.expires_at.isoformat(),
    }
    from app.models.mp_preference_revocation import MPPreferenceRevocation

    if db.session.get(MPPreferenceRevocation, row.id):
        result.update(status="blocked", reason_code="PREFERENCE_REVOCATION_REQUESTED")
        return result
    receipt = recovered(row)
    if has_hold(row.order_id):
        result.update(status="blocked", reason_code="PREFERENCE_REVIEW_REQUIRED")
        return result
    if row.status in ("processing", "uncertain", "failed") and receipt:
        result.update(
            status="ready",
            checkout_url=receipt.checkout_url,
            preference_id=receipt.provider_preference_id,
        )
    elif row.status == "ready":
        result.update(
            checkout_url=row.checkout_url, preference_id=row.provider_preference_id
        )
    if result["status"] == "ready" and (
        row.expires_at <= common.now() or (receipt and receipt.expired)
    ):
        result["status"] = "expired"
        result.pop("checkout_url", None)
        result.pop("preference_id", None)
    return result


def preference_for_binding(binding_id):
    original = db.session.scalars(
        select(MPPreferenceAttempt.provider_preference_id).where(
            MPPreferenceAttempt.binding_id == binding_id,
            MPPreferenceAttempt.provider_preference_id.is_not(None),
        )
    ).all()
    restored = db.session.scalars(
        select(MPPreferenceRecovery.provider_preference_id)
        .join(
            MPPreferenceAttempt,
            MPPreferenceAttempt.id == MPPreferenceRecovery.attempt_id,
        )
        .where(MPPreferenceAttempt.binding_id == binding_id)
    ).all()
    values = set(original + restored)
    return next(iter(values)) if len(values) == 1 else None
