"""Registro opt-in, límites del lote y protección del presupuesto de red."""

import time
from unittest.mock import Mock, patch

import pytest


def test_disabled_worker_never_opens_queue_or_network(app, monkeypatch):
    from app.services.marketplace_mp_revocation_worker import drain

    monkeypatch.setitem(app.config, "MP_CONNECT_REQUESTS_ENABLED", True)
    monkeypatch.setitem(app.config, "MP_CONNECT_REVOCATION_WORKER_ENABLED", False)
    with (
        patch("app.services.marketplace_mp_revocation_worker.due") as due,
        patch("requests.get") as get,
    ):
        assert drain()["enabled"] is False
    due.assert_not_called()
    get.assert_not_called()


@pytest.mark.parametrize(
    "worker,requests,registered",
    [
        (False, False, False),
        (True, False, False),
        (False, True, False),
        (True, True, True),
    ],
)
def test_registration_requires_both_flags_and_is_idempotent(
    app, monkeypatch, worker, requests, registered
):
    from app.services.marketplace_mp_revocation_worker import register

    monkeypatch.setitem(app.config, "MP_CONNECT_REVOCATION_WORKER_ENABLED", worker)
    monkeypatch.setitem(app.config, "MP_CONNECT_REQUESTS_ENABLED", requests)
    scheduler = Mock()
    scheduler.get_job.return_value = None
    register(scheduler)
    assert scheduler.add_job.call_count == int(registered)
    if registered:
        args = scheduler.add_job.call_args.kwargs
        assert args["max_instances"] == 1 and args["coalesce"] is True
        assert args["minutes"] == 1
        scheduler.get_job.return_value = object()
        register(scheduler)
        assert scheduler.add_job.call_count == 1


@pytest.mark.parametrize(
    "limit,budget", [(True, 20), (0, 20), (21, 20), (2, True), (2, 0), (2, 61)]
)
def test_batch_limits_reject_before_reading_queue(app, monkeypatch, limit, budget):
    from app.services.marketplace_mp_revocation_worker import drain

    monkeypatch.setitem(app.config, "MP_CONNECT_REVOCATION_WORKER_ENABLED", True)
    monkeypatch.setitem(app.config, "MP_CONNECT_REQUESTS_ENABLED", True)
    with (
        patch("app.services.marketplace_mp_revocation_worker.due") as due,
        pytest.raises(ValueError),
    ):
        drain(limit=limit, budget_seconds=budget)
    due.assert_not_called()


def test_budget_exhaustion_stops_before_another_job(app, monkeypatch):
    from app.services import marketplace_mp_revocation_worker as worker

    monkeypatch.setitem(app.config, "MP_CONNECT_REVOCATION_WORKER_ENABLED", True)
    monkeypatch.setitem(app.config, "MP_CONNECT_REQUESTS_ENABLED", True)
    with (
        patch.object(worker, "due", return_value=["first", "second"]),
        patch.object(worker, "process", return_value={"status": "pending"}) as process,
        patch.object(worker.time, "monotonic", side_effect=[0, 0, 30]),
    ):
        result = worker.drain(budget_seconds=25)
        assert result["processed"] == 1
        process.assert_called_once_with("first", scheduled=True, deadline=25)


def test_expired_network_budget_never_sends_update(app, monkeypatch):
    from app.services.marketplace_mp_client import MPConnectError
    from app.services.marketplace_mp_revocation_client import expire

    monkeypatch.setitem(app.config, "MP_CONNECT_REQUESTS_ENABLED", True)
    monkeypatch.setitem(app.config, "MP_CONNECT_ENCRYPTION_KEY", "0" * 32)
    with (
        patch("requests.get") as get,
        patch("requests.put") as put,
        pytest.raises(MPConnectError),
    ):
        expire("123-test", {}, Mock(), deadline=time.monotonic() - 1)
    get.assert_not_called()
    put.assert_not_called()


def test_registration_uses_scheduler_app_when_bootstrap_has_no_context():
    from flask import Flask

    from app.services import marketplace_mp_revocation_worker as worker

    application = Flask("isolated-mp-worker-registration")
    application.config.update(
        MP_CONNECT_REQUESTS_ENABLED=True, MP_CONNECT_REVOCATION_WORKER_ENABLED=True
    )
    scheduler = Mock(app=application)
    scheduler.get_job.return_value = None
    with patch.object(worker, "has_app_context", return_value=False):
        worker.register(scheduler)
    scheduler.add_job.assert_called_once()


def test_job_wrapper_enters_scheduler_context_and_register_keeps_existing_jobs():
    from flask import Flask

    from app.services import marketplace_mp_revocation_worker as worker
    from app.tasks import init_tasks

    application = Flask("isolated-mp-worker-run")
    scheduler = Mock(app=application)
    scheduler.get_job.return_value = None
    with (
        patch("app.extensions.scheduler", scheduler),
        patch.object(worker, "has_app_context", side_effect=[False, True]),
        patch.object(worker, "drain", return_value={"enabled": False}) as drain,
    ):
        assert worker.run() == {"enabled": False}
        drain.assert_called_once()
    with application.app_context(), patch.object(worker, "register") as register:
        init_tasks(scheduler)
        register.assert_called_once_with(scheduler)
        ids = {call.kwargs["id"] for call in scheduler.add_job.call_args_list}
        assert ids == {
            "manage_subscription_lifecycle",
            "expire_pending_orders",
            "scan_business_events",
            "expire_coupons",
            "send_subscription_reminders",
            "compute_platform_benchmarks",
            "send_reservation_reminders",
        }


def test_bad_job_is_deferred_and_does_not_stop_the_rest_of_the_batch(app, monkeypatch):
    from app.services import marketplace_mp_revocation_worker as worker

    monkeypatch.setitem(app.config, "MP_CONNECT_REQUESTS_ENABLED", True)
    monkeypatch.setitem(app.config, "MP_CONNECT_REVOCATION_WORKER_ENABLED", True)
    with (
        patch.object(worker, "due", return_value=["bad", "good"]),
        patch.object(
            worker,
            "process",
            side_effect=[
                RuntimeError("synthetic private failure"),
                {"status": "confirmed"},
            ],
        ),
        patch.object(worker, "_defer_error") as defer,
    ):
        result = worker.drain()
        assert result["errors"] == 1 and result["confirmed"] == 1
        defer.assert_called_once_with("bad")
