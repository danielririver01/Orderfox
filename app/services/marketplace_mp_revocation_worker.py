"""Drenaje opt-in de intenciones persistidas, con lotes y plazos acotados."""

import time
from datetime import timedelta

from flask import current_app, has_app_context
from sqlalchemy import or_, select

from app.models import db
from app.models.mp_preference_revocation import MPPreferenceRevocation
from app.services import marketplace_mp_common as common
from app.services.marketplace_mp_revocation import process


def enabled():
    return (
        current_app.config.get("MP_CONNECT_REVOCATION_WORKER_ENABLED") is True
        and current_app.config.get("MP_CONNECT_REQUESTS_ENABLED") is True
    )


def due(limit):
    common.clean_session()
    now = common.now()
    rows = db.session.scalars(
        select(MPPreferenceRevocation.attempt_id)
        .where(
            or_(
                MPPreferenceRevocation.next_attempt_at.is_(None),
                MPPreferenceRevocation.next_attempt_at <= now,
            ),
            or_(
                MPPreferenceRevocation.claim_id.is_(None),
                MPPreferenceRevocation.claimed_at <= now - timedelta(minutes=2),
            ),
        )
        .order_by(
            MPPreferenceRevocation.next_attempt_at.asc().nullsfirst(),
            MPPreferenceRevocation.created_at,
            MPPreferenceRevocation.attempt_id,
        )
        .limit(limit)
    ).all()
    db.session.rollback()  # Nunca mantener esta transacción durante la red.
    return rows


def drain(*, limit=5, budget_seconds=25):
    result = {
        "enabled": enabled(),
        "processed": 0,
        "confirmed": 0,
        "pending": 0,
        "errors": 0,
    }
    if not result["enabled"]:
        return result
    if (
        type(limit) is not int
        or not 1 <= limit <= 20
        or type(budget_seconds) is not int
        or not 1 <= budget_seconds <= 60
    ):
        raise ValueError("Límites de drenaje inválidos")
    deadline = time.monotonic() + budget_seconds
    for identifier in due(limit):
        if time.monotonic() >= deadline:
            break
        try:
            outcome = process(identifier, scheduled=True, deadline=deadline)
        except Exception:  # noqa: BLE001 -- Aislar trabajo; no registrar payloads ni excepciones con secretos.
            db.session.rollback()
            result["errors"] += 1
            try:
                _defer_error(identifier)
            except Exception:  # noqa: BLE001 -- Un fallo de BD no debe ocultar el error ni impedir otros trabajos.
                db.session.rollback()
            continue
        if outcome is not None:
            result["processed"] += 1
            result["confirmed" if outcome["status"] == "confirmed" else "pending"] += 1
    return result


def _defer_error(identifier):
    job = db.session.scalar(
        select(MPPreferenceRevocation)
        .where(MPPreferenceRevocation.attempt_id == identifier)
        .with_for_update(skip_locked=True)
        .execution_options(populate_existing=True)
    )
    now = common.now()
    if job is None or (job.claim_id and job.claimed_at > now - timedelta(minutes=2)):
        db.session.rollback()
        return  # No pisar un claim confirmado antes de red u otro worker.
    job.retry_count = min(job.retry_count + 1, 16)
    job.next_attempt_at = now + timedelta(hours=1)
    db.session.commit()


def run():
    if not has_app_context():
        from app.extensions import scheduler

        with scheduler.app.app_context():
            return run()
    result = drain()
    if result["enabled"]:
        current_app.logger.info(
            "MP revocations batch: processed=%s confirmed=%s pending=%s errors=%s",
            result["processed"],
            result["confirmed"],
            result["pending"],
            result["errors"],
        )
    return result


def register(scheduler):
    if has_app_context():
        _register(scheduler)
    else:
        with scheduler.app.app_context():
            _register(scheduler)


def _register(scheduler):
    if enabled() and not scheduler.get_job("mp_preference_revocations"):
        scheduler.add_job(
            id="mp_preference_revocations",
            func=run,
            trigger="interval",
            minutes=1,
            max_instances=1,
            coalesce=True,
            misfire_grace_time=30,
        )
