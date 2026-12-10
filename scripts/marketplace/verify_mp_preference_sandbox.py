"""Verifica de verdad, contra el sandbox de MP, el contrato de preferencia.

No crea pedidos ni cobra: envía una preferencia de prueba con el token de la
cuenta de prueba y valida la respuesta con el MISMO validador que usa el
checkout del marketplace (`_receipt`). No imprime credenciales.

Variables (solo para ejecución manual):
  MP_TEST_ACCESS_TOKEN   token de la cuenta de prueba (obligatorio)
  MP_TEST_SELLER_ID      collector_id esperado (obligatorio)
  MP_TEST_PUBLIC_BASE    origen HTTPS de pruebas (obligatorio)
"""

import json
import os
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

import requests

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from app.services.marketplace_mp_preference_client import _receipt  # noqa: E402

CHECKOUT_ID = "0" * 32
ORDER_ID = 999999


def diagnose(received, body, seller_id):
    """Nombra las condiciones del validador que no se cumplen (sin secretos)."""
    from urllib.parse import parse_qs, urlsplit

    failed = []
    url = received.get("sandbox_init_point")
    try:
        parsed = urlsplit(str(url))
        query = parse_qs(parsed.query)
    except ValueError:
        parsed, query = None, {}
    if received.get("collector_id") != seller_id:
        failed.append("collector_id")
    if received.get("external_reference") != body["external_reference"]:
        failed.append("external_reference")
    if received.get("marketplace_fee") != body["marketplace_fee"]:
        failed.append("marketplace_fee")
    if (received.get("metadata") or {}).get("velzia_checkout_id") != CHECKOUT_ID:
        failed.append("metadata.velzia_checkout_id")
    if received.get("live_mode") is not None and received.get("live_mode") is not False:
        failed.append("live_mode")
    if received.get("preference_expired") not in (None, False):
        failed.append("preference_expired")
    if received.get("expires") is not True:
        failed.append("expires")
    try:
        same_expiry = datetime.fromisoformat(
            str(received.get("expiration_date_to")).replace("Z", "+00:00")
        ) == datetime.fromisoformat(body["expiration_date_to"])
    except ValueError:
        same_expiry = False
    if not same_expiry:
        failed.append("expiration_date_to")
    if parsed is None or parsed.hostname not in (
        "sandbox.mercadopago.com",
        "sandbox.mercadopago.com.co",
    ):
        failed.append("sandbox_host")
    elif query.get("pref_id") != [received.get("id")]:
        failed.append("sandbox_pref_id")
    items = received.get("items") or []
    if len(items) != len(body["items"]):
        failed.append("items.length")
    else:
        for index, (got, want) in enumerate(zip(items, body["items"])):
            if got.get("quantity") != want["quantity"]:
                failed.append(f"items[{index}].quantity")
            if got.get("currency_id") != want["currency_id"]:
                failed.append(f"items[{index}].currency_id")
            if got.get("unit_price") != want["unit_price"]:
                failed.append(f"items[{index}].unit_price")
    return {
        "failed": failed,
        "collector_id": received.get("collector_id"),
        "marketplace_fee": received.get("marketplace_fee"),
        "external_reference": received.get("external_reference"),
        "metadata_keys": sorted((received.get("metadata") or {}).keys()),
        "expiration_date_to": received.get("expiration_date_to"),
        "sandbox_host": getattr(parsed, "hostname", None),
        "sandbox_query_keys": sorted(query.keys()),
        "items": [
            {key: item.get(key) for key in ("quantity", "currency_id", "unit_price")}
            for item in items
            if isinstance(item, dict)
        ],
    }


def payload(base):
    created = datetime.now(timezone.utc).replace(microsecond=0) - timedelta(minutes=5)
    expiry = created + timedelta(hours=1, minutes=5)
    return {
        "items": [
            {
                "title": "Pedido QA sandbox",
                "quantity": 1,
                "unit_price": 10000,
                "currency_id": "COP",
            }
        ],
        "marketplace_fee": 1200,
        "external_reference": str(ORDER_ID),
        "statement_descriptor": "VELZIA",
        "binary_mode": True,
        "back_urls": {
            "success": base + "/checkout/success",
            "pending": base + "/checkout/pending",
            "failure": base + "/checkout/failure",
        },
        "auto_return": "approved",
        "metadata": {
            "order_id": ORDER_ID,
            "configuration_id": None,
            "commission_rule_id": None,
            "delivery_charged_cop": 0,
            "velzia_checkout_id": CHECKOUT_ID,
        },
        "notification_url": base
        + "/api/v1/marketplace/mp/payments/"
        + CHECKOUT_ID
        + "/notifications",
        "expires": True,
        "expiration_date_from": created.isoformat(),
        "expiration_date_to": expiry.isoformat(),
    }


def main():
    token = os.environ.get("MP_TEST_ACCESS_TOKEN", "")
    seller = os.environ.get("MP_TEST_SELLER_ID", "")
    base = os.environ.get("MP_TEST_PUBLIC_BASE", "")
    if not token or not seller or not base:
        print(json.dumps({"error": "missing_environment"}))
        return 2
    body = payload(base)
    response = requests.post(
        "https://api.mercadopago.com/checkout/preferences",
        json=body,
        headers={"Authorization": "Bearer " + token},
        timeout=(10, 30),
        allow_redirects=False,
    )
    result = {"http_status": response.status_code}
    if response.status_code != 201:
        try:
            data = response.json()
            result["provider_error"] = data.get("error")
            result["provider_status"] = data.get("status")
            result["cause_keys"] = [
                item.get("code")
                for item in (data.get("cause") or [])
                if isinstance(item, dict)
            ]
        except ValueError:
            result["provider_body"] = "not_json"
        print(json.dumps(result, ensure_ascii=True))
        return 1
    received = response.json()
    try:
        receipt = _receipt(received, body, int(seller))
    except (ValueError, KeyError, TypeError) as error:
        result["receipt"] = "rejected"
        result["reason"] = type(error).__name__
        result["diagnosis"] = diagnose(received, body, int(seller))
        print(json.dumps(result, ensure_ascii=True, default=str))
        return 1
    result.update(
        {
            "receipt": "accepted",
            "preference_id": receipt.preference_id,
            "checkout_host": receipt.checkout_url.split("/")[2],
            "expired": receipt.expired,
        }
    )
    print(json.dumps(result, ensure_ascii=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
