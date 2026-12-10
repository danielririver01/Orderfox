"""Procesador transaccional interno para respuestas GET verificadas de MP.

NO es endpoint. El llamador debe verificar firma y consultar MP con la
credencial histórica antes de pasar la observación. No llamar con JSON del
cliente, cuerpo del webhook o parámetros de retorno del checkout.
"""

import re

from sqlalchemy import select, text

from app.models import Order, db
from app.models.marketplace_payment import LedgerEntry, MarketplacePayment, PaymentEvent
from app.models.mp_connect import MPCredential
from app.services import marketplace_mp_common as common
from app.services.marketplace_payment_observation import PaymentError, normalize
from app.services.marketplace_payment_provenance import save_proof

PROVIDER = "mercadopago"


def _frozen(order):
    if (
        order is None
        or order.channel != "marketplace"
        or order.tip not in (None, 0)
        or order.service_fee not in (None, 0)
    ):
        raise PaymentError("Pedido no cobrable por marketplace")
    total, commission, delivery = (
        order.total,
        order.commission_amount,
        order.delivery_fee,
    )
    if (
        any(type(n) is not int for n in (total, commission, delivery))
        or commission <= 0
        or delivery < 0
        or commission + delivery >= total
        or order.commission_percent is None
    ):
        raise PaymentError("Falta la comisión congelada del pedido")
    snapshot = (order.delivery_address_snapshot or {}).get("commission") or {}
    if snapshot.get("marketplace_fee") != commission + delivery:
        raise PaymentError("El fee congelado no coincide con el pedido")
    return total, commission, delivery


def _entry(payment, event, actor, actor_id, kind, amount, *, reversal_of=None):
    return LedgerEntry(
        order_id=payment.order_id,
        payment_id=payment.id,
        event_id=event.id,
        actor=actor,
        actor_id=actor_id,
        kind=kind,
        amount=amount,
        reversal_of=reversal_of,
        note="Venta bruta informativa, no saldo disponible"
        if kind == "merchant_sale"
        else "Snapshot del pedido; no ejecuta transferencias",
        created_at=common.now(),
    )


def append_approval(payment, event):
    """Tres conceptos, no una suma contable entre actores: diseño de datos §Aceptación."""
    db.session.add(
        _entry(
            payment,
            event,
            "merchant",
            payment.restaurant_id,
            "merchant_sale",
            payment.amount - payment.delivery_amount,
        )
    )
    db.session.add(
        _entry(
            payment, event, "platform", None, "platform_fee", payment.commission_amount
        )
    )
    if payment.delivery_amount:
        db.session.add(
            _entry(
                payment,
                event,
                "platform",
                None,
                "delivery_fund",
                payment.delivery_amount,
            )
        )


def _reverse(payment, event):
    originals = db.session.scalars(
        select(LedgerEntry).where(
            LedgerEntry.payment_id == payment.id, LedgerEntry.reversal_of.is_(None)
        )
    ).all()
    if not originals:
        raise PaymentError("No hay aprobación contabilizada para revertir")
    for row in originals:
        db.session.add(
            _entry(
                payment,
                event,
                row.actor,
                row.actor_id,
                "refund",
                -row.amount,
                reversal_of=row.id,
            )
        )


def _process(credential_id, event_id, payload, preference_id, preference_proof=None):
    data, at, digest = normalize(payload)
    if preference_id is not None and (
        not isinstance(preference_id, str)
        or not re.fullmatch(r"[A-Za-z0-9_-]{1,100}", preference_id)
    ):
        raise PaymentError("Referencia de preferencia inválida")
    if not isinstance(event_id, str) or not re.fullmatch(
        r"[A-Za-z0-9_.:-]{1,100}", event_id
    ):
        raise PaymentError("Identificador de evento inválido")
    # La misma entrega puede intentar colisionar con otro pedido: serializar
    # primero por evento y después por pedido, siempre en este orden.
    db.session.execute(
        text("SELECT pg_advisory_xact_lock(hashtextextended(:key,0))"),
        {"key": "mp-event:" + event_id},
    )
    order = db.session.scalar(
        select(Order)
        .where(Order.id == int(data["order_id"]))
        .with_for_update()
        .execution_options(populate_existing=True)
    )
    total, commission, delivery = _frozen(order)
    credential = db.session.get(MPCredential, credential_id, populate_existing=True)
    if (
        credential is None
        or credential.restaurant_id != order.restaurant_id
        or str(credential.seller_id) != data["seller_id"]
        or data["amount"] != total
    ):
        raise PaymentError("El pago no corresponde al vendedor y al importe del pedido")
    prior = db.session.scalar(
        select(PaymentEvent).where(
            PaymentEvent.provider == PROVIDER,
            PaymentEvent.provider_event_id == event_id,
        )
    )
    if prior:
        payment = db.session.get(MarketplacePayment, prior.payment_id)
        if (
            prior.payload_sha256 != digest
            or prior.order_id != order.id
            or payment.credential_id != credential_id
        ):
            raise PaymentError("El identificador de evento ya tiene otro contenido")
        if preference_id is not None:
            if payment.provider_preference_id not in (None, preference_id):
                raise PaymentError("La preferencia no coincide con el pago")
            payment.provider_preference_id = preference_id
        save_proof(payment, preference_proof)
        db.session.commit()
        return {"payment_id": prior.payment_id, "event_id": prior.id}
    payment = db.session.scalar(
        select(MarketplacePayment).where(
            MarketplacePayment.provider == PROVIDER,
            MarketplacePayment.provider_payment_id == data["id"],
        )
    )
    if payment and (
        payment.order_id != order.id or payment.credential_id != credential_id
    ):
        raise PaymentError("El pago ya está ligado a otro pedido o credencial")
    if payment is None:
        if data["status"] in {"refunded", "charged_back", "in_mediation"}:
            raise PaymentError(
                "Recuperar primero la aprobación previa antes de conciliar"
            )
        payment = MarketplacePayment(
            order_id=order.id,
            restaurant_id=order.restaurant_id,
            credential_id=credential_id,
            provider=PROVIDER,
            provider_payment_id=data["id"],
            provider_preference_id=preference_id,
            status=data["status"],
            currency="COP",
            amount=total,
            marketplace_fee=commission + delivery,
            commission_amount=commission,
            delivery_amount=delivery,
            provider_updated_at=at,
            created_at=common.now(),
        )
        db.session.add(payment)
        db.session.flush()
    if preference_id is not None:
        if payment.provider_preference_id not in (None, preference_id):
            raise PaymentError("La preferencia no coincide con el pago")
        payment.provider_preference_id = preference_id
    save_proof(payment, preference_proof)
    if (payment.amount, payment.commission_amount, payment.delivery_amount) != (
        total,
        commission,
        delivery,
    ):
        raise PaymentError("El pedido cambió después de registrar el pago")
    stale = at < payment.provider_updated_at
    if at == payment.provider_updated_at and data["status"] != payment.status:
        raise PaymentError("Estados contradictorios con la misma fecha")
    if not stale:
        if payment.status == "refunded" and data["status"] != "refunded":
            raise PaymentError("Un reembolso no puede volver a cobrarse")
        if payment.approved_at and data["status"] not in {
            "approved",
            "refunded",
            "charged_back",
            "in_mediation",
        }:
            raise PaymentError("La aprobación no puede retroceder a un intento")
    event = PaymentEvent(
        order_id=order.id,
        payment_id=payment.id,
        provider=PROVIDER,
        provider_event_id=event_id,
        payload=data,
        payload_sha256=digest,
        outcome="stale" if stale else "observed",
        created_at=common.now(),
    )
    db.session.add(event)
    db.session.flush()
    if not stale:
        if data["status"] == "approved" and payment.approved_at is None:
            already = db.session.scalar(
                select(MarketplacePayment.id).where(
                    MarketplacePayment.order_id == order.id,
                    MarketplacePayment.approved_at.is_not(None),
                    MarketplacePayment.id != payment.id,
                )
            )
            if already:
                raise PaymentError(
                    "El pedido ya tiene un pago aprobado; conciliar el segundo cobro"
                )
            payment.approved_at = at
            append_approval(payment, event)
        if data["status"] == "refunded" and payment.status != "refunded":
            if payment.approved_at is None:
                raise PaymentError("El pago no tiene una aprobación anterior")
            _reverse(payment, event)
        payment.status, payment.provider_updated_at = data["status"], at
    db.session.commit()
    return {"payment_id": payment.id, "event_id": event.id}


def record_verified_event(credential_id, event_id, payload, *, preference_id=None, preference_proof=None):
    """Atomicidad e idempotencia; sin requests, creación de preferencias ni cobros."""
    common.clean_session()
    if db.engine.dialect.name != "postgresql":
        raise PaymentError("El libro requiere PostgreSQL")
    try:
        return _process(credential_id, event_id, payload, preference_id, preference_proof)
    except Exception:
        db.session.rollback()
        raise
