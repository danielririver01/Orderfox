"""Receptor HTTP real en Flask; GET a MP simulado, PostgreSQL real."""

import hashlib
import hmac
from unittest.mock import Mock, patch

import pytest

from app.models import Customer, Order, OrderItem, Restaurant, db
from app.models.mp_connect import MPConnection, MPCredential
from app.services import marketplace_mp_common as common
from app.services import marketplace_payment_notifications as notifications

from . import test_payment_ledger as ledger

payment_case = ledger.payment_case
pytestmark = pytest.mark.integration
BASE = "/api/v1/marketplace/mp/payments/"
SECRET = "synthetic-webhook-secret"


@pytest.fixture
def notification_case(pg_app, payment_case, monkeypatch):
    for key, value in {
        "MP_CONNECT_REQUESTS_ENABLED": True,
        "MP_CONNECT_ENCRYPTION_KEY": "synthetic-encryption-at-least-32-characters",  # gitleaks:allow -- synthetic fixture
        "MP_CONNECT_CLIENT_ID": "123",
        "MP_CONNECT_CLIENT_SECRET": "synthetic-client-secret",
        "MP_CONNECT_REDIRECT_URI": "https://hub.example.test/api/v1/marketplace/merchant/mp/callback",
        "MP_CONNECT_WEBHOOK_SECRET": SECRET,
    }.items():
        monkeypatch.setitem(pg_app.config, key, value)
    with pg_app.app_context():
        order = db.session.get(Order, payment_case[1])
        store = db.session.get(Restaurant, order.restaurant_id)
        store.marketplace_enabled, store.marketplace_status = True, "approved"
        customer = Customer(name="Synthetic checkout customer", phone="3000000000")
        db.session.add(customer)
        db.session.flush()
        order.customer_id = customer.id
        credential = db.session.get(MPCredential, payment_case[0])
        credential.access_ciphertext = common.seal(
            "TEST-only-synthetic", common.context(store.id, credential.id, "access")
        )
        credential.refresh_ciphertext = common.seal(
            "synthetic-refresh", common.context(store.id, credential.id, "refresh")
        )
        db.session.add(
            MPConnection(
                restaurant_id=store.id,
                credential_id=credential.id,
                status="connected",
                generation=0,
                updated_at=common.now(),
            )
        )
        db.session.add(
            OrderItem(
                order_id=order.id,
                restaurant_id=store.id,
                product_name="Synthetic",
                product_price=100000,
                quantity=1,
                subtotal=100000,
            )
        )
        db.session.commit()
        customer_id = customer.id
        binding = notifications.register_binding(order.id, customer_id=customer_id)
        again = notifications.register_binding(order.id, customer_id=customer_id)
        assert binding == again
    return payment_case, binding, customer_id


def send(app, binding, payload, *, signature=True, body=None):
    request_id = "synthetic-request"
    manifest = f"id:{payload['id']};request-id:{request_id};ts:1742505638683;"
    signed = hmac.new(SECRET.encode(), manifest.encode(), hashlib.sha256).hexdigest()
    headers = {
        "X-Request-Id": request_id,
        "X-Signature": "ts=1742505638683,v1=" + signed,
    }
    if not signature:
        headers["X-Signature"] = "ts=1,v1=" + "0" * 64
    with app.test_client() as client:
        return client.post(
            BASE + binding + "/notifications",
            query_string={"data.id": payload["id"]},
            headers=headers,
            json=body or {"status": "untrusted-body"},
        )


def official(case, binding, **changes):
    return ledger.observation(case, metadata={"velzia_checkout_id": binding}, **changes)


def reply(payload):
    return Mock(status_code=200, json=Mock(return_value=payload))


def test_signed_http_fetches_authoritative_payment_and_replays_safely(
    pg_app, notification_case
):
    case, binding, _ = notification_case
    payload = official(case, binding)
    with patch("requests.get", return_value=reply(payload)) as provider:
        first = send(
            pg_app,
            binding,
            payload,
            body={"status": "refunded", "data": {"id": "999"}, "id": "forged-event"},
        )
        second = send(
            pg_app, binding, payload, body={"id": "different-untrusted-event"}
        )
    assert first.status_code == second.status_code == 200
    assert ledger.counts(pg_app, case[1]) == (1, 1, 3)
    assert provider.call_count == 2
    args, kwargs = provider.call_args
    assert args == (f"https://api.mercadopago.com/v1/payments/{payload['id']}",)
    assert kwargs["allow_redirects"] is False and kwargs["timeout"] == (5, 20)
    assert kwargs["headers"]["Authorization"] == "Bearer TEST-only-synthetic"
    assert first.headers["Referrer-Policy"] == "no-referrer"
    assert first.headers["Cache-Control"] == "no-store"
    assert "TEST-only-synthetic" not in first.get_data(as_text=True)


def test_invalid_signature_and_disabled_receiver_never_fetch(
    pg_app, notification_case, monkeypatch
):
    case, binding, _ = notification_case
    payload = official(case, binding)
    with patch("requests.get") as provider:
        assert send(pg_app, binding, payload, signature=False).status_code == 401
        monkeypatch.setitem(pg_app.config, "MP_CONNECT_REQUESTS_ENABLED", False)
        assert send(pg_app, binding, payload).status_code == 503
    provider.assert_not_called()
    assert ledger.counts(pg_app, case[1]) == (0, 0, 0)


@pytest.mark.parametrize(
    "change",
    [
        {"live_mode": True},
        {"collector_id": 999},
        {"transaction_amount": 1},
        {"metadata": {"velzia_checkout_id": "another"}},
        {"external_reference": "99999999"},
        {"id": "999"},
    ],
)
def test_foreign_or_mismatched_resource_is_not_acknowledged(
    pg_app, notification_case, change
):
    case, binding, _ = notification_case
    payload = official(case, binding)
    with patch("requests.get", return_value=reply({**payload, **change})):
        assert send(pg_app, binding, payload).status_code == 503
    assert ledger.counts(pg_app, case[1]) == (0, 0, 0)


def test_provider_failure_is_retryable_and_disconnect_keeps_old_binding(
    pg_app, notification_case
):
    case, binding, _ = notification_case
    payload = official(case, binding)
    with pg_app.app_context():
        credential = db.session.get(MPCredential, case[0])
        row = db.session.get(MPConnection, credential.restaurant_id)
        row.status = "disconnected"
        db.session.commit()
    with patch("requests.get", return_value=Mock(status_code=503)):
        assert send(pg_app, binding, payload).status_code == 503
    assert ledger.counts(pg_app, case[1]) == (0, 0, 0)
    with patch("requests.get", return_value=reply(payload)):
        assert send(pg_app, binding, payload).status_code == 200
    assert ledger.counts(pg_app, case[1]) == (1, 1, 3)


def test_binding_and_prepared_payload_belong_to_authenticated_customer(
    pg_app, notification_case
):
    case, binding, customer_id = notification_case
    with pg_app.app_context():
        with pytest.raises(ValueError):
            notifications.register_binding(case[1], customer_id=customer_id + 99999)
        payload = notifications.prepared_preference(
            binding, back_urls={"success": "https://go.example.test/result"}
        )
        assert payload["metadata"]["velzia_checkout_id"] == binding
        assert (
            payload["notification_url"]
            == "https://hub.example.test" + BASE + binding + "/notifications"
        )
        assert payload["marketplace_fee"] == 17700


@pytest.mark.parametrize("problem", ["cancelled", "expired", "inactive_customer"])
def test_no_new_preference_for_cancelled_expired_or_disabled_customer(
    pg_app, notification_case, problem
):
    from datetime import timedelta

    case, binding, customer_id = notification_case
    with pg_app.app_context():
        order = db.session.get(Order, case[1])
        if problem == "cancelled":
            order.status = "cancelled"
        elif problem == "expired":
            order.expires_at = common.now() - timedelta(seconds=1)
        else:
            db.session.get(Customer, customer_id).is_active = False
        db.session.commit()
        with pytest.raises(ValueError):
            notifications.register_binding(case[1], customer_id=customer_id)
        with pytest.raises(ValueError):
            notifications.prepared_preference(
                binding, back_urls={"success": "https://go.example.test/result"}
            )


def test_same_delivery_observes_latest_provider_state_not_body_event_id(
    pg_app, notification_case
):
    case, binding, _ = notification_case
    pending = official(case, binding, status="pending")
    approved = {
        **pending,
        "status": "approved",
        "date_last_updated": "2026-12-07T16:00:00Z",
    }
    with patch(
        "requests.get", side_effect=[reply(pending), reply(approved), reply(approved)]
    ):
        for _ in range(3):
            assert (
                send(
                    pg_app,
                    binding,
                    pending,
                    body={"id": "same-unsigned-delivery", "status": "rejected"},
                ).status_code
                == 200
            )
    assert ledger.counts(pg_app, case[1]) == (1, 2, 3)


def test_duplicate_query_and_unknown_binding_do_not_fetch(pg_app, notification_case):
    case, binding, _ = notification_case
    payload = official(case, binding)
    with patch("requests.get") as provider, pg_app.test_client() as client:
        result = client.post(
            BASE + binding + "/notifications",
            query_string=[("data.id", payload["id"]), ("data.id", "999")],
        )
        assert result.status_code == 400
        assert send(pg_app, "f" * 32, payload).status_code == 400
    provider.assert_not_called()


@pytest.mark.parametrize(
    "response",
    [
        Mock(status_code=302),
        Mock(status_code=200, json=Mock(side_effect=ValueError("synthetic"))),
    ],
)
def test_redirect_or_invalid_json_never_acknowledges_payment(
    pg_app, notification_case, response
):
    case, binding, _ = notification_case
    with patch("requests.get", return_value=response):
        assert send(pg_app, binding, official(case, binding)).status_code == 503
    assert ledger.counts(pg_app, case[1]) == (0, 0, 0)


@pytest.mark.parametrize("verb", ["UPDATE", "DELETE", "TRUNCATE"])
def test_checkout_binding_cannot_change_historical_credentials(
    pg_app, notification_case, verb
):
    from sqlalchemy import text
    from sqlalchemy.exc import DBAPIError

    _, binding, _ = notification_case
    statement = {
        "UPDATE": "UPDATE mp_payment_bindings SET created_at=created_at WHERE id=:id",
        "DELETE": "DELETE FROM mp_payment_bindings WHERE id=:id",
        "TRUNCATE": "TRUNCATE mp_payment_bindings CASCADE",
    }[verb]
    with pg_app.app_context():
        with pytest.raises(DBAPIError, match="are immutable") as error:
            db.session.execute(text(statement), {"id": binding})
            db.session.commit()
        assert error.value.orig.pgcode == "55000"
        db.session.rollback()
