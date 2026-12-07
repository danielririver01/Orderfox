"""Contratos de permisos, rollback y recuperación del lease de cierre."""

from datetime import timedelta
from unittest.mock import Mock, patch

import pytest
from flask_jwt_extended import create_access_token
from sqlalchemy import text

from app.models import db
from app.models.mp_preference_revocation import MPPreferenceRevocation
from app.services import marketplace_mp_common as common
from app.services import marketplace_mp_credentials as credentials
from app.services import marketplace_mp_revocation as revocation

from . import test_mp_revocation as cases

payment_case = cases.payment_case
notification_case = cases.notification_case
preference_case = cases.preference_case
recovery_case = cases.recovery_case
pytestmark = pytest.mark.integration


def queued(app, case):
    with patch("requests.get", side_effect=cases.recovery.lookup(case[3])):
        cases.recovery.recover(app, case)
    with app.app_context(), patch.object(revocation, "process_store"):
        credentials.disconnect(case[1])


def test_expired_worker_lease_queries_remote_before_repeating_update(
    pg_app, recovery_case
):
    queued(pg_app, recovery_case)
    _, owner, attempt_id, payload = recovery_case
    with pg_app.app_context():
        job = db.session.get(MPPreferenceRevocation, attempt_id)
        job.claim_id, job.claimed_at = "a" * 32, common.now() - timedelta(minutes=3)
        db.session.commit()
    body = cases.recovery.body(payload, expiration_date_to="2020-01-01T00:00:00Z")
    with (
        patch(
            "requests.get",
            return_value=Mock(status_code=200, json=Mock(return_value=body)),
        ) as get,
        patch("requests.put") as put,
        pg_app.app_context(),
    ):
        assert revocation.revoke(attempt_id, actor_id=owner)["status"] == "confirmed"
        assert get.call_count == 1
        put.assert_not_called()


def test_disconnect_rollback_never_leaves_an_uncommitted_close(
    pg_app, recovery_case, monkeypatch
):
    _, owner, attempt_id, _ = recovery_case
    original = revocation.enqueue_store

    def failure(store_id, actor_id):
        original(store_id, actor_id)
        db.session.flush()
        raise RuntimeError("synthetic failure before commit")

    monkeypatch.setattr(revocation, "enqueue_store", failure)
    with pg_app.app_context(), pytest.raises(RuntimeError):
        credentials.disconnect(owner)
    with pg_app.app_context(), db.engine.connect() as observer:
        assert (
            observer.execute(
                text(
                    "SELECT count(*) FROM mp_preference_revocations WHERE attempt_id=:id"
                ),
                {"id": attempt_id},
            ).scalar_one()
            == 0
        )
        assert (
            observer.execute(
                text(
                    "SELECT status FROM mp_connections WHERE restaurant_id=(SELECT restaurant_id FROM users WHERE id=:id)"
                ),
                {"id": owner},
            ).scalar_one()
            == "connected"
        )


def test_staff_http_retry_never_accepts_provider_ids_or_credentials(
    pg_app, recovery_case
):
    queued(pg_app, recovery_case)
    _, owner, attempt_id, payload = recovery_case
    with pg_app.app_context():
        headers = {
            "Authorization": "Bearer " + create_access_token(identity=str(owner))
        }
    base = "/api/v1/marketplace/mp/preferences/"
    get, put = cases.remote(payload)
    with (
        pg_app.test_client() as client,
        patch("requests.get", side_effect=get),
        patch("requests.put", side_effect=put) as update,
    ):
        rejected = client.post(
            base + attempt_id + "/revoke",
            headers=headers,
            json={"credential_id": "attacker"},
        )
        assert rejected.status_code == 400
        update.assert_not_called()
        result = client.post(base + attempt_id + "/revoke", headers=headers)
        assert (
            result.status_code == 200 and result.json["data"]["status"] == "confirmed"
        )
        assert result.headers["Cache-Control"] == "no-store"
        page = client.get(base + "revocations", headers=headers)
        assert page.status_code == 200 and page.json["data"][0]["status"] == "confirmed"
        assert (
            client.get(base + "revocations?after=" + attempt_id, headers=headers).json[
                "data"
            ]
            == []
        )
        assert (
            client.get(base + "revocations?after=bad", headers=headers).status_code
            == 400
        )
        assert "TEST-only-synthetic" not in result.get_data(as_text=True)
        assert "checkout_url" not in result.get_data(as_text=True)


def test_actor_revoked_in_flight_cannot_read_result_but_close_remains_audited(
    pg_app, recovery_case
):
    from app.models import User

    queued(pg_app, recovery_case)
    _, owner, attempt_id, payload = recovery_case
    get, put = cases.remote(payload)

    def update(url, **kwargs):
        with pg_app.app_context():
            db.session.get(User, owner).is_active = False
            db.session.commit()
        return put(url, **kwargs)

    with (
        patch("requests.get", side_effect=get),
        patch("requests.put", side_effect=update),
        pg_app.app_context(),
        pytest.raises(PermissionError),
    ):
        revocation.revoke(attempt_id, actor_id=owner)
    with pg_app.app_context(), db.engine.connect() as observer:
        assert (
            observer.execute(
                text(
                    "SELECT count(*) FROM mp_preference_revocation_events WHERE attempt_id=:id AND outcome='confirmed'"
                ),
                {"id": attempt_id},
            ).scalar_one()
            == 1
        )
