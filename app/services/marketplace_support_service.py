"""Radicación y consulta de casos por el dueño de un pedido marketplace."""

import re

from sqlalchemy.exc import IntegrityError

from app.models import Order, OrderEvent, SupportRequest, db

IDEMPOTENCY_KEY_PATTERN = r'^[A-Za-z0-9_-]{1,64}$'
REASON_LIMIT = 120
DESCRIPTION_LIMIT = 2000
EVENT_SNAPSHOT_LIMIT = 50


class SupportOrderNotFound(Exception):
    pass


class SupportKeyConflict(Exception):
    pass


def _owned_order(customer_id, order_id):
    order = db.session.scalar(db.select(Order).filter_by(
        id=order_id, customer_id=customer_id, channel='marketplace',
    ))
    if order is None:
        raise SupportOrderNotFound
    return order


def _case_text(value, label, limit):
    value = value.strip() if isinstance(value, str) else ''
    if not 1 <= len(value) <= limit or '\x00' in value:
        raise ValueError(f'{label} debe tener entre 1 y {limit} caracteres válidos')
    try:
        value.encode('utf-8')
    except UnicodeEncodeError as exc:
        raise ValueError(f'{label} contiene caracteres inválidos') from exc
    return value


def _existing_case(order_id, customer_id, key):
    return db.session.scalar(db.select(SupportRequest).filter_by(
        original_order_id=order_id, customer_id=customer_id, idempotency_key=key,
    ))


def _replay(case, reason, description):
    if case.reason != reason or case.description != description:
        raise SupportKeyConflict
    return case, False


def _capture_evidence(order):
    events = db.session.execute(
        db.select(OrderEvent.event_type, OrderEvent.created_at)
        .where(OrderEvent.order_id == order.id)
        .order_by(OrderEvent.id.desc())
        .limit(EVENT_SNAPSHOT_LIMIT)
    ).all()
    # La traza interna incluye tiempos y tipos de evento, sin copiar metadatos sensibles.
    return {
        'order_status': order.status,
        'order_created_at': order.created_at.isoformat() if order.created_at else None,
        'events': [
            {'type': event_type, 'at': created_at.isoformat() if created_at else None}
            for event_type, created_at in reversed(events)
        ],
    }


def list_cases(customer_id, order_id):
    cases = db.session.scalars(
        db.select(SupportRequest).filter_by(original_order_id=order_id, customer_id=customer_id)
        .order_by(SupportRequest.id.desc())
    ).all()
    if not cases:
        _owned_order(customer_id, order_id)
    return cases


def register_case(customer_id, order_id, key, payload):
    if not re.fullmatch(IDEMPOTENCY_KEY_PATTERN, key):
        raise ValueError('Idempotency-Key debe contener entre 1 y 64 letras, dígitos, guiones o guiones bajos')
    if not isinstance(payload, dict) or set(payload) != {'reason', 'description'}:
        raise ValueError('Envía únicamente reason y description')
    reason = _case_text(payload['reason'], 'El motivo', REASON_LIMIT)
    description = _case_text(payload['description'], 'La descripción', DESCRIPTION_LIMIT)
    existing = _existing_case(order_id, customer_id, key)
    if existing is not None:
        return _replay(existing, reason, description)

    order = _owned_order(customer_id, order_id)
    case = SupportRequest(
        order_id=order_id, original_order_id=order_id, customer_id=customer_id, idempotency_key=key,
        reason=reason, description=description, evidence=_capture_evidence(order),
    )
    db.session.add(case)
    try:
        db.session.commit()
    except IntegrityError:
        db.session.rollback()
        # Un reintento concurrente puede haber ganado el INSERT.
        existing = _existing_case(order_id, customer_id, key)
        if existing is None:
            # Si el pedido se eliminó antes del INSERT, conserva el contrato 404.
            _owned_order(customer_id, order_id)
            raise
        return _replay(existing, reason, description)
    return case, True
