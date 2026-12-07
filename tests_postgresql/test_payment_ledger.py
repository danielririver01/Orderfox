"""VLZ-59: requisitos de dinero con PostgreSQL real y proveedor sintético."""

import uuid
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone

import pytest
from sqlalchemy import text

from app.models import Order, Restaurant, db
from app.models.mp_connect import MPCredential
from app.services import marketplace_payment_service as service

pytestmark = pytest.mark.integration


@pytest.fixture
def payment_case(pg_app):
    with pg_app.app_context():
        store = Restaurant(
            name="Synthetic ledger merchant",
            slug="ledger-" + uuid.uuid4().hex,
            whatsapp_phone="3000000000",
        )
        db.session.add(store)
        db.session.flush()
        credential = MPCredential(
            id=uuid.uuid4().hex,
            restaurant_id=store.id,
            seller_id=123,
            access_ciphertext=b"not-a-real-token",
            refresh_ciphertext=b"not-real",
            scopes="read write",
            expires_at=datetime.now(timezone.utc) + timedelta(hours=1),
            created_at=datetime.now(timezone.utc),
            refresh_state="ready",
        )
        order = Order(
            restaurant_id=store.id,
            order_number="SYNTHETIC",
            total=105700,
            channel="marketplace",
            delivery_fee=5700,
            commission_percent=12,
            commission_amount=12000,
            tip=0,
            service_fee=0,
            delivery_address_snapshot={"commission": {"marketplace_fee": 17700}},
        )
        db.session.add_all([credential, order])
        db.session.commit()
        return credential.id, order.id


def observation(case, **changes):
    return {
        "id": str(uuid.uuid4().int)[:18],
        "external_reference": str(case[1]),
        "collector_id": 123,
        "currency_id": "COP",
        "live_mode": False,
        "transaction_amount": 105700,
        "transaction_amount_refunded": 0,
        "status": "approved",
        "date_last_updated": "2026-12-07T15:00:00Z",
        **changes,
    }


def ingest(app, case, payload, event_id):
    with app.app_context():
        return service.record_verified_event(case[0], case[0] + ":" + event_id, payload)


def counts(app, order_id):
    with app.app_context():
        return tuple(
            db.session.execute(
                text(f"SELECT count(*) FROM {table} WHERE order_id=:id"),
                {"id": order_id},
            ).scalar_one()
            for table in ("payments", "payment_events", "ledger_entries")
        )


def test_duplicate_event_is_noop_and_each_peso_has_a_source(pg_app, payment_case):
    payload = observation(payment_case)
    first = ingest(pg_app, payment_case, payload, "same-event")
    assert ingest(pg_app, payment_case, payload, "same-event") == first
    assert counts(pg_app, payment_case[1]) == (1, 1, 3)
    with pg_app.app_context():
        rows = db.session.execute(
            text("SELECT kind,amount FROM ledger_entries WHERE order_id=:id"),
            {"id": payment_case[1]},
        ).all()
        assert dict(rows) == {
            "merchant_sale": 100000,
            "platform_fee": 12000,
            "delivery_fund": 5700,
        }
        actors = db.session.execute(
            text(
                "SELECT l.kind,l.actor,l.actor_id,p.restaurant_id FROM ledger_entries l "
                "JOIN payments p ON p.id=l.payment_id WHERE l.order_id=:id"
            ),
            {"id": payment_case[1]},
        ).all()
        assert len(actors) == 3
        for kind, actor, actor_id, store_id in actors:
            assert (actor, actor_id) == (
                ("merchant", store_id)
                if kind == "merchant_sale"
                else ("platform", None)
            )
        # La venta es informativa bruta; la participación neta es 100000 - 12000.
        payment = db.session.execute(
            text("SELECT amount,marketplace_fee FROM payments WHERE order_id=:id"),
            {"id": payment_case[1]},
        ).one()
        assert tuple(payment) == (105700, 17700)


def test_concurrent_replays_and_different_events_do_not_duplicate_ledger(
    pg_app, payment_case
):
    payload = observation(payment_case)
    with ThreadPoolExecutor(max_workers=2) as pool:
        result = list(
            pool.map(
                lambda _: ingest(pg_app, payment_case, payload, "replay"), range(2)
            )
        )
    assert result[0] == result[1]
    ingest(pg_app, payment_case, payload, "another-delivery")
    assert counts(pg_app, payment_case[1]) == (1, 2, 3)


def test_one_approved_payment_per_order_even_concurrently(pg_app, payment_case):
    payloads = [observation(payment_case), observation(payment_case)]

    def pay(i):
        try:
            return ingest(pg_app, payment_case, payloads[i], str(i))
        except service.PaymentError:
            return "conflict"

    with ThreadPoolExecutor(max_workers=2) as pool:
        result = list(pool.map(pay, range(2)))
    assert result.count("conflict") == 1
    assert counts(pg_app, payment_case[1]) == (1, 1, 3)


@pytest.mark.parametrize(
    "changes",
    [
        {"collector_id": 999},
        {"live_mode": True},
        {"currency_id": "USD"},
        {"transaction_amount": 105699},
        {"transaction_amount": True},
        {"transaction_amount": "105700.01"},
        {"external_reference": "99999999"},
        {"date_last_updated": "2026-12-07"},
        {"status": "unknown"},
        {"transaction_amount_refunded": 1},
    ],
)
def test_invalid_or_foreign_observation_has_no_effect(pg_app, payment_case, changes):
    with pytest.raises(service.PaymentError):
        ingest(pg_app, payment_case, observation(payment_case, **changes), "bad")
    assert counts(pg_app, payment_case[1]) == (0, 0, 0)


def test_old_event_cannot_regress_payment_and_new_event_collision_fails(
    pg_app, payment_case
):
    payload = observation(payment_case)
    ingest(pg_app, payment_case, payload, "approved")
    older = {
        **payload,
        "status": "pending",
        "date_last_updated": "2026-12-07T14:00:00Z",
    }
    ingest(pg_app, payment_case, older, "late")
    with pytest.raises(service.PaymentError):
        ingest(pg_app, payment_case, older, "approved")
    assert counts(pg_app, payment_case[1]) == (1, 2, 3)
    with pg_app.app_context():
        assert (
            db.session.execute(
                text("SELECT status FROM payments WHERE order_id=:id"),
                {"id": payment_case[1]},
            ).scalar_one()
            == "approved"
        )


def test_full_refund_appends_exact_reversals_once_and_keeps_approval_claim(
    pg_app, payment_case
):
    payload = observation(payment_case)
    ingest(pg_app, payment_case, payload, "approved")
    refunded = {
        **payload,
        "status": "refunded",
        "transaction_amount_refunded": 105700,
        "date_last_updated": "2026-12-07T16:00:00Z",
    }
    ingest(pg_app, payment_case, refunded, "refund")
    ingest(pg_app, payment_case, refunded, "refund-again")
    assert counts(pg_app, payment_case[1]) == (1, 3, 6)
    with pg_app.app_context():
        assert (
            db.session.execute(
                text("SELECT sum(amount) FROM ledger_entries WHERE order_id=:id"),
                {"id": payment_case[1]},
            ).scalar_one()
            == 0
        )
        assert (
            db.session.execute(
                text(
                    "SELECT count(*) FROM ledger_entries r JOIN ledger_entries o "
                    "ON r.reversal_of=o.id WHERE r.order_id=:id "
                    "AND r.amount=-o.amount AND r.payment_id=o.payment_id"
                ),
                {"id": payment_case[1]},
            ).scalar_one()
            == 3
        )
    with pytest.raises(service.PaymentError):
        ingest(pg_app, payment_case, observation(payment_case), "second-charge")


@pytest.mark.parametrize("table", ["ledger_entries", "payment_events"])
@pytest.mark.parametrize("verb", ["UPDATE", "DELETE", "TRUNCATE"])
def test_database_blocks_history_mutation(pg_app, payment_case, table, verb):
    ingest(pg_app, payment_case, observation(payment_case), "approved")
    statement = {
        "UPDATE": f"UPDATE {table} SET id=id",
        "DELETE": f"DELETE FROM {table}",
        "TRUNCATE": f"TRUNCATE {table} CASCADE",
    }[verb]
    with pg_app.app_context():
        from sqlalchemy.exc import DBAPIError

        with pytest.raises(DBAPIError, match="are immutable") as immutable_error:
            db.session.execute(text(statement))
            db.session.commit()
        assert immutable_error.value.orig.pgcode == "55000"
        db.session.rollback()
    assert counts(pg_app, payment_case[1]) == (1, 1, 3)


def test_failure_while_writing_ledger_rolls_back_everything(
    pg_app, payment_case, monkeypatch
):
    def fail(*args, **kwargs):
        raise RuntimeError("synthetic write failure")

    monkeypatch.setattr(service, "append_approval", fail)
    with pytest.raises(RuntimeError):
        ingest(pg_app, payment_case, observation(payment_case), "will-retry")
    assert counts(pg_app, payment_case[1]) == (0, 0, 0)


def test_free_delivery_has_no_delivery_fund_and_failed_attempt_can_retry(
    pg_app, payment_case
):
    with pg_app.app_context():
        order = db.session.get(Order, payment_case[1])
        order.total, order.delivery_fee = 100000, 0
        order.delivery_address_snapshot = {"commission": {"marketplace_fee": 12000}}
        db.session.commit()
    failed = observation(payment_case, status="rejected", transaction_amount=100000)
    ingest(pg_app, payment_case, failed, "rejected")
    assert counts(pg_app, payment_case[1]) == (1, 1, 0)
    approved = observation(payment_case, transaction_amount=100000)
    ingest(pg_app, payment_case, approved, "retry")
    assert counts(pg_app, payment_case[1]) == (2, 2, 2)
    with pg_app.app_context():
        assert dict(
            db.session.execute(
                text("SELECT kind,amount FROM ledger_entries WHERE order_id=:id"),
                {"id": payment_case[1]},
            ).all()
        ) == {"merchant_sale": 100000, "platform_fee": 12000}


def test_database_approval_index_and_source_guards_cannot_be_bypassed(
    pg_app, payment_case
):
    from sqlalchemy.exc import DBAPIError

    ingest(pg_app, payment_case, observation(payment_case), "approved")
    other = observation(payment_case, status="pending")
    second = ingest(pg_app, payment_case, other, "pending")
    with pg_app.app_context():
        with pytest.raises(DBAPIError) as approval_error:
            db.session.execute(
                text(
                    "UPDATE payments SET approved_at=now(),status='approved' WHERE id=:id"
                ),
                {"id": second["payment_id"]},
            )
            db.session.commit()
        assert (
            approval_error.value.orig.diag.constraint_name
            == "uq_payment_order_approval"
        )
        db.session.rollback()
        original = db.session.execute(
            text(
                "SELECT id,event_id,payment_id FROM ledger_entries "
                "WHERE order_id=:id ORDER BY id LIMIT 1"
            ),
            {"id": payment_case[1]},
        ).one()
        # Una corrección que inventa importes se rechaza por trigger, también
        # si quien escribe omite el servicio Python.
        with pytest.raises(DBAPIError, match="Invalid reversal"):
            db.session.execute(
                text(
                    "INSERT INTO ledger_entries(order_id,payment_id,event_id,actor,actor_id,kind,"
                    "amount,reversal_of,note,created_at) SELECT order_id,payment_id,event_id,"
                    "actor,actor_id,'refund',-amount+1,id,'invalid reversal',now() "
                    "FROM ledger_entries WHERE id=:id"
                ),
                {"id": original[0]},
            )
            db.session.commit()
        db.session.rollback()
        with pytest.raises(DBAPIError, match="Ledger source does not match"):
            db.session.execute(
                text(
                    "INSERT INTO ledger_entries(order_id,payment_id,event_id,actor,actor_id,kind,"
                    "amount,note,created_at) VALUES(:order,:payment,:event,'platform',NULL,"
                    "'adjustment',1,'wrong source',now())"
                ),
                {
                    "order": payment_case[1],
                    "payment": second["payment_id"],
                    "event": original[1],
                },
            )
            db.session.commit()
        db.session.rollback()
    assert counts(pg_app, payment_case[1]) == (2, 2, 3)
