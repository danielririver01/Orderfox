"""Recuperación de preferencias: solo GET al proveedor, persistencia real."""

import uuid
from unittest.mock import Mock, patch

import pytest
import requests
from sqlalchemy import text

from app.models import User, db
from app.models.mp_connect import MPCredential
from app.services import marketplace_mp_checkout as checkout
from app.services import marketplace_mp_recovery as recovery
from app.services.marketplace_mp_client import MPConnectError

from . import test_mp_preferences as preferences

payment_case = preferences.payment_case
notification_case = preferences.notification_case
preference_case = preferences.preference_case
pytestmark = pytest.mark.integration


@pytest.fixture
def recovery_case(pg_app, preference_case):
    case = preference_case
    with pg_app.app_context():
        store_id = db.session.get(MPCredential, case[0][0]).restaurant_id
        owner = User(
            username="Synthetic recovery owner",
            email=uuid.uuid4().hex + "@example.invalid",
            password="unusable",
            role="owner",
            restaurant_id=store_id,
        )
        db.session.add(owner)
        db.session.commit()
        owner_id = owner.id
    sent = {}

    def timeout(url, **kwargs):
        sent.update(kwargs["json"])
        raise requests.Timeout("synthetic uncertainty")

    with patch("requests.post", side_effect=timeout):
        attempt = preferences.begin(pg_app, case, uuid.uuid4().hex)
    assert attempt["status"] == "uncertain"
    return case, owner_id, attempt["attempt_id"], sent


def response(data):
    return Mock(status_code=200, json=Mock(return_value=data))


def body(payload, **changes):
    return preferences.provider_reply(payload, **changes).json()


def lookup(payload, *, extra=(), change=None):
    expected = body(payload, **(change or {}))
    values = {expected["id"]: expected, **dict(extra)}

    def get(url, **kwargs):
        assert kwargs["allow_redirects"] is False
        assert kwargs["headers"]["Authorization"] == "Bearer TEST-only-synthetic"
        if url.endswith("/search"):
            assert (
                kwargs["params"]["external_reference"] == payload["external_reference"]
            )
            return response(
                {
                    "elements": [{"id": key} for key in values],
                    "total": len(values),
                    "next_offset": len(values),
                }
            )
        return response(values[url.rsplit("/", 1)[1]])

    return get


def recover(app, case):
    with app.app_context():
        return recovery.recover(case[2], actor_id=case[1])


def test_found_preference_can_resume_without_rewriting_original_or_posting(
    pg_app, recovery_case
):
    case, _, attempt_id, payload = recovery_case
    with (
        patch("requests.get", side_effect=lookup(payload)) as get,
        patch("requests.post") as post,
    ):
        result = recover(pg_app, recovery_case)
        assert result["outcome"] == "found"
        resumed = preferences.begin(pg_app, case, uuid.uuid4().hex)
        assert (
            resumed["status"] == "ready"
            and resumed["preference_id"] == body(payload)["id"]
        )
        assert recover(pg_app, recovery_case)["outcome"] == "already_resolved"
    assert get.call_count == 2
    post.assert_not_called()
    with pg_app.app_context():
        row = db.session.execute(
            text(
                "SELECT status,request_sha256 FROM mp_preference_attempts WHERE id=:id"
            ),
            {"id": attempt_id},
        ).one()
        assert row[0] == "uncertain"
        resolved = db.session.execute(
            text(
                "SELECT request_sha256 FROM mp_preference_recoveries WHERE attempt_id=:id"
            ),
            {"id": attempt_id},
        ).scalar_one()
        assert resolved == row[1]


def test_empty_search_is_not_proof_that_post_can_be_repeated(pg_app, recovery_case):
    case, _, _, _ = recovery_case
    with (
        patch(
            "requests.get",
            return_value=response({"elements": [], "total": 0, "next_offset": 0}),
        ),
        patch("requests.post") as post,
    ):
        assert recover(pg_app, recovery_case)["outcome"] == "not_found"
        assert (
            preferences.begin(pg_app, case, uuid.uuid4().hex)["status"] == "uncertain"
        )
    post.assert_not_called()


def test_two_matching_preferences_need_review_not_arbitrary_selection(
    pg_app, recovery_case
):
    case, _, _, payload = recovery_case
    other = body(
        payload,
        id="456-synthetic",
        sandbox_init_point="https://sandbox.mercadopago.com.co/checkout/v1/redirect?pref_id=456-synthetic",
    )
    with (
        patch(
            "requests.get",
            side_effect=lookup(payload, extra=[("456-synthetic", other)]),
        ),
        patch("requests.post") as post,
    ):
        result = recover(pg_app, recovery_case)
        assert result["outcome"] == "ambiguous"
        assert preferences.begin(pg_app, case, uuid.uuid4().hex)["status"] == "blocked"
    post.assert_not_called()


@pytest.mark.parametrize(
    "change", [{"collector_id": 999}, {"marketplace_fee": 1}, {"live_mode": True}]
)
def test_conflicting_matching_preference_cannot_be_released(
    pg_app, recovery_case, change
):
    with (
        patch("requests.get", side_effect=lookup(recovery_case[3], change=change)),
        patch("requests.post") as post,
    ):
        assert recover(pg_app, recovery_case)["outcome"] == "invalid"
        assert (
            preferences.begin(pg_app, recovery_case[0], uuid.uuid4().hex)["status"]
            == "blocked"
        )
    post.assert_not_called()


def test_search_limit_or_malformed_pagination_never_releases_partial_result(
    pg_app, recovery_case
):
    with (
        patch(
            "requests.get",
            return_value=response({"elements": [], "total": 999, "next_offset": 0}),
        ),
        patch("requests.post") as post,
    ):
        assert recover(pg_app, recovery_case)["outcome"] == "incomplete"
    post.assert_not_called()


def test_disconnected_merchant_can_recover_history_without_reactivating(
    pg_app, recovery_case
):
    from app.models.mp_connect import MPConnection

    case, _, _, payload = recovery_case
    with pg_app.app_context():
        store_id = db.session.get(MPCredential, case[0][0]).restaurant_id
        db.session.get(MPConnection, store_id).status = "disconnected"
        db.session.commit()
    with (
        patch("requests.get", side_effect=lookup(payload)),
        patch("requests.post") as post,
    ):
        result = recover(pg_app, recovery_case)
        assert result["outcome"] == "found" and result["usable_for_checkout"] is False
    post.assert_not_called()
    with pg_app.app_context():
        assert db.session.get(MPConnection, store_id).status == "disconnected"
        with pytest.raises(MPConnectError):
            checkout.begin(
                case[0][1], customer_id=case[2], idempotency_key=uuid.uuid4().hex
            )


def test_foreign_owner_is_rejected_before_provider_get(pg_app, recovery_case):
    with pg_app.app_context():
        outsider = User(
            username="Synthetic unrelated owner",
            email=uuid.uuid4().hex + "@example.invalid",
            password="unusable",
            role="owner",
            restaurant_id=None,
        )
        db.session.add(outsider)
        db.session.commit()
        actor = outsider.id
    with (
        patch("requests.get") as get,
        pg_app.app_context(),
        pytest.raises(PermissionError),
    ):
        recovery.recover(recovery_case[2], actor_id=actor)
    get.assert_not_called()


def test_provider_timeout_records_no_false_resolution_or_new_post(
    pg_app, recovery_case
):
    from app.services.marketplace_mp_client import MPConnectError

    with (
        patch("requests.get", side_effect=requests.Timeout("synthetic")),
        patch("requests.post") as post,pytest.raises(MPConnectError)
    ):
        recover(pg_app, recovery_case)
    post.assert_not_called()
    with pg_app.app_context():
        assert (
            db.session.execute(
                text(
                    "SELECT count(*) FROM mp_preference_recoveries WHERE attempt_id=:id"
                ),
                {"id": recovery_case[2]},
            ).scalar_one()
            == 0
        )
