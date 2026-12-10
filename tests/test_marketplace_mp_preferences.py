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
        "init_point": "https://www.mercadopago.com.co/checkout/v1/redirect?pref_id=123-test",
        "sandbox_init_point": "https://sandbox.mercadopago.com.co/checkout/v1/redirect?pref_id=123-test",
    }
    return payload, body


def test_consistent_receipt_uses_init_point_for_test_users(frozen_payload):
    payload, body = frozen_payload
    receipt = _receipt(body, payload, 123)
    assert (
        receipt.preference_id == "123-test"
        and receipt.checkout_url == body["init_point"]
    )


def test_test_user_preference_may_report_live_mode(frozen_payload):
    payload, body = frozen_payload
    assert _receipt({**body, "live_mode": True}, payload, 123).preference_id == "123-test"


def test_sandbox_init_point_is_not_a_fallback(frozen_payload):
    payload, body = frozen_payload
    del body["init_point"]
    with pytest.raises(ValueError):
        _receipt(body, payload, 123)


def test_receipt_accepts_provider_millisecond_expiry(frozen_payload):
    payload, body = frozen_payload
    payload["expiration_date_to"] = "2026-12-10T16:43:38.528038-05:00"
    body["expiration_date_to"] = "2026-12-10T16:43:38.528-05:00"
    assert _receipt(body, payload, 123).preference_id == "123-test"


@pytest.mark.parametrize(
    "url",
    [
        "http://www.mercadopago.com.co/?pref_id=123-test",
        "https://www.mercadopago.com.co.evil.invalid/?pref_id=123-test",
        "https://mercadopago.com.co.evil.invalid/?pref_id=123-test",
        "https://www.mercadopago.com.ar/?pref_id=123-test",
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
    body["init_point"] = url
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
        {"live_mode": "yes"},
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
