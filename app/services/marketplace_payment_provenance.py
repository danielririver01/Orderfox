"""Origen oficial para preferencias ambiguas; no libera enlaces ni crea cobros."""

import hashlib
import json
import time
from copy import deepcopy
from dataclasses import asdict, dataclass

from sqlalchemy import select

from app.models import db
from app.models.marketplace_payment import MarketplacePayment
from app.models.mp_payment_binding import MPPaymentBinding
from app.models.mp_payment_proof import MPPaymentPreferenceProof
from app.models.mp_preference import MPPreferenceAttempt
from app.services import marketplace_mp_common as common
from app.services import marketplace_mp_preference_state as state
from app.services.marketplace_mp_preference_reader import BASE, MPPreferenceReader
from app.services.marketplace_mp_revocation_client import _verified
from app.services.marketplace_payment_observation import PaymentError, cop, identifier


@dataclass(frozen=True)
class VerifiedPreference:
    binding_id: str
    attempt_id: str
    preference_id: str
    merchant_order_id: str
    request_sha256: str
    provider_payment_id: str


def resolve(binding_id, payment, tokens):
    binding = db.session.get(MPPaymentBinding, binding_id, populate_existing=True)
    rows = db.session.scalars(
        select(MPPreferenceAttempt).where(MPPreferenceAttempt.binding_id == binding_id)
    ).all()
    candidates = {}
    try:
        for row in rows:
            if state.payload_digest(row.request_payload) != row.request_sha256:
                raise ValueError("Snapshot no verificable")
            for pref in state.known_preference_ids(row):
                candidates.setdefault(pref, []).append(
                    (row.id, row.request_sha256, deepcopy(row.request_payload))
                )
        hold = state.has_hold(binding.order_id)
    except ValueError:
        raise PaymentError("Origen local no verificable") from None
    saved = db.session.scalar(
        select(MarketplacePayment).where(
            MarketplacePayment.provider == "mercadopago",
            MarketplacePayment.provider_payment_id == identifier(payment["id"]),
            MarketplacePayment.order_id == binding.order_id,
            MarketplacePayment.credential_id == binding.credential_id,
        )
    )
    existing = saved.provider_preference_id if saved else None
    merchant_reference = payment.get("order")
    order_id = str(binding.order_id)
    if merchant_reference is None:
        # Mantener vínculos históricos ya registrados; no reemplazarlos por conjeturas.
        if existing:
            return existing, None
        if not rows:
            return (
                None,
                None,
            )  # Compatibilidad con recepción previa al creador persistido.
        if len(candidates) == 1 and not hold:
            return next(iter(candidates)), None
        raise PaymentError("Se requiere origen oficial para conciliar preferencias")
    if not isinstance(merchant_reference, dict):
        raise PaymentError("Referencia de orden comercial inválida")
    merchant_id = identifier(merchant_reference.get("id"))
    payment_id = identifier(payment["id"])
    db.session.rollback()  # Ninguna transacción ni lock durante las dos lecturas adicionales.
    reader, deadline = MPPreferenceReader(), time.monotonic() + 15
    merchant = reader._get(
        "https://api.mercadopago.com/merchant_orders/" + merchant_id, tokens, deadline
    )
    collector = merchant.get("collector")
    pref_id, payments = merchant.get("preference_id"), merchant.get("payments")
    try:
        if (
            identifier(merchant.get("id")) != merchant_id
            or not isinstance(collector, dict)
            or identifier(collector.get("id")) != str(tokens.seller_id)
            or merchant.get("external_reference") != order_id
            or not isinstance(pref_id, str)
            or pref_id not in candidates
            or len(candidates[pref_id]) != 1
            or cop(merchant.get("total_amount")) != cop(payment["transaction_amount"])
            or not isinstance(payments, list)
            or not 1 <= len(payments) <= 100
            or ("live_mode" in merchant and merchant["live_mode"] is not False)
        ):
            raise PaymentError("Orden comercial no corresponde al checkout")
        matches = [
            item
            for item in payments
            if isinstance(item, dict) and str(item.get("id")) == payment_id
        ]
        if (
            len(matches) != 1
            or matches[0].get("currency_id") != "COP"
            or cop(matches[0].get("transaction_amount"))
            != cop(payment["transaction_amount"])
        ):
            raise PaymentError("La orden comercial no contiene el pago exacto")
        attempt_id, digest, payload = candidates[pref_id][0]
        resource = reader._get(BASE + "/" + pref_id, tokens, deadline)
        _verified(resource, pref_id, payload, tokens)
    except (ValueError, TypeError, KeyError, AttributeError):
        raise PaymentError("Origen del pago no verificable") from None
    return pref_id, VerifiedPreference(
        binding_id, attempt_id, pref_id, merchant_id, digest, payment_id
    )


def save_proof(payment, proof):
    """Dentro de la transacción del libro; sin commit propio y sin red."""
    if proof is None:
        return
    if (
        not isinstance(proof, VerifiedPreference)
        or payment.provider_payment_id != proof.provider_payment_id
        or payment.provider_preference_id != proof.preference_id
    ):
        raise PaymentError("Prueba de origen no corresponde al pago")
    digest = hashlib.sha256(
        json.dumps(asdict(proof), sort_keys=True, separators=(",", ":")).encode()
    ).hexdigest()
    existing = db.session.get(MPPaymentPreferenceProof, payment.id)
    if existing:
        if existing.source_sha256 != digest:
            raise PaymentError("El origen del pago contradice la prueba guardada")
        return
    db.session.flush()
    db.session.add(
        MPPaymentPreferenceProof(
            payment_id=payment.id,
            binding_id=proof.binding_id,
            attempt_id=proof.attempt_id,
            provider_preference_id=proof.preference_id,
            provider_merchant_order_id=proof.merchant_order_id,
            request_sha256=proof.request_sha256,
            source_sha256=digest,
            created_at=common.now(),
        )
    )
