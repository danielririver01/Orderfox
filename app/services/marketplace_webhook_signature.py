"""Contrato de firma MP. La firma acredita el ID; NO el JSON del aviso.

https://www.mercadopago.com.co/developers/en/docs/checkout-pro-preferences/additional-settings/optional-notifications
Sin tolerancia temporal arbitraria: MP puede reentregar avisos; la idempotencia
persistente debe seguir siendo la protección de replay del procesador.
"""

import hashlib
import hmac
import re


class WebhookSignatureError(ValueError):
    pass


def verify_signature(*, data_id, request_id, signature, secret):
    if (
        not isinstance(secret, str)
        or not secret
        or not isinstance(data_id, str)
        or not re.fullmatch(r"[1-9][0-9]{0,79}", data_id)
        or not isinstance(request_id, str)
        or not re.fullmatch(r"[A-Za-z0-9_-]{1,200}", request_id)
        or not isinstance(signature, str)
        or len(signature) > 300
    ):
        raise WebhookSignatureError("Aviso sin firma verificable")
    parts = {}
    for field in signature.split(","):
        key, sep, value = field.strip().partition("=")
        if not sep or key in parts or key not in {"ts", "v1"}:
            raise WebhookSignatureError("Firma ambigua")
        parts[key] = value
    ts, digest = parts.get("ts", ""), parts.get("v1", "")
    if not re.fullmatch(r"[0-9]{1,20}", ts) or not re.fullmatch(
        r"[0-9a-fA-F]{64}", digest
    ):
        raise WebhookSignatureError("Firma inválida")
    manifest = f"id:{data_id};request-id:{request_id};ts:{ts};"
    expected = hmac.new(secret.encode(), manifest.encode(), hashlib.sha256).hexdigest()
    if not hmac.compare_digest(expected, digest.lower()):
        raise WebhookSignatureError("Firma inválida")
    return data_id
