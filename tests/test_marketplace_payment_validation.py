"""La notificación solo identifica el recurso; el pago se consulta aparte."""

import hashlib
import hmac

import pytest

from app.services.marketplace_payment_observation import PaymentError, cop, normalize
from app.services.marketplace_webhook_signature import (
    WebhookSignatureError,
    verify_signature,
)

SECRET = "synthetic-secret"
MANIFEST = "id:123;request-id:synthetic-id;ts:1742505638683;"
SIGNATURE = (
    "ts=1742505638683,v1="
    + hmac.new(SECRET.encode(), MANIFEST.encode(), hashlib.sha256).hexdigest()
)


def test_official_manifest_and_constant_time_signature():
    assert (
        verify_signature(
            data_id="123", request_id="synthetic-id", signature=SIGNATURE, secret=SECRET
        )
        == "123"
    )


@pytest.mark.parametrize(
    "changes",
    [
        {"data_id": "124"},
        {"request_id": "different"},
        {"secret": "wrong"},
        {"secret": ""},
        {"signature": SIGNATURE + ",ts=1"},
        {"signature": SIGNATURE + ",v1=" + "0" * 64},
        {"signature": SIGNATURE + ",extra=value"},
        {"signature": "ts=abc,v1=" + "a" * 64},
        {"signature": None},
        {"data_id": None},
        {"data_id": "123;ts:1"},
        {"request_id": "id;ts:1"},
    ],
)
def test_unsigned_tampered_or_ambiguous_signature_rejected(changes):
    values = {
        "data_id": "123",
        "request_id": "synthetic-id",
        "signature": SIGNATURE,
        "secret": SECRET,
        **changes,
    }
    with pytest.raises(WebhookSignatureError):
        verify_signature(**values)


@pytest.mark.parametrize(
    "value", [True, None, {}, "NaN", "Infinity", "1.01", -1, 2147483648]
)
def test_amount_is_finite_whole_cop(value):
    with pytest.raises(PaymentError):
        cop(value)


@pytest.mark.parametrize("value", [12000, "12000.00", 12000.0])
def test_amount_allows_json_decimal_without_rounding(value):
    assert cop(value) == 12000


def test_normalized_observation_discards_payer_and_card_data():
    value = {
        "id": 123,
        "external_reference": "45",
        "collector_id": 1234,
        "status": "approved",
        "live_mode": False,
        "currency_id": "COP",
        "transaction_amount": 10000,
        "transaction_amount_refunded": 0,
        "date_last_updated": "2026-12-07T12:00:00-05:00",
        "payer": {"email": "synthetic@example.invalid"},
        "card": {"number": "not-a-card"},
        "access_token": "not-a-token",
    }
    normalized, at, digest = normalize(value)
    assert set(normalized) == {
        "id",
        "order_id",
        "seller_id",
        "status",
        "amount",
        "refunded",
        "updated_at",
    }
    assert at.isoformat() == "2026-12-07T17:00:00+00:00"
    assert len(digest) == 64


@pytest.mark.parametrize("status", [[], {}])
def test_malformed_status_is_rejected_as_payment_error(status):
    with pytest.raises(PaymentError, match="Estado"):
        normalize(
            {
                "live_mode": False,
                "currency_id": "COP",
                "status": status,
                "date_last_updated": "2026-12-07T15:00:00Z",
            }
        )
