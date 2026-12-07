"""Desconexión: intención durable, cierre remoto verificable y carreras reales."""

import threading
import uuid
from concurrent.futures import ThreadPoolExecutor
from unittest.mock import Mock, patch

import pytest
import requests
from sqlalchemy import text

from app.models import db
from app.services import marketplace_mp_credentials as credentials
from app.services import marketplace_mp_revocation as revocation

from . import test_mp_recovery as recovery

payment_case = recovery.payment_case
notification_case = recovery.notification_case
preference_case = recovery.preference_case
recovery_case = recovery.recovery_case
pytestmark = pytest.mark.integration


def remote(payload):
    data = recovery.body(payload)

    def get(url, **kwargs):
        assert kwargs["allow_redirects"] is False
        assert kwargs["headers"]["Authorization"] == "Bearer TEST-only-synthetic"
        if url.endswith("/search"):
            return recovery.lookup(payload)(url, **kwargs)
        return Mock(status_code=200, json=Mock(return_value=dict(data)))

    def put(url, **kwargs):
        assert kwargs["allow_redirects"] is False
        assert set(kwargs["json"]) == {
            "expires",
            "expiration_date_from",
            "expiration_date_to",
        }
        data.update(kwargs["json"])
        data["preference_expired"] = True
        return Mock(status_code=200)

    return get, put


def test_disconnect_recovers_late_preference_and_revokes_without_second_post(
    pg_app, recovery_case
):
    _, owner, attempt_id, payload = recovery_case
    with pg_app.app_context():
        result = credentials.disconnect(owner)
        assert result["status"] == "disconnected"
        assert revocation.pending(actor_id=owner)[0]["status"] == "pending"
    get, put = remote(payload)
    with (
        patch("requests.get", side_effect=get),
        patch("requests.put", side_effect=put) as update,
        patch("requests.post") as post,
    ):
        # Recovery discovers the ID and automatically closes it.
        recovery.recover(pg_app, recovery_case)
        post.assert_not_called()
        with pg_app.app_context():
            assert (
                revocation.revoke(attempt_id, actor_id=owner)["status"] == "confirmed"
            )
            assert (
                revocation.revoke(attempt_id, actor_id=owner)["status"] == "confirmed"
            )
        assert update.call_count == 1
    with pg_app.app_context(), db.engine.connect() as observer:
        assert (
            observer.execute(
                text("SELECT status FROM mp_preference_attempts WHERE id=:id"),
                {"id": attempt_id},
            ).scalar_one()
            == "uncertain"
        )
        assert (
            observer.execute(
                text(
                    "SELECT count(*) FROM mp_preference_revocation_events WHERE attempt_id=:id AND outcome='confirmed'"
                ),
                {"id": attempt_id},
            ).scalar_one()
            == 1
        )


def test_failed_remote_close_keeps_disconnect_and_durable_retry(pg_app, recovery_case):
    _, owner, attempt_id, payload = recovery_case
    with patch("requests.get", side_effect=recovery.lookup(payload)):
        recovery.recover(pg_app, recovery_case)
    get, put = remote(payload)
    with (
        patch("requests.get", side_effect=get),
        patch("requests.put", side_effect=requests.Timeout("synthetic")),
        pg_app.app_context(),
    ):
        result = credentials.disconnect(owner)
        assert result["status"] == "disconnected"
        assert revocation.pending(actor_id=owner)[0]["status"] == "pending"
    with (
        patch("requests.get", side_effect=get),
        patch("requests.put", side_effect=put),
        pg_app.app_context(),
    ):
        assert revocation.revoke(attempt_id, actor_id=owner)["status"] == "confirmed"


def test_no_remote_mutation_for_wrong_seller_or_foreign_actor(pg_app, recovery_case):
    _, owner, attempt_id, payload = recovery_case
    with patch("requests.get", side_effect=recovery.lookup(payload)):
        recovery.recover(pg_app, recovery_case)
    with pg_app.app_context():
        # Queue first, without network enabled.
        pg_app.config["MP_CONNECT_REQUESTS_ENABLED"] = False
        credentials.disconnect(owner)
        pg_app.config["MP_CONNECT_REQUESTS_ENABLED"] = True
    data = recovery.body(payload, collector_id=999)
    with (
        patch(
            "requests.get",
            return_value=Mock(status_code=200, json=Mock(return_value=data)),
        ),
        patch("requests.put") as put,
    ):
        with pg_app.app_context():
            assert revocation.revoke(attempt_id, actor_id=owner)["status"] == "pending"
        put.assert_not_called()
    with pg_app.app_context(), patch("requests.get") as get:
        with pytest.raises(PermissionError):
            revocation.revoke(attempt_id, actor_id=99999999)
        get.assert_not_called()


def test_disconnect_closes_ready_preference_and_reconnection_never_reopens_it(
    pg_app, recovery_case
):
    from app.models.mp_connect import MPConnection, MPCredential

    case, owner, attempt_id, payload = recovery_case
    with patch("requests.get", side_effect=recovery.lookup(payload)):
        recovery.recover(pg_app, recovery_case)
    get, put = remote(payload)
    with (
        patch("requests.get", side_effect=get),
        patch("requests.put", side_effect=put) as update,
        pg_app.app_context(),
    ):
        result = credentials.disconnect(owner)
        assert result["status"] == "disconnected"
        assert revocation.pending(actor_id=owner)[0]["status"] == "confirmed"
        credentials.disconnect(owner)
        assert update.call_count == 1
        credential = db.session.get(MPCredential, case[0][0])
        connection = db.session.get(MPConnection, credential.restaurant_id)
        connection.status = "connected"
        db.session.commit()
        result = recovery.checkout.begin(
            case[0][1], customer_id=case[2], idempotency_key=uuid.uuid4().hex
        )
        assert result["status"] == "blocked" and "checkout_url" not in result
        assert revocation.revoke(attempt_id, actor_id=owner)["status"] == "confirmed"


def test_disconnect_while_creation_in_flight_closes_late_reply(pg_app, preference_case):
    from app.models import User
    from app.models.mp_connect import MPCredential

    case = preference_case
    with pg_app.app_context():
        store_id = db.session.get(MPCredential, case[0][0]).restaurant_id
        owner = User(
            username="Synthetic revocation owner",
            email=uuid.uuid4().hex + "@example.invalid",
            password="unusable",
            role="owner",
            restaurant_id=store_id,
        )
        db.session.add(owner)
        db.session.commit()
        owner_id = owner.id
    handlers = {}

    def post(url, **kwargs):
        handlers["get"], handlers["put"] = remote(kwargs["json"])
        with pg_app.app_context():
            credentials.disconnect(owner_id)
        return recovery.preferences.provider_reply(kwargs["json"])

    with (
        patch("requests.post", side_effect=post),
        patch("requests.get", side_effect=lambda *a, **kw: handlers["get"](*a, **kw)),
        patch(
            "requests.put", side_effect=lambda *a, **kw: handlers["put"](*a, **kw)
        ) as update,
    ):
        result = recovery.preferences.begin(pg_app, case, uuid.uuid4().hex)
        assert result["status"] == "blocked" and "checkout_url" not in result
        with pg_app.app_context():
            assert revocation.pending(actor_id=owner_id)[0]["status"] == "confirmed"
        assert update.call_count == 1


def test_overlapping_workers_only_send_one_update_and_claim_is_durable(
    pg_app, recovery_case
):
    _, owner, attempt_id, payload = recovery_case
    with patch("requests.get", side_effect=recovery.lookup(payload)):
        recovery.recover(pg_app, recovery_case)
    with (
        pg_app.app_context(),
        patch("app.services.marketplace_mp_revocation.process_store"),
    ):
        credentials.disconnect(owner)
    get, put = remote(payload)
    entered, release = threading.Event(), threading.Event()

    def slow_put(url, **kwargs):
        with pg_app.app_context(), db.engine.connect() as observer:
            assert observer.execute(
                text(
                    "SELECT claim_id FROM mp_preference_revocations WHERE attempt_id=:id"
                ),
                {"id": attempt_id},
            ).scalar_one()
        entered.set()
        assert release.wait(10)
        return put(url, **kwargs)

    def worker():
        with pg_app.app_context():
            return revocation.revoke(attempt_id, actor_id=owner)

    with (
        patch("requests.get", side_effect=get),
        patch("requests.put", side_effect=slow_put) as update,
        ThreadPoolExecutor(1) as pool,
    ):
        future = pool.submit(worker)
        try:
            assert entered.wait(10)
            assert worker()["status"] == "processing"
        finally:
            release.set()
        assert future.result(timeout=10)["status"] == "confirmed"
        assert update.call_count == 1


@pytest.mark.parametrize(
    "sql",
    [
        "UPDATE mp_preference_revocation_events SET outcome='invalid' WHERE attempt_id=:id",
        "DELETE FROM mp_preference_revocation_events WHERE attempt_id=:id",
        "TRUNCATE mp_preference_revocation_events",
        "UPDATE mp_preference_revocations SET actor_id=0 WHERE attempt_id=:id",
        "DELETE FROM mp_preference_revocations WHERE attempt_id=:id",
        "TRUNCATE mp_preference_revocations CASCADE",
    ],
)
def test_revocation_evidence_and_intent_cannot_be_rewritten(pg_app, recovery_case, sql):
    from sqlalchemy.exc import DBAPIError

    _, owner, attempt_id, payload = recovery_case
    with patch("requests.get", side_effect=recovery.lookup(payload)):
        recovery.recover(pg_app, recovery_case)
    get, put = remote(payload)
    with (
        patch("requests.get", side_effect=get),
        patch("requests.put", side_effect=put),
        pg_app.app_context(),
    ):
        credentials.disconnect(owner)
        with (
            db.engine.connect() as observer,
            pytest.raises(DBAPIError) as error,
            observer.begin_nested(),
        ):
            observer.execute(text(sql), {"id": attempt_id})
        assert error.value.orig.pgcode == "55000"
