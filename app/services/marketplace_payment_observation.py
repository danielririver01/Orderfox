"""Validación de observaciones oficiales; nunca aceptar el cuerpo del webhook."""

import hashlib
import json
import re
from datetime import datetime, timezone
from decimal import Decimal, InvalidOperation


class PaymentError(ValueError):
    pass


STATUSES = {
    "pending",
    "in_process",
    "authorized",
    "approved",
    "rejected",
    "cancelled",
    "refunded",
    "charged_back",
    "in_mediation",
}


def cop(value):
    try:
        if isinstance(value, bool) or not isinstance(value, (int, str, float, Decimal)):
            raise TypeError
        amount = Decimal(str(value))
        if (
            not amount.is_finite()
            or amount != amount.to_integral_value()
            or not 0 <= amount <= 2147483647
        ):
            raise ValueError
        return int(amount)
    except (TypeError, ValueError, InvalidOperation):
        raise PaymentError("Importe COP inválido") from None


def identifier(value):
    if (
        isinstance(value, bool)
        or not isinstance(value, (int, str))
        or not re.fullmatch(r"[1-9][0-9]{0,79}", str(value))
    ):
        raise PaymentError("Identificador de pago inválido")
    return str(value)


def normalize(payload):
    if (
        not isinstance(payload, dict)
        or payload.get("live_mode") is not False
        or payload.get("currency_id") != "COP"
    ):
        raise PaymentError("Se requiere una observación sandbox en COP")
    try:
        at = datetime.fromisoformat(payload["date_last_updated"].replace("Z", "+00:00"))
        if at.tzinfo is None or at.utcoffset() is None:
            raise ValueError
        at = at.astimezone(timezone.utc)
    except (KeyError, TypeError, ValueError, AttributeError):
        raise PaymentError("La observación requiere fecha UTC verificable") from None
    status = payload.get("status")
    if not isinstance(status, str) or status not in STATUSES:
        raise PaymentError("Estado de pago desconocido")
    amount = cop(payload.get("transaction_amount"))
    refunded = cop(payload.get("transaction_amount_refunded"))
    if (
        amount <= 0
        or (status == "refunded" and refunded != amount)
        or (status != "refunded" and refunded != 0)
    ):
        raise PaymentError(
            "Reembolso parcial o importe no soportado; requiere conciliación"
        )
    result = {
        "id": identifier(payload.get("id")),
        "order_id": identifier(payload.get("external_reference")),
        "seller_id": identifier(payload.get("collector_id")),
        "status": status,
        "amount": amount,
        "refunded": refunded,
        "updated_at": at.isoformat(),
    }
    canonical = json.dumps(result, sort_keys=True, separators=(",", ":"))
    return result, at, hashlib.sha256(canonical.encode()).hexdigest()
