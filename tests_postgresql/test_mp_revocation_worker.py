"""Drenaje real en PostGIS: backoff persistido, límites y workers solapados."""

import threading
from concurrent.futures import ThreadPoolExecutor
from datetime import timedelta
from unittest.mock import Mock, patch

import pytest
import requests
from sqlalchemy import text, update

from app.models import db
from app.models.mp_preference_recovery import MPPreferenceRecoveryEvent
from app.models.mp_preference_revocation import MPPreferenceRevocation
from app.services import marketplace_mp_common as common
from app.services import marketplace_mp_credentials as credentials
from app.services import marketplace_mp_revocation_worker as worker

from . import test_mp_revocation_controls as controls

payment_case = controls.payment_case
notification_case = controls.notification_case
preference_case = controls.preference_case
recovery_case = controls.recovery_case
pytestmark = pytest.mark.integration


@pytest.fixture(autouse=True)
def worker_mode(pg_app, monkeypatch):
    monkeypatch.setitem(pg_app.config, "MP_CONNECT_REVOCATION_WORKER_ENABLED", True)
    # El pg_app es de sesión: apartar trabajos sintéticos de otros casos.
    with pg_app.app_context():
        db.session.execute(
            update(MPPreferenceRevocation).values(
                next_attempt_at=common.now() + timedelta(days=100)
            )
        )
        db.session.commit()


def test_worker_drains_confirmed_close_without_reposting_or_repeating_put(
    pg_app, recovery_case
):
    controls.queued(pg_app, recovery_case)
    _, _, attempt_id, payload = recovery_case
    get, put = controls.cases.remote(payload)
    with (
        patch("requests.get", side_effect=get),
        patch("requests.put", side_effect=put) as remote,
        patch("requests.post") as post,
        pg_app.app_context(),
    ):
        result = worker.drain()
        assert result["processed"] == result["confirmed"] == 1 and result["errors"] == 0
        assert worker.drain()["processed"] == 0
        assert remote.call_count == 1
        post.assert_not_called()
        with db.engine.connect() as observer:
            job = observer.execute(
                text(
                    "SELECT retry_count,next_attempt_at,claim_id FROM mp_preference_revocations WHERE attempt_id=:id"
                ),
                {"id": attempt_id},
            ).one()
            assert (
                job[0] == 0
                and job[1] > common.now() + timedelta(hours=23)
                and job[2] is None
            )


def test_provider_failure_has_durable_exponential_backoff(
    pg_app, recovery_case, monkeypatch
):
    controls.queued(pg_app, recovery_case)
    _, _, attempt_id, _ = recovery_case
    now = common.now()
    monkeypatch.setattr(common, "now", lambda: now)
    with (
        patch("requests.get", side_effect=requests.Timeout("synthetic failure")) as get,
        patch("requests.put") as put,
        pg_app.app_context(),
    ):
        assert worker.drain()["pending"] == 1
        assert worker.drain()["processed"] == 0
        with db.engine.connect() as observer:
            count, next_at = observer.execute(
                text(
                    "SELECT retry_count,next_attempt_at FROM mp_preference_revocations WHERE attempt_id=:id"
                ),
                {"id": attempt_id},
            ).one()
            assert count == 1 and next_at == now + timedelta(seconds=60)
        now += timedelta(seconds=61)
        assert worker.drain()["pending"] == 1
        assert get.call_count == 2
        put.assert_not_called()
        with db.engine.connect() as observer:
            count, next_at = observer.execute(
                text(
                    "SELECT retry_count,next_attempt_at FROM mp_preference_revocations WHERE attempt_id=:id"
                ),
                {"id": attempt_id},
            ).one()
            assert count == 2 and next_at == now + timedelta(seconds=120)


def test_unknown_remote_id_waits_for_lookup_without_network(pg_app, recovery_case):
    _, owner, attempt_id, _ = recovery_case
    with pg_app.app_context():
        credentials.disconnect(owner)
    with (
        patch("requests.get") as get,
        patch("requests.put") as put,
        patch("requests.post") as post,
        pg_app.app_context(),
    ):
        assert worker.drain()["pending"] == 1
        assert worker.drain()["processed"] == 0
        assert db.session.get(
            MPPreferenceRevocation, attempt_id
        ).next_attempt_at > common.now() + timedelta(minutes=14)
        get.assert_not_called()
        put.assert_not_called()
        post.assert_not_called()


def test_overlapping_batches_do_not_send_two_remote_mutations(pg_app, recovery_case):
    controls.queued(pg_app, recovery_case)
    get, put = controls.cases.remote(recovery_case[3])
    entered, release = threading.Event(), threading.Event()

    def slow_put(url, **kwargs):
        entered.set()
        assert release.wait(10)
        return put(url, **kwargs)

    def drain():
        with pg_app.app_context():
            return worker.drain()

    with (
        patch("requests.get", side_effect=get),
        patch("requests.put", side_effect=slow_put) as remote,
        ThreadPoolExecutor(1) as pool,
    ):
        future = pool.submit(drain)
        try:
            assert entered.wait(10)
            assert drain()["processed"] == 0
        finally:
            release.set()
        assert future.result(timeout=10)["confirmed"] == 1
        assert remote.call_count == 1


def test_stale_lease_queries_remote_and_does_not_repeat_already_applied_close(
    pg_app, recovery_case
):
    controls.queued(pg_app, recovery_case)
    _, _, attempt_id, payload = recovery_case
    with pg_app.app_context():
        job = db.session.get(MPPreferenceRevocation, attempt_id)
        job.claim_id, job.claimed_at = "b" * 32, common.now() - timedelta(minutes=3)
        db.session.commit()
    body = controls.cases.recovery.body(
        payload, expiration_date_to="2020-01-01T00:00:00Z"
    )
    with (
        patch(
            "requests.get",
            return_value=Mock(status_code=200, json=Mock(return_value=body)),
        ),
        patch("requests.put") as put,
        pg_app.app_context(),
    ):
        assert worker.drain()["confirmed"] == 1
        put.assert_not_called()


def test_multiple_known_candidates_are_closed_in_bounded_batches_without_clearing_review(
    pg_app, recovery_case
):
    controls.queued(pg_app, recovery_case)
    _, _, attempt_id, payload = recovery_case
    original = controls.cases.recovery.body(payload)
    second = {
        **original,
        "id": "123-extra",
        "init_point": "https://www.mercadopago.com.co/?pref_id=123-extra",
    }
    bodies = {original["id"]: original, second["id"]: second}
    with pg_app.app_context():
        db.session.add(
            MPPreferenceRecoveryEvent(
                attempt_id=attempt_id,
                actor_id=recovery_case[1],
                outcome="ambiguous",
                candidate_ids=list(bodies),
                created_at=common.now(),
            )
        )
        db.session.commit()

    def get(url, **kwargs):
        return Mock(
            status_code=200, json=Mock(return_value=dict(bodies[url.rsplit("/", 1)[1]]))
        )

    def put(url, **kwargs):
        bodies[url.rsplit("/", 1)[1]].update(kwargs["json"])
        return Mock(status_code=200)

    with (
        patch("requests.get", side_effect=get),
        patch("requests.put", side_effect=put) as remote,
        pg_app.app_context(),
    ):
        assert worker.drain(limit=1)["pending"] == 1
        assert remote.call_count == 1
        assert worker.drain(limit=1)["confirmed"] == 1
        assert remote.call_count == 2
        from app.services.marketplace_mp_preference_state import has_hold

        assert has_hold(recovery_case[0][0][1])
        assert worker.drain()["processed"] == 0


def test_locked_queue_row_is_skipped_without_waiting_for_other_worker(
    pg_app, recovery_case
):
    controls.queued(pg_app, recovery_case)
    attempt_id = recovery_case[2]

    def process():
        from app.services.marketplace_mp_revocation import process

        with pg_app.app_context():
            return process(attempt_id, scheduled=True)

    with pg_app.app_context(), db.engine.connect() as observer:
        observer.execute(
            text(
                "SELECT attempt_id FROM mp_preference_revocations WHERE attempt_id=:id FOR UPDATE"
            ),
            {"id": attempt_id},
        )
        with patch("requests.get") as get, ThreadPoolExecutor(1) as pool:
            future = pool.submit(process)
            try:
                assert future.result(timeout=3) is None
                get.assert_not_called()
            finally:
                observer.rollback()


def test_schedule_migration_preserves_existing_intents_events_and_old_column_hashes(
    pg_app, recovery_case
):
    from importlib import import_module

    from alembic.migration import MigrationContext
    from alembic.operations import Operations

    from scripts.marketplace.apply_mp_preferences_local import snapshots

    controls.queued(pg_app, recovery_case)
    migration = import_module("migrations.versions.4f7ab1c2d3e4_mp_revocation_schedule")
    tables = [
        "mp_preference_revocations",
        "mp_preference_revocation_events",
        "mp_preference_attempts",
        "mp_preference_recoveries",
    ]
    with pg_app.app_context():
        db.session.remove()
        # Solo la migración bajo prueba; no bajar revisiones posteriores con datos.
        with db.engine.connect() as observer:
            transaction = observer.begin()
            try:
                with Operations.context(MigrationContext.configure(observer)):
                    migration.downgrade()
                    before = snapshots(observer, tables, exclude_retry=True)
                    migration.upgrade()
                    assert snapshots(observer, tables, exclude_retry=True) == before
                    assert (
                        observer.execute(
                            text(
                                "SELECT count(*) FROM mp_preference_revocations WHERE retry_count<>0 OR next_attempt_at IS NOT NULL"
                            )
                        ).scalar_one()
                        == 0
                    )
            finally:
                transaction.rollback()


def test_invalid_candidate_does_not_delay_closing_other_known_candidates(
    pg_app, recovery_case
):
    controls.queued(pg_app, recovery_case)
    _, owner, attempt_id, payload = recovery_case
    get, put = controls.cases.remote(payload)
    invalid = controls.cases.recovery.body(
        payload,
        id="000-invalid",
        collector_id=999,
        init_point="https://www.mercadopago.com.co/?pref_id=000-invalid",
    )
    with pg_app.app_context():
        db.session.add(
            MPPreferenceRecoveryEvent(
                attempt_id=attempt_id,
                actor_id=owner,
                outcome="invalid",
                candidate_ids=["000-invalid"],
                created_at=common.now(),
            )
        )
        db.session.commit()

    def read(url, **kwargs):
        if url.endswith("/000-invalid"):
            return Mock(status_code=200, json=Mock(return_value=invalid))
        return get(url, **kwargs)

    with (
        patch("requests.get", side_effect=read),
        patch("requests.put", side_effect=put) as remote,
        pg_app.app_context(),
    ):
        assert worker.drain()["pending"] == 1
        remote.assert_not_called()
        assert (
            worker.drain()["pending"] == 1
        )  # El ID inválido sigue requiriendo revisión.
        assert remote.call_count == 1
        assert (
            db.session.execute(
                text(
                    "SELECT count(*) FROM mp_preference_revocation_events WHERE attempt_id=:id AND outcome='confirmed'"
                ),
                {"id": attempt_id},
            ).scalar_one()
            == 1
        )


def test_bad_snapshot_is_deferred_without_rewriting_intent_or_blocking_next_tick(
    pg_app, recovery_case
):
    controls.queued(pg_app, recovery_case)
    from app.services import marketplace_mp_preference_state as state

    with (
        patch.object(state, "payload_digest", return_value="bad-snapshot"),
        patch("requests.get") as get,
        pg_app.app_context(),
    ):
        assert worker.drain()["errors"] == 1
        assert worker.drain()["errors"] == 0
        get.assert_not_called()
        job = db.session.get(MPPreferenceRevocation, recovery_case[2])
        assert job.claim_id is None and job.retry_count == 1
        assert job.next_attempt_at > common.now() + timedelta(minutes=59)


def test_failure_persisting_remote_result_leaves_claim_and_retry_uses_get(
    pg_app, recovery_case, monkeypatch
):
    controls.queued(pg_app, recovery_case)
    get, put = controls.cases.remote(recovery_case[3])
    now = common.now()
    monkeypatch.setattr(common, "now", lambda: now)
    with (
        patch("requests.get", side_effect=get),
        patch("requests.put", side_effect=put) as remote,
        pg_app.app_context(),
    ):
        commit = db.session.commit
        calls = 0

        def fail_result():
            nonlocal calls
            calls += 1
            if calls == 2:
                db.session.flush()
                raise RuntimeError("synthetic failure after result SQL")
            return commit()

        with patch.object(db.session, "commit", side_effect=fail_result):
            assert worker.drain()["errors"] == 1
        job = db.session.get(MPPreferenceRevocation, recovery_case[2])
        assert job.claim_id is not None and job.next_attempt_at == now + timedelta(
            minutes=2
        )
        assert worker.drain()["processed"] == 0
        now += timedelta(seconds=121)
        assert worker.drain()["confirmed"] == 1
        assert remote.call_count == 1
