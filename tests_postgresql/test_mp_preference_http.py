"""Contrato HTTP del checkout y trazabilidad preferencia → pago → libro."""

import uuid
from unittest.mock import Mock, patch

import pytest
from flask_jwt_extended import create_access_token
from sqlalchemy import text

from app.models import Customer, Order, OrderItem, db
from app.services import marketplace_mp_checkout as checkout

from . import test_mp_preferences as preferences
from . import test_payment_notifications as notifications

payment_case = preferences.payment_case
notification_case = preferences.notification_case
preference_case = preferences.preference_case
pytestmark = pytest.mark.integration


def headers(app, customer, key=None):
    with app.app_context():
        token = create_access_token(identity="customer:" + str(customer))
    return {
        "Authorization": "Bearer " + token,
        "Idempotency-Key": key or uuid.uuid4().hex,
    }


def test_http_preference_then_verified_webhook_is_the_only_source_of_payment(
    pg_app, preference_case
):
    case = preference_case
    path = f"/api/v1/marketplace/orders/{case[0][1]}/payment-preference"
    auth = headers(pg_app, case[2])
    with patch(
        "requests.post",
        side_effect=lambda url, **kw: preferences.provider_reply(kw["json"]),
    ) as provider:
        with pg_app.test_client() as client:
            created = client.post(path, headers=auth, json={})
            assert (
                created.status_code == 200 and created.json["data"]["status"] == "ready"
            )
            assert "TEST-only-synthetic" not in created.get_data(as_text=True)
            status = client.get(path, headers=auth)
            assert (
                status.json["data"]["status"] == "ready"
                and "checkout_url" not in status.json["data"]
            )
        assert notifications.ledger.counts(pg_app, case[0][1]) == (0, 0, 0)
        payload = notifications.official(case[0], case[1])
        with patch("requests.get", return_value=notifications.reply(payload)):
            assert notifications.send(pg_app, case[1], payload).status_code == 200
            assert notifications.send(pg_app, case[1], payload).status_code == 200
        with pg_app.test_client() as client:
            paid = client.get(path, headers=auth)
            assert paid.json["data"] == {
                "status": "payment_recorded",
                "payment_status": "approved",
                "environment": "sandbox",
            }
            assert (
                client.post(path, headers=auth, json={}).json["data"]["status"]
                == "payment_recorded"
            )
    assert provider.call_count == 1
    with pg_app.app_context():
        row = db.session.execute(
            text(
                "SELECT p.provider_preference_id,p.amount,p.marketplace_fee,"
                "count(l.id) FROM payments p JOIN ledger_entries l ON l.payment_id=p.id "
                "WHERE p.order_id=:id GROUP BY p.id"
            ),
            {"id": case[0][1]},
        ).one()
        assert tuple(row) == ("123-" + case[1], 105700, 17700, 3)


def test_http_other_customer_and_untrusted_financial_fields_cannot_create(
    pg_app, preference_case
):
    case = preference_case
    path = f"/api/v1/marketplace/orders/{case[0][1]}/payment-preference"
    with pg_app.app_context():
        other = Customer(name="Synthetic other buyer", phone="3000000000")
        db.session.add(other)
        db.session.commit()
        other_id = other.id
    with patch("requests.post") as provider, pg_app.test_client() as client:
        assert client.post(path).status_code == 401
        assert client.get(path).status_code == 401
        own = headers(pg_app, case[2])
        assert (
            client.post(
                path,
                headers=own,
                json={"total": 1, "customer_id": case[2], "credential_id": case[0][0]},
            ).status_code
            == 400
        )
        wrong = headers(pg_app, case[2] + 99999)
        assert client.post(path, headers=wrong, json={}).status_code == 401
        other_auth = headers(pg_app, other_id)
        assert client.post(path, headers=other_auth, json={}).status_code == 400
        assert client.get(path, headers=other_auth).status_code == 400
    provider.assert_not_called()


def test_definitive_rejection_requires_new_client_key_to_try_again(
    pg_app, preference_case
):
    first_key = uuid.uuid4().hex
    with patch("requests.post", return_value=Mock(status_code=400)) as provider:
        assert (
            preferences.begin(pg_app, preference_case, first_key)["status"] == "failed"
        )
        assert (
            preferences.begin(pg_app, preference_case, first_key)["status"] == "failed"
        )
    assert provider.call_count == 1
    with patch(
        "requests.post",
        side_effect=lambda url, **kw: preferences.provider_reply(kw["json"]),
    ) as provider:
        assert (
            preferences.begin(pg_app, preference_case, uuid.uuid4().hex)["status"]
            == "ready"
        )
    assert provider.call_count == 1


def test_same_client_key_cannot_be_reassigned_to_other_order(pg_app, preference_case):
    case = preference_case
    with pg_app.app_context():
        original = db.session.get(Order, case[0][1])
        other = Order(
            restaurant_id=original.restaurant_id,
            customer_id=case[2],
            channel="marketplace",
            order_number="OTHER-SYNTHETIC",
            total=original.total,
            delivery_fee=original.delivery_fee,
            commission_percent=original.commission_percent,
            commission_amount=original.commission_amount,
            delivery_address_snapshot=original.delivery_address_snapshot,
        )
        db.session.add(other)
        db.session.flush()
        db.session.add(
            OrderItem(
                order_id=other.id,
                restaurant_id=other.restaurant_id,
                product_name="Synthetic",
                product_price=100000,
                quantity=1,
                subtotal=100000,
            )
        )
        db.session.commit()
        other_id = other.id
    key = uuid.uuid4().hex
    with patch(
        "requests.post",
        side_effect=lambda url, **kw: preferences.provider_reply(kw["json"]),
    ) as provider:
        assert preferences.begin(pg_app, case, key)["status"] == "ready"
        with pg_app.app_context(), pytest.raises(checkout.PreferenceConflict):
            checkout.begin(other_id, customer_id=case[2], idempotency_key=key)
    assert provider.call_count == 1


@pytest.mark.parametrize(
    "statement,message",
    [
        (
            "UPDATE mp_preference_attempts SET request_payload='{}'",
            "claim is immutable",
        ),
        (
            "UPDATE mp_preference_attempts SET status='processing',finished_at=NULL",
            "requires explicit recovery",
        ),
        ("DELETE FROM mp_preference_attempts", "are immutable"),
        ("TRUNCATE mp_preference_attempts CASCADE", "are immutable"),
    ],
)
def test_preference_claim_and_result_cannot_be_rewritten(
    pg_app, preference_case, statement, message
):
    from sqlalchemy.exc import DBAPIError

    with patch(
        "requests.post",
        side_effect=lambda url, **kw: preferences.provider_reply(kw["json"]),
    ):
        preferences.begin(pg_app, preference_case, uuid.uuid4().hex)
    with pg_app.app_context():
        # El filtro en UPDATE/DELETE evita que casos anteriores influyan en el error.
        if statement.startswith(("UPDATE", "DELETE")):
            statement += " WHERE order_id=:id"
        with pytest.raises(DBAPIError, match=message) as failure:
            db.session.execute(text(statement), {"id": preference_case[0][1]})
            db.session.commit()
        assert failure.value.orig.pgcode == "55000"
        db.session.rollback()
