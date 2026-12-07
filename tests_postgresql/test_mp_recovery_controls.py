"""Permisos, concurrencia y protección del historial recuperado."""

import threading
import uuid
from concurrent.futures import ThreadPoolExecutor
from unittest.mock import patch

import pytest
from flask_jwt_extended import create_access_token
from sqlalchemy import text
from sqlalchemy.exc import DBAPIError

from app.models import User, db

from . import test_mp_recovery as cases
from . import test_payment_notifications as notifications

payment_case = cases.payment_case
notification_case = cases.notification_case
preference_case = cases.preference_case
recovery_case = cases.recovery_case
pytestmark = pytest.mark.integration


def token(app, identity):
    with app.app_context():
        return {"Authorization": "Bearer " + create_access_token(identity=identity)}


def test_two_recovery_workers_keep_one_resolution(pg_app, recovery_case):
    barrier = threading.Barrier(2)
    real = cases.lookup(recovery_case[3])

    def get(url, **kwargs):
        if url.endswith("/search"):
            barrier.wait(timeout=10)
        return real(url, **kwargs)

    with (
        patch("requests.get", side_effect=get),
        patch("requests.post") as post,
        ThreadPoolExecutor(max_workers=2) as pool,
    ):
        results = list(
            pool.map(lambda _: cases.recover(pg_app, recovery_case), range(2))
        )
    assert sorted(r["outcome"] for r in results) == ["already_resolved", "found"]
    post.assert_not_called()
    with pg_app.app_context():
        assert (
            db.session.execute(
                text(
                    "SELECT count(*) FROM mp_preference_recoveries WHERE attempt_id=:id"
                ),
                {"id": recovery_case[2]},
            ).scalar_one()
            == 1
        )


def test_role_revoked_during_get_cannot_save_or_disclose_recovery(
    pg_app, recovery_case
):
    original = cases.lookup(recovery_case[3])

    def get(url, **kwargs):
        if url.endswith("/search"):
            with pg_app.app_context():
                db.session.get(User, recovery_case[1]).is_active = False
                db.session.commit()
        return original(url, **kwargs)

    with (
        patch("requests.get", side_effect=get),
        patch("requests.post") as post,
        pytest.raises(PermissionError),
    ):
        cases.recover(pg_app, recovery_case)
    post.assert_not_called()
    with pg_app.app_context():
        for table in ("mp_preference_recoveries", "mp_preference_recovery_events"):
            assert (
                db.session.execute(
                    text(f"SELECT count(*) FROM {table} WHERE attempt_id=:id"),
                    {"id": recovery_case[2]},
                ).scalar_one()
                == 0
            )


@pytest.mark.parametrize(
    "table", ["mp_preference_recoveries", "mp_preference_recovery_events"]
)
@pytest.mark.parametrize("verb", ["UPDATE", "DELETE", "TRUNCATE"])
def test_recovery_and_audit_are_immutable(pg_app, recovery_case, table, verb):
    with patch("requests.get", side_effect=cases.lookup(recovery_case[3])):
        cases.recover(pg_app, recovery_case)
    statement = {
        "UPDATE": f"UPDATE {table} SET actor_id=actor_id WHERE attempt_id=:id",
        "DELETE": f"DELETE FROM {table} WHERE attempt_id=:id",
        "TRUNCATE": f"TRUNCATE {table} CASCADE",
    }[verb]
    with pg_app.app_context():
        with pytest.raises(DBAPIError, match="are immutable") as error:
            db.session.execute(text(statement), {"id": recovery_case[2]})
            db.session.commit()
        assert error.value.orig.pgcode == "55000"
        db.session.rollback()


def test_http_owner_and_operator_access_without_customer_or_scope_bypass(
    pg_app, recovery_case
):
    case, owner, attempt, _ = recovery_case
    with pg_app.app_context():
        operator = User(
            username="Synthetic platform operator",
            email=uuid.uuid4().hex + "@example.invalid",
            password="unusable",
            role="operator",
            restaurant_id=None,
        )
        db.session.add(operator)
        db.session.commit()
        operator_id = operator.id
    listing = "/api/v1/marketplace/mp/preferences/recovery"
    path = f"/api/v1/marketplace/mp/preferences/{attempt}/recover"
    with patch("requests.post") as post, pg_app.test_client() as client:
        assert client.get(listing).status_code == 401
        assert client.post(path).status_code == 401
        assert (
            client.post(
                path, headers=token(pg_app, "customer:" + str(case[2]))
            ).status_code
            == 403
        )
        own = token(pg_app, str(owner))
        items = client.get(listing, headers=own)
        assert items.status_code == 200 and attempt in [
            r["attempt_id"] for r in items.json["data"]
        ]
        assert (
            client.post(path, headers=own, json={"actor_id": operator_id}).status_code
            == 400
        )
        with patch("requests.get", side_effect=cases.lookup(recovery_case[3])):
            result = client.post(path, headers=token(pg_app, str(operator_id)), json={})
        assert result.status_code == 200 and result.json["data"]["outcome"] == "found"
        assert result.headers["Referrer-Policy"] == "no-referrer"
        assert "TEST-only-synthetic" not in result.get_data(as_text=True)
    post.assert_not_called()


def test_recovered_preference_is_linked_when_payment_webhook_arrives(
    pg_app, recovery_case
):
    case, _, _, payload = recovery_case
    with (
        patch("requests.get", side_effect=cases.lookup(payload)),
        patch("requests.post") as post,
    ):
        assert cases.recover(pg_app, recovery_case)["outcome"] == "found"
    post.assert_not_called()
    paid = notifications.official(case[0], case[1])
    with patch("requests.get", return_value=notifications.reply(paid)):
        assert notifications.send(pg_app, case[1], paid).status_code == 200
    with pg_app.app_context():
        assert (
            db.session.execute(
                text("SELECT provider_preference_id FROM payments WHERE order_id=:id"),
                {"id": case[0][1]},
            ).scalar_one()
            == cases.body(payload)["id"]
        )


def test_pagination_checks_full_details_before_using_later_match(pg_app, recovery_case):
    payload = recovery_case[3]
    expected = cases.body(payload)
    foreign = ["foreign-" + str(i) for i in range(5)]

    def get(url, **kwargs):
        if url.endswith("/search"):
            offset = kwargs["params"]["offset"]
            ids = foreign if offset == 0 else [expected["id"]]
            return cases.response(
                {
                    "elements": [{"id": p} for p in ids],
                    "total": 6,
                    "next_offset": 5 if offset == 0 else 6,
                }
            )
        identifier = url.rsplit("/", 1)[1]
        return cases.response(
            expected
            if identifier == expected["id"]
            else {"id": identifier, "metadata": {"velzia_checkout_id": "other"}}
        )

    with patch("requests.get", side_effect=get), patch("requests.post") as post:
        assert cases.recover(pg_app, recovery_case)["outcome"] == "found"
    post.assert_not_called()


def test_expired_remote_preference_is_recovered_for_trace_only(pg_app, recovery_case):
    with patch(
        "requests.get",
        side_effect=cases.lookup(recovery_case[3], change={"preference_expired": True}),
    ):
        result = cases.recover(pg_app, recovery_case)
    assert result["outcome"] == "found" and result["usable_for_checkout"] is False
    with pg_app.app_context():
        from app.services.marketplace_mp_checkout import status

        assert (
            status(recovery_case[0][0][1], customer_id=recovery_case[0][2])["status"]
            == "expired"
        )


def test_recovery_rejects_snapshot_hash_mismatch_by_database_trigger(
    pg_app, recovery_case
):
    with pg_app.app_context():
        with pytest.raises(
            DBAPIError, match="Recovery does not match original request"
        ) as error:
            db.session.execute(
                text(
                    "INSERT INTO mp_preference_recoveries(attempt_id,provider_preference_id,"
                    "checkout_url,expired,request_sha256,actor_id,created_at) "
                    "VALUES(:attempt,:pref,'https://example.invalid',false,:digest,:actor,now())"
                ),
                {
                    "attempt": recovery_case[2],
                    "pref": "synthetic-" + uuid.uuid4().hex,
                    "digest": "0" * 64,
                    "actor": recovery_case[1],
                },
            )
            db.session.commit()
        assert error.value.orig.pgcode == "55000"
        db.session.rollback()


def test_original_response_conflict_stays_visible_to_operator(pg_app, preference_case):
    from app.models.mp_connect import MPCredential
    from app.services import marketplace_mp_recovery as service

    from . import test_mp_preferences as preferences

    entered, release = threading.Event(), threading.Event()
    sent = {}
    with pg_app.app_context():
        store = db.session.get(MPCredential, preference_case[0][0]).restaurant_id
        owner = User(
            username="Synthetic conflict owner",
            email=uuid.uuid4().hex + "@example.invalid",
            password="unusable",
            role="owner",
            restaurant_id=store,
        )
        db.session.add(owner)
        db.session.commit()
        actor = owner.id

    def post(url, **kwargs):
        sent.update(kwargs["json"])
        entered.set()
        assert release.wait(10)
        identifier = "456-" + preference_case[1]
        return preferences.provider_reply(
            kwargs["json"],
            id=identifier,
            sandbox_init_point="https://sandbox.mercadopago.com.co/checkout/v1/redirect?pref_id="
            + identifier,
        )

    with (
        patch("requests.post", side_effect=post),
        ThreadPoolExecutor(max_workers=1) as pool,
    ):
        future = pool.submit(
            preferences.begin, pg_app, preference_case, uuid.uuid4().hex
        )
        try:
            assert entered.wait(10)
            with pg_app.app_context():
                attempt = db.session.execute(
                    text("SELECT id FROM mp_preference_attempts WHERE order_id=:id"),
                    {"id": preference_case[0][1]},
                ).scalar_one()
            with (
                patch("requests.get", side_effect=cases.lookup(sent)),
                pg_app.app_context(),
            ):
                assert service.recover(attempt, actor_id=actor)["outcome"] == "found"
        finally:
            release.set()
        assert future.result(timeout=10)["status"] == "blocked"
    with pg_app.app_context():
        pending = service.pending(actor_id=actor)
        item = next(i for i in pending if i["attempt_id"] == attempt)
        assert (
            item["action_code"] == "REVIEW_MATCHES" and len(item["candidate_ids"]) == 2
        )
