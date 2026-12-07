"""Credenciales solo servidor, recibo coherente y URL estrictamente sandbox."""

from copy import deepcopy
from unittest.mock import patch

import pytest
from flask_jwt_extended import create_access_token

from app.services.marketplace_mp_preference_client import _receipt


@pytest.fixture
def frozen_payload():
    payload = {
        "external_reference": "42",
        "metadata": {"velzia_checkout_id": "a" * 32},
        "marketplace_fee": 17700,
        "items": [
            {
                "title": "Synthetic",
                "quantity": 1,
                "unit_price": 100000,
                "currency_id": "COP",
            },
            {
                "title": "Domicilio",
                "quantity": 1,
                "unit_price": 5700,
                "currency_id": "COP",
            },
        ],
        "expiration_date_to": "2026-12-08T15:00:00+00:00",
    }
    body = {
        **deepcopy(payload),
        "collector_id": 123,
        "id": "123-test",
        "expires": True,
        "sandbox_init_point": "https://sandbox.mercadopago.com.co/checkout/v1/redirect?pref_id=123-test",
    }
    return payload, body


def test_consistent_sandbox_receipt_is_accepted(frozen_payload):
    payload, body = frozen_payload
    receipt = _receipt(body, payload, 123)
    assert (
        receipt.preference_id == "123-test"
        and receipt.checkout_url == body["sandbox_init_point"]
    )


@pytest.mark.parametrize(
    "url",
    [
        "http://sandbox.mercadopago.com.co/?pref_id=123-test",
        "https://www.mercadopago.com.co/?pref_id=123-test",
        "https://sandbox.mercadopago.com.co.evil.invalid/?pref_id=123-test",
        "https://user:secret@sandbox.mercadopago.com.co/?pref_id=123-test",
        "https://sandbox.mercadopago.com.co:8443/?pref_id=123-test",
        "https://sandbox.mercadopago.com.co/?pref_id=123-test&pref_id=other",
        "https://sandbox.mercadopago.com.co/?pref_id=other",
        "https://sandbox.mercadopago.com.co/?pref_id=123-test#untrusted",
        "https://sandbox.mercadopago.com.co/\n?pref_id=123-test",
        None,
    ],
)
def test_unsafe_or_ambiguous_checkout_url_rejected(frozen_payload, url):
    payload, body = frozen_payload
    body["sandbox_init_point"] = url
    with pytest.raises(ValueError):
        _receipt(body, payload, 123)


@pytest.mark.parametrize(
    "change",
    [
        {"marketplace_fee": 1},
        {"collector_id": True},
        {"collector_id": 124},
        {"external_reference": "another"},
        {"metadata": {}},
        {"items": []},
        {"expires": False},
        {"expiration_date_to": "2026-12-09T15:00:00Z"},
        {"live_mode": True},
        {"preference_expired": True},
    ],
)
def test_receipt_must_correspond_to_frozen_request(frozen_payload, change):
    payload, body = frozen_payload
    with pytest.raises(ValueError):
        _receipt({**body, **change}, payload, 123)


@pytest.mark.parametrize("method", ["get", "post"])
def test_preference_api_requires_customer_session(client, db, method):
    with patch("requests.post") as provider:
        result = getattr(client, method)(
            "/api/v1/marketplace/orders/1/payment-preference"
        )
    assert result.status_code == 401 and result.headers["Cache-Control"] == "no-store"
    provider.assert_not_called()


def test_staff_token_is_not_customer_authorization(client, sample_user):
    auth = {
        "Authorization": "Bearer " + create_access_token(identity=str(sample_user.id))
    }
    with patch("requests.post") as provider:
        assert (
            client.post(
                "/api/v1/marketplace/orders/1/payment-preference", headers=auth
            ).status_code
            == 401
        )
    provider.assert_not_called()
