"""POST /checkout/preferences solo sandbox, sin reintentos automáticos."""

import re
from dataclasses import dataclass
from datetime import datetime
from urllib.parse import parse_qs, urlsplit

import requests

from app.services import marketplace_mp_common as common
from app.services.marketplace_mp_client import MPConnectError
from app.services.marketplace_payment_observation import cop


@dataclass(frozen=True)
class PreferenceReceipt:
    preference_id: str
    checkout_url: str
    expired: bool = False


def _receipt(body, payload, seller_id, *, allow_expired=False):
    if not isinstance(body, dict):
        raise TypeError("Invalid receipt")
    identifier = body.get("id")
    # Vendedor y comprador son usuarios de prueba: se abre `init_point`.
    url = body.get("init_point")
    if (
        not isinstance(identifier, str)
        or not re.fullmatch(r"[A-Za-z0-9_-]{1,100}", identifier)
        or not isinstance(url, str)
        or not 1 <= len(url) <= 2048
        or any(not 33 <= ord(c) <= 126 for c in url)
    ):
        raise ValueError("Invalid preference URL")
    parsed = urlsplit(url)
    if (
        parsed.scheme != "https"
        or parsed.hostname
        not in {"www.mercadopago.com.co", "sandbox.mercadopago.com", "sandbox.mercadopago.com.co"}
        or parsed.port not in (None, 443)
        or parsed.username
        or parsed.password
        or parsed.fragment
        or parse_qs(parsed.query).get("pref_id") != [identifier]
    ):
        raise ValueError("Unsafe sandbox URL")
    if (
        type(body.get("collector_id")) is not int
        or body["collector_id"] != seller_id
        or body.get("external_reference") != payload["external_reference"]
        or cop(body.get("marketplace_fee")) != payload["marketplace_fee"]
        or not isinstance(body.get("metadata"), dict)
        or body["metadata"].get("velzia_checkout_id")
        != payload["metadata"]["velzia_checkout_id"]
        or body.get("live_mode") not in (None, True, False)
        or type(body.get("preference_expired", False)) is not bool
        or (body.get("preference_expired", False) and not allow_expired)
        or body.get("expires") is not True
        or abs(
            (
                datetime.fromisoformat(body["expiration_date_to"].replace("Z", "+00:00"))
                - datetime.fromisoformat(payload["expiration_date_to"])
            ).total_seconds()
        ) > 1
    ):
        raise ValueError("Preference does not match the frozen request")
    rows = body.get("items")
    if not isinstance(rows, list) or len(rows) != len(payload["items"]):
        raise ValueError("Invalid preference items")
    for received, expected in zip(rows, payload["items"], strict=True):
        if (
            not isinstance(received, dict)
            or type(received.get("quantity")) is not int
            or received["quantity"] != expected["quantity"]
            or received.get("currency_id") != "COP"
            or cop(received.get("unit_price")) != expected["unit_price"]
        ):
            raise ValueError("Preference items changed")
    return PreferenceReceipt(identifier, url, body.get("preference_expired", False))


class MPPreferenceClient:
    URL = "https://api.mercadopago.com/checkout/preferences"

    def create(self, payload, tokens):
        common.enabled()
        try:
            response = requests.post(
                self.URL,
                json=payload,
                headers={"Authorization": "Bearer " + tokens.access_token},
                timeout=(5, 20),
                allow_redirects=False,
            )
            if response.status_code != 201:
                raise MPConnectError(
                    "No se confirmó la creación de la preferencia",
                    uncertain=response.status_code not in {400, 401, 403, 404, 422},
                )
            body = response.json()
            return _receipt(body, payload, tokens.seller_id)
        except (
            requests.RequestException,
            ValueError,
            KeyError,
            TypeError,
            AttributeError,
        ):
            raise MPConnectError(
                "Creación de preferencia incierta; no repetir el POST", uncertain=True
            ) from None
