"""Creación de preferencias: persistencia real y solo POST externo simulado."""

import threading
import uuid
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
from unittest.mock import Mock, patch

import pytest
import requests
from sqlalchemy import text

from app.models import db
from app.models.mp_connect import MPConnection, MPCredential
from app.services import marketplace_mp_checkout as checkout

from . import test_payment_notifications as notifications

payment_case = notifications.payment_case
notification_case = notifications.notification_case
pytestmark = pytest.mark.integration


@pytest.fixture
def preference_case(pg_app, notification_case, monkeypatch):
    for result in ("SUCCESS", "PENDING", "FAILURE"):
        monkeypatch.setitem(
            pg_app.config,
            "MP_CONNECT_CHECKOUT_" + result + "_URL",
            "https://go.example.test/" + result.lower(),
        )
    return notification_case


def provider_reply(payload, **changes):
    identifier = "123-" + payload["metadata"]["velzia_checkout_id"]
    return Mock(
        status_code=201,
        json=Mock(
            return_value={
                "id": identifier,
                "collector_id": 123,
                "items": payload["items"],
                "external_reference": payload["external_reference"],
                "marketplace_fee": payload["marketplace_fee"],
                "metadata": payload["metadata"],
                "init_point": "https://www.mercadopago.com.co/checkout/v1/redirect?pref_id="
                + identifier,
                "expires": True,
                "expiration_date_to": payload["expiration_date_to"],
                **changes,
            }
        ),
    )


def begin(app, case, key):
    with app.app_context():
        return checkout.begin(case[0][1], customer_id=case[2], idempotency_key=key)


def test_creation_claim_is_durable_before_post_and_replays_return_same_url(
    pg_app, preference_case
):
    case = preference_case

    def post(url, **kwargs):
        assert url == "https://api.mercadopago.com/checkout/preferences"
        assert kwargs["headers"]["Authorization"] == "Bearer TEST-only-synthetic"
        assert kwargs["allow_redirects"] is False and kwargs["timeout"] == (5, 20)
        with db.engine.connect() as observer:
            row = observer.execute(
                text(
                    "SELECT status,request_payload FROM mp_preference_attempts WHERE order_id=:id"
                ),
                {"id": case[0][1]},
            ).one()
            assert row[0] == "processing"
            assert row[1] == kwargs["json"]
            assert "TEST-only-synthetic" not in str(row[1])
        return provider_reply(kwargs["json"])

    key = uuid.uuid4().hex
    with patch("requests.post", side_effect=post) as provider:
        first = begin(pg_app, case, key)
        repeated = begin(pg_app, case, key)
        new_key = begin(pg_app, case, uuid.uuid4().hex)
    assert first == repeated == new_key
    assert first["status"] == "ready" and first["environment"] == "sandbox"
    assert first["checkout_url"].startswith("https://www.mercadopago.com.co/")
    assert provider.call_count == 1
    with pg_app.app_context():
        row = db.session.execute(
            text(
                "SELECT status,request_payload FROM mp_preference_attempts WHERE order_id=:id"
            ),
            {"id": case[0][1]},
        ).one()
        assert row[0] == "ready"
        assert row[1]["marketplace_fee"] == 17700
        assert row[1]["metadata"]["velzia_checkout_id"] == case[1]


def test_two_requests_overlapping_during_provider_call_send_one_post(
    pg_app, preference_case
):
    entered, release = threading.Event(), threading.Event()

    def post(url, **kwargs):
        entered.set()
        assert release.wait(10)
        return provider_reply(kwargs["json"])

    with (
        patch("requests.post", side_effect=post) as provider,
        ThreadPoolExecutor(max_workers=1) as pool,
    ):
        future = pool.submit(begin, pg_app, preference_case, uuid.uuid4().hex)
        try:
            assert entered.wait(10)
            second = begin(pg_app, preference_case, uuid.uuid4().hex)
            assert second["status"] == "processing" and "checkout_url" not in second
        finally:
            release.set()
        assert future.result(timeout=10)["status"] == "ready"
    assert provider.call_count == 1


@pytest.mark.parametrize(
    "failure",
    [
        requests.Timeout("synthetic timeout"),
        Mock(status_code=503),
        Mock(status_code=302),
        Mock(status_code=201, json=Mock(side_effect=ValueError("synthetic"))),
    ],
)
def test_uncertain_post_is_never_automatically_repeated(
    pg_app, preference_case, failure
):
    with patch(
        "requests.post",
        side_effect=failure if isinstance(failure, Exception) else None,
        return_value=failure,
    ) as provider:
        first = begin(pg_app, preference_case, uuid.uuid4().hex)
        second = begin(pg_app, preference_case, uuid.uuid4().hex)
    assert first["status"] == second["status"] == "uncertain"
    assert "checkout_url" not in first and provider.call_count == 1


@pytest.mark.parametrize(
    "change",
    [
        {"collector_id": 999},
        {"marketplace_fee": 1},
        {"metadata": {}},
        {"external_reference": "99999"},
        {
            "init_point": "https://www.mercadopago.com.co.attacker.invalid/?pref_id=123-synthetic-preference"
        },
        {"init_point": "https://www.mercadopago.com.co/?pref_id=another"},
        {"live_mode": "yes"},
    ],
)
def test_invalid_receipt_is_not_released_as_checkout(pg_app, preference_case, change):
    def post(url, **kwargs):
        return provider_reply(kwargs["json"], **change)

    with patch("requests.post", side_effect=post) as provider:
        result = begin(pg_app, preference_case, uuid.uuid4().hex)
        assert result["status"] == "uncertain" and "checkout_url" not in result
        assert begin(pg_app, preference_case, uuid.uuid4().hex)["status"] == "uncertain"
    assert provider.call_count == 1


def test_disconnect_in_flight_suppresses_checkout_and_keeps_attempt(
    pg_app, preference_case
):
    def post(url, **kwargs):
        with pg_app.app_context():
            credential = db.session.get(MPCredential, preference_case[0][0])
            connection = db.session.get(MPConnection, credential.restaurant_id)
            connection.status = "disconnected"
            db.session.commit()
        return provider_reply(kwargs["json"])

    with patch("requests.post", side_effect=post):
        result = begin(pg_app, preference_case, uuid.uuid4().hex)
    assert result["status"] == "blocked" and "checkout_url" not in result
    with pg_app.app_context():
        assert (
            db.session.execute(
                text(
                    "SELECT provider_preference_id FROM mp_preference_attempts WHERE order_id=:id"
                ),
                {"id": preference_case[0][1]},
            ).scalar_one()
            == "123-" + preference_case[1]
        )


def test_failure_after_post_never_reopens_claim(pg_app, preference_case, monkeypatch):
    original = checkout._finalize

    def fail(*args, **kwargs):
        raise RuntimeError("synthetic final SQL failure")

    with patch(
        "requests.post", side_effect=lambda url, **kw: provider_reply(kw["json"])
    ) as provider:
        monkeypatch.setattr(checkout, "_finalize", fail)
        with pytest.raises(RuntimeError):
            begin(pg_app, preference_case, uuid.uuid4().hex)
        monkeypatch.setattr(checkout, "_finalize", original)
        assert (
            begin(pg_app, preference_case, uuid.uuid4().hex)["status"] == "processing"
        )
    assert provider.call_count == 1


def test_paid_order_and_other_customer_cannot_create_new_preference(
    pg_app, preference_case
):
    from .test_payment_ledger import ingest, observation

    case = preference_case
    with patch("requests.post") as provider:
        with pg_app.app_context(), pytest.raises(ValueError):
            checkout.begin(
                case[0][1],
                customer_id=case[2] + 99999,
                idempotency_key=uuid.uuid4().hex,
            )
        ingest(pg_app, case[0], observation(case[0]), "synthetic-paid")
        result = begin(pg_app, case, uuid.uuid4().hex)
        assert result["status"] == "payment_recorded"
    provider.assert_not_called()


def test_preference_starts_active_against_provider_clock(pg_app, preference_case):
    captured = {}

    def post(url, **kwargs):
        captured["payload"] = kwargs["json"]
        return provider_reply(kwargs["json"])

    with patch("requests.post", side_effect=post):
        result = begin(pg_app, preference_case, uuid.uuid4().hex)
    assert result["status"] == "ready"
    payload = captured["payload"]
    start = datetime.fromisoformat(payload["expiration_date_from"])
    end = datetime.fromisoformat(payload["expiration_date_to"])
    # MP devuelve preference_expired=true si la vigencia aún no empezó.
    assert start < end
    assert datetime.now(timezone.utc) - start >= timedelta(minutes=4)


def test_order_amount_changed_in_flight_never_releases_stale_checkout(
    pg_app, preference_case
):
    from app.models import Order

    def post(url, **kwargs):
        with pg_app.app_context():
            order = db.session.get(Order, preference_case[0][1])
            order.total += 1
            db.session.commit()
        return provider_reply(kwargs["json"])

    with patch("requests.post", side_effect=post):
        result = begin(pg_app, preference_case, uuid.uuid4().hex)
    assert result["status"] == "blocked" and "checkout_url" not in result
