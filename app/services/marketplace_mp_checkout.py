"""Creación duradera e idempotente de enlaces de pago; no confirma el pago."""

import hashlib
import re
import uuid
from datetime import timedelta
from urllib.parse import urlsplit

from flask import current_app
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError

from app.models import Customer, Order, OrderItem, db
from app.models.marketplace_payment import MarketplacePayment
from app.models.mp_connect import MPConnection
from app.models.mp_payment_binding import MPPaymentBinding
from app.models.mp_preference import MPPreferenceAttempt
from app.services import marketplace_mp_common as common
from app.services import marketplace_mp_credentials as credentials
from app.services import marketplace_mp_preference_state as preference_state
from app.services import marketplace_payment_notifications as notifications
from app.services.marketplace_mp_client import MPConnectError
from app.services.marketplace_mp_flow import operation
from app.services.marketplace_mp_preference_client import MPPreferenceClient
from app.services.marketplace_preference_service import build_preference

ACTIVE = ("processing", "ready", "uncertain", "blocked")

# MP marca `preference_expired` si la vigencia aún no empezó (reloj del proveedor).
# La preferencia debe nacer activa: el inicio se fija con margen hacia atrás.
VALIDITY_START_GRACE = timedelta(minutes=5)


class PreferenceConflict(ValueError):
    pass


def _back_urls():
    urls = {}
    for result in ("success", "pending", "failure"):
        value = current_app.config.get("MP_CONNECT_CHECKOUT_" + result.upper() + "_URL")
        if (
            not isinstance(value, str)
            or not 1 <= len(value) <= 2048
            or any(not 33 <= ord(c) <= 126 for c in value)
        ):
            raise MPConnectError(
                "Faltan retornos HTTPS de checkout configurados en el servidor"
            )
        parsed = urlsplit(value)
        if (
            parsed.scheme != "https"
            or not parsed.hostname
            or parsed.username
            or parsed.password
            or parsed.fragment
        ):
            raise MPConnectError("Los retornos de checkout deben ser HTTPS y estáticos")
        urls[result] = value
    secret = current_app.config.get("MP_CONNECT_WEBHOOK_SECRET")
    if not isinstance(secret, str) or not secret:
        raise MPConnectError(
            "Configura la firma del receptor antes de crear un checkout"
        )
    return urls


def _owned_order(order_id, customer_id, *, lock=False):
    if type(order_id) is not int or type(customer_id) is not int:
        raise ValueError("Pedido o cliente inválido")
    customer = db.session.get(Customer, customer_id, populate_existing=True)
    query = (
        select(Order)
        .where(Order.id == order_id)
        .execution_options(populate_existing=True)
    )
    order = db.session.scalar(query.with_for_update() if lock else query)
    if (
        customer is None
        or not customer.is_active
        or order is None
        or order.channel != "marketplace"
        or order.customer_id != customer_id
    ):
        raise ValueError("Pedido no disponible para el cliente activo")
    return order


def _paid(order_id):
    return db.session.scalar(
        select(MarketplacePayment).where(
            MarketplacePayment.order_id == order_id,
            MarketplacePayment.approved_at.is_not(None),
        )
    )


def _public(row):
    return preference_state.public_result(row)


def _guard_current(order, binding, payload):
    from app.models.mp_preference_revocation import MPPreferenceRevocation

    if db.session.scalar(select(MPPreferenceRevocation.attempt_id).join(
        MPPreferenceAttempt, MPPreferenceAttempt.id == MPPreferenceRevocation.attempt_id
    ).where(MPPreferenceAttempt.binding_id == binding.id).limit(1)):
        raise PreferenceConflict("El checkout tiene un cierre solicitado")
    notifications._payable_order(order, binding.customer_id, binding.restaurant_id)
    if preference_state.has_hold(order.id):
        raise PreferenceConflict(
            "La preferencia necesita revisión de las coincidencias del proveedor"
        )
    common.approved(common.lock_store(binding.restaurant_id))
    connection = db.session.get(
        MPConnection, binding.restaurant_id, populate_existing=True
    )
    if (
        connection is None
        or connection.status != "connected"
        or connection.credential_id != binding.credential_id
    ):
        raise PreferenceConflict(
            "El checkout anterior requiere conciliación de su conexión"
        )
    items = db.session.scalars(
        select(OrderItem)
        .where(OrderItem.order_id == order.id)
        .execution_options(populate_existing=True)
    ).all()
    current = build_preference(order, items, back_urls={})
    current["metadata"]["velzia_checkout_id"] = binding.id
    if any(
        current[field] != payload[field]
        for field in ("items", "marketplace_fee", "external_reference", "metadata")
    ):
        raise PreferenceConflict(
            "El pedido no coincide con el snapshot de la preferencia"
        )


def _finalize(order_id, attempt_id, receipt, error):
    order = db.session.scalar(
        select(Order)
        .where(Order.id == order_id)
        .with_for_update()
        .execution_options(populate_existing=True)
    )
    row = db.session.get(MPPreferenceAttempt, attempt_id, populate_existing=True)
    if error:
        row.status = "uncertain" if error.uncertain else "failed"
    else:
        binding = db.session.get(MPPaymentBinding, row.binding_id)
        try:
            _guard_current(order, binding, row.request_payload)
            resolved = preference_state.recovered(row)
            if resolved and resolved.provider_preference_id != receipt.preference_id:
                raise ValueError("La respuesta original contradice la recuperación")
            if _paid(order_id) or row.expires_at <= common.now():
                raise ValueError("El pedido dejó de estar disponible durante el POST")
        except (ValueError, MPConnectError):
            row.status = "blocked"
        else:
            row.status = "ready"
        row.provider_preference_id, row.checkout_url = (
            receipt.preference_id,
            receipt.checkout_url,
        )
    row.finished_at = common.now()
    db.session.commit()
    from app.services.marketplace_mp_revocation import process

    process(attempt_id)  # También cierra una respuesta que llegó tras desconectar.
    row = db.session.get(MPPreferenceAttempt, attempt_id, populate_existing=True)
    return _public(row)


@operation
def begin(order_id, *, customer_id, idempotency_key):
    order = _owned_order(order_id, customer_id, lock=True)
    if not isinstance(idempotency_key, str) or not re.fullmatch(
        r"[A-Za-z0-9_-]{16,128}", idempotency_key
    ):
        raise ValueError("Se requiere Idempotency-Key de 16 a 128 caracteres seguros")
    paid = _paid(order_id)
    if paid:
        result = {
            "status": "payment_recorded",
            "payment_status": paid.status,
            "environment": "sandbox",
        }
        db.session.rollback()
        return result
    if preference_state.has_hold(order_id):
        row = db.session.scalar(
            select(MPPreferenceAttempt)
            .where(MPPreferenceAttempt.order_id == order_id)
            .order_by(MPPreferenceAttempt.created_at.desc())
            .limit(1)
        )
        result = _public(row)
        db.session.rollback()
        return result
    common.enabled()
    notifications._payable_order(order, customer_id)
    tokens = credentials.for_new_payment(order.restaurant_id)
    hashed = hashlib.sha256(idempotency_key.encode()).hexdigest()
    keyed = db.session.scalar(
        select(MPPreferenceAttempt).where(
            MPPreferenceAttempt.customer_id == customer_id,
            MPPreferenceAttempt.key_hash == hashed,
        )
    )
    if keyed and keyed.order_id != order_id:
        raise PreferenceConflict("La clave ya pertenece a otro pedido")
    row = keyed or db.session.scalar(
        select(MPPreferenceAttempt).where(
            MPPreferenceAttempt.order_id == order_id,
            MPPreferenceAttempt.status.in_(ACTIVE),
        )
    )
    if row is None:
        from app.models.mp_preference_recovery import MPPreferenceRecovery

        row = db.session.scalar(
            select(MPPreferenceAttempt)
            .join(
                MPPreferenceRecovery,
                MPPreferenceRecovery.attempt_id == MPPreferenceAttempt.id,
            )
            .where(MPPreferenceAttempt.order_id == order_id)
        )
    if row:
        result = _public(row)
        if result["status"] == "ready":
            _guard_current(
                order,
                db.session.get(MPPaymentBinding, row.binding_id),
                row.request_payload,
            )
            if row.expires_at <= common.now():
                raise PreferenceConflict("La preferencia anterior venció")
        db.session.rollback()
        return result
    binding = notifications._binding_for_order(order, customer_id)
    payload = notifications.prepared_preference(binding.id, back_urls=_back_urls())
    created = common.now()
    expiry = order.expires_at or created + timedelta(hours=24)
    payload.update(
        expires=True,
        expiration_date_from=(created - VALIDITY_START_GRACE).isoformat(),
        expiration_date_to=expiry.isoformat(),
    )
    digest = preference_state.payload_digest(payload)
    attempt_id = uuid.uuid4().hex
    row = MPPreferenceAttempt(
        id=attempt_id,
        order_id=order_id,
        customer_id=customer_id,
        binding_id=binding.id,
        key_hash=hashed,
        request_payload=payload,
        request_sha256=digest,
        status="processing",
        created_at=created,
        expires_at=expiry,
    )
    db.session.add(row)
    try:
        db.session.commit()  # Claim y payload durables ANTES del único POST.
    except IntegrityError as exc:
        db.session.rollback()
        if (
            getattr(getattr(exc.orig, "diag", None), "constraint_name", None)
            == "uq_mp_preference_customer_key"
        ):
            raise PreferenceConflict("La clave ya fue utilizada") from None
        raise
    receipt, error = None, None
    try:
        receipt = MPPreferenceClient().create(payload, tokens)
    except MPConnectError as exc:
        error = exc
    return _finalize(order_id, attempt_id, receipt, error)


def status(order_id, *, customer_id):
    common.clean_session()
    _owned_order(order_id, customer_id)
    paid = _paid(order_id)
    if paid:
        return {
            "status": "payment_recorded",
            "payment_status": paid.status,
            "environment": "sandbox",
        }
    row = db.session.scalar(
        select(MPPreferenceAttempt)
        .where(MPPreferenceAttempt.order_id == order_id)
        .order_by(MPPreferenceAttempt.created_at.desc(), MPPreferenceAttempt.id.desc())
    )
    result = (
        _public(row) if row else {"status": "not_started", "environment": "sandbox"}
    )
    # Consultar estado no reabre un checkout ni revela el enlace desconectado.
    result.pop("checkout_url", None)
    result.pop("preference_id", None)
    return result
