"""Origen del pago: una contradicción de preferencias no permite perder el vínculo."""

from concurrent.futures import ThreadPoolExecutor
from unittest.mock import patch

import pytest
from sqlalchemy import text

from app.models import db

from . import test_mp_recovery as recovery
from . import test_payment_notifications as notifications

payment_case = recovery.payment_case
notification_case = recovery.notification_case
preference_case = recovery.preference_case
recovery_case = recovery.recovery_case
pytestmark = pytest.mark.integration


@pytest.fixture
def ambiguous_case(pg_app, recovery_case):
    case, _, _, payload = recovery_case
    original = recovery.body(payload)
    other_id = "456-" + case[1]
    other = recovery.body(
        payload,
        id=other_id,
        init_point="https://www.mercadopago.com.co/?pref_id=" + other_id,
    )
    with patch(
        "requests.get", side_effect=recovery.lookup(payload, extra=((other_id, other),))
    ):
        assert recovery.recover(pg_app, recovery_case)["outcome"] == "ambiguous"
    paid = notifications.official(case[0], case[1], order={"id": 777})
    merchant = {
        "id": 777,
        "external_reference": str(case[0][1]),
        "preference_id": other_id,
        "collector": {"id": 123},
        "total_amount": paid["transaction_amount"],
        "payments": [
            {
                "id": paid["id"],
                "transaction_amount": paid["transaction_amount"],
                "currency_id": "COP",
            }
        ],
    }
    return recovery_case, paid, merchant, {original["id"]: original, other_id: other}


def provider(paid, merchant, preferences):
    def get(url, **kwargs):
        assert kwargs["headers"]["Authorization"] == "Bearer TEST-only-synthetic"
        assert kwargs["allow_redirects"] is False
        if url == "https://api.mercadopago.com/v1/payments/" + paid["id"]:
            return notifications.reply(paid)
        if url == "https://api.mercadopago.com/merchant_orders/777":
            return notifications.reply(merchant)
        return notifications.reply(preferences[url.rsplit("/", 1)[1]])

    return get


def test_ambiguous_preference_is_identified_from_official_merchant_order(
    pg_app, ambiguous_case
):
    scenario, paid, merchant, preferences = ambiguous_case
    case = scenario[0]
    with (
        patch("requests.get", side_effect=provider(paid, merchant, preferences)),
        patch("requests.post"),
    ):
        assert notifications.send(pg_app, case[1], paid).status_code == 200
    with pg_app.app_context(), db.engine.connect() as observer:
        assert (
            observer.execute(
                text("SELECT provider_preference_id FROM payments WHERE order_id=:id"),
                {"id": case[0][1]},
            ).scalar_one()
            == merchant["preference_id"]
        )


def test_missing_official_origin_does_not_acknowledge_a_payment_without_provenance(
    pg_app, ambiguous_case
):
    scenario, paid, _, _ = ambiguous_case
    case = scenario[0]
    paid.pop("order")
    with patch("requests.get", return_value=notifications.reply(paid)):
        assert notifications.send(pg_app, case[1], paid).status_code == 503
    assert notifications.ledger.counts(pg_app, case[0][1]) == (0, 0, 0)


@pytest.mark.parametrize(
    "change",
    [
        {"id": 778},
        {"external_reference": "other"},
        {"collector": {"id": 999}},
        {"preference_id": "unknown"},
        {"total_amount": 1},
        {"payments": []},
        {"live_mode": True},
        {"collector": None},
    ],
)
def test_contradictory_merchant_order_does_not_persist_payment(
    pg_app, ambiguous_case, change
):
    scenario, paid, merchant, preferences = ambiguous_case
    case = scenario[0]
    with patch(
        "requests.get", side_effect=provider(paid, {**merchant, **change}, preferences)
    ):
        assert notifications.send(pg_app, case[1], paid).status_code == 503
    assert notifications.ledger.counts(pg_app, case[0][1]) == (0, 0, 0)


@pytest.mark.parametrize(
    "change",
    [
        {"marketplace_fee": 1},
        {"collector_id": 999},
        {"metadata": {}},
        {"items": []},
        {"live_mode": True},
    ],
)
def test_selected_preference_must_match_frozen_request(pg_app, ambiguous_case, change):
    scenario, paid, merchant, preferences = ambiguous_case
    case = scenario[0]
    preferences[merchant["preference_id"]].update(change)
    with patch("requests.get", side_effect=provider(paid, merchant, preferences)):
        assert notifications.send(pg_app, case[1], paid).status_code == 503
    assert notifications.ledger.counts(pg_app, case[0][1]) == (0, 0, 0)


def test_duplicate_official_payment_keeps_one_proof_and_review_hold(
    pg_app, ambiguous_case
):
    from app.services.marketplace_mp_preference_state import has_hold

    scenario, paid, merchant, preferences = ambiguous_case
    case = scenario[0]
    with (
        patch("requests.get", side_effect=provider(paid, merchant, preferences)),
        ThreadPoolExecutor(2) as pool,
    ):
        results = list(
            pool.map(
                lambda _: notifications.send(pg_app, case[1], paid).status_code,
                range(2),
            )
        )
    assert results == [200, 200]
    assert notifications.ledger.counts(pg_app, case[0][1]) == (1, 1, 3)
    with pg_app.app_context(), db.engine.connect() as observer:
        saved = observer.execute(
            text(
                "SELECT p.provider_preference_id,p.provider_merchant_order_id FROM mp_payment_preference_proofs p JOIN payments q ON q.id=p.payment_id WHERE q.order_id=:id"
            ),
            {"id": case[0][1]},
        ).one()
        assert saved == (merchant["preference_id"], "777")
        assert has_hold(case[0][1])


def test_refund_after_disconnect_preserves_origin_and_reverses_entries(
    pg_app, ambiguous_case
):
    from app.services import marketplace_mp_credentials as credentials

    scenario, paid, merchant, preferences = ambiguous_case
    case, owner, _, _ = scenario
    with (
        pg_app.app_context(),
        patch("app.services.marketplace_mp_revocation.process_store"),
    ):
        credentials.disconnect(owner)
    preferences[merchant["preference_id"]]["expiration_date_to"] = (
        "2020-01-01T00:00:00Z"
    )
    with patch("requests.get", side_effect=provider(paid, merchant, preferences)):
        assert notifications.send(pg_app, case[1], paid).status_code == 200
    refunded = {
        **paid,
        "status": "refunded",
        "transaction_amount_refunded": paid["transaction_amount"],
        "date_last_updated": "2030-01-01T01:00:00Z",
    }
    with patch("requests.get", side_effect=provider(refunded, merchant, preferences)):
        assert notifications.send(pg_app, case[1], refunded).status_code == 200
    assert notifications.ledger.counts(pg_app, case[0][1]) == (1, 2, 6)
    with pg_app.app_context(), db.engine.connect() as observer:
        assert (
            observer.execute(
                text("SELECT sum(amount) FROM ledger_entries WHERE order_id=:id"),
                {"id": case[0][1]},
            ).scalar_one()
            == 0
        )


def test_changed_origin_cannot_rewrite_existing_payment_proof(pg_app, ambiguous_case):
    scenario, paid, merchant, preferences = ambiguous_case
    case = scenario[0]
    with patch("requests.get", side_effect=provider(paid, merchant, preferences)):
        assert notifications.send(pg_app, case[1], paid).status_code == 200
    changed = {
        **merchant,
        "preference_id": next(p for p in preferences if p != merchant["preference_id"]),
    }
    with patch("requests.get", side_effect=provider(paid, changed, preferences)):
        assert notifications.send(pg_app, case[1], paid).status_code == 503
    assert notifications.ledger.counts(pg_app, case[0][1]) == (1, 1, 3)


@pytest.mark.parametrize("verb", ["UPDATE", "DELETE", "TRUNCATE"])
def test_origin_proof_is_immutable_in_postgresql(pg_app, ambiguous_case, verb):
    from sqlalchemy.exc import DBAPIError

    scenario, paid, merchant, preferences = ambiguous_case
    case = scenario[0]
    with patch("requests.get", side_effect=provider(paid, merchant, preferences)):
        assert notifications.send(pg_app, case[1], paid).status_code == 200
    statement = {
        "UPDATE": "UPDATE mp_payment_preference_proofs SET provider_merchant_order_id='999' WHERE payment_id=(SELECT id FROM payments WHERE order_id=:id)",
        "DELETE": "DELETE FROM mp_payment_preference_proofs WHERE payment_id=(SELECT id FROM payments WHERE order_id=:id)",
        "TRUNCATE": "TRUNCATE mp_payment_preference_proofs",
    }[verb]
    with pg_app.app_context(), db.engine.connect() as observer:
        with pytest.raises(DBAPIError) as error, observer.begin_nested():
            observer.execute(text(statement), {"id": case[0][1]})
        assert error.value.orig.pgcode == "55000"


def test_sql_failure_after_proof_insert_rolls_back_payment_events_and_entries(
    pg_app, ambiguous_case
):
    from sqlalchemy.exc import SQLAlchemyError

    from app.services import marketplace_payment_service as service

    scenario, paid, merchant, preferences = ambiguous_case
    case = scenario[0]
    original = service.save_proof

    def fail(payment, proof):
        original(payment, proof)
        db.session.flush()
        raise SQLAlchemyError("synthetic failure after proof insert")

    with (
        patch("requests.get", side_effect=provider(paid, merchant, preferences)),
        patch.object(service, "save_proof", side_effect=fail),
    ):
        assert notifications.send(pg_app, case[1], paid).status_code == 503
    assert notifications.ledger.counts(pg_app, case[0][1]) == (0, 0, 0)
    with pg_app.app_context(), db.engine.connect() as observer:
        assert (
            observer.execute(
                text(
                    "SELECT count(*) FROM mp_payment_preference_proofs WHERE binding_id=:id"
                ),
                {"id": case[1]},
            ).scalar_one()
            == 0
        )
    with patch("requests.get", side_effect=provider(paid, merchant, preferences)):
        assert notifications.send(pg_app, case[1], paid).status_code == 200
