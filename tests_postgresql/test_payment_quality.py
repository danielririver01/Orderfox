"""Revisión contra requisitos: contención real y oráculos que detectan mutantes."""

import threading
import time
from concurrent.futures import ThreadPoolExecutor

import pytest
from sqlalchemy import text

from app.models import db
from app.models.marketplace_payment import LedgerEntry
from app.services import marketplace_payment_service as service

from . import test_payment_ledger as ledger

payment_case = ledger.payment_case

pytestmark = pytest.mark.integration


def test_replay_workers_really_overlap_while_waiting_for_database_locks(
    pg_app, payment_case
):
    payload = ledger.observation(payment_case)
    start = threading.Barrier(3)
    pids = []

    def worker():
        with pg_app.app_context():
            pids.append(
                db.session.execute(text("SELECT pg_backend_pid()")).scalar_one()
            )
            start.wait(timeout=10)
            return service.record_verified_event(
                payment_case[0], payment_case[0] + ":overlap", payload
            )

    with pg_app.app_context():
        db.session.execute(
            text("SELECT id FROM orders WHERE id=:id FOR UPDATE"),
            {"id": payment_case[1]},
        )
        pool = ThreadPoolExecutor(max_workers=2)
        jobs = [pool.submit(worker) for _ in range(2)]
        blocked = set()
        try:
            start.wait(timeout=10)
            deadline = time.monotonic() + 5
            while time.monotonic() < deadline:
                with db.engine.connect() as observer:
                    rows = observer.execute(
                        text(
                            "SELECT pid,wait_event_type FROM pg_stat_activity "
                            "WHERE pid IN (:one,:two)"
                        ),
                        {"one": pids[0], "two": pids[1]},
                    ).all()
                blocked = {row[0] for row in rows if row[1] == "Lock"}
                if len(blocked) == 2:
                    break
                time.sleep(0.02)
        finally:
            db.session.rollback()  # Libera el bloqueo incluso si la observación falla.
            pool.shutdown(wait=True)
        assert len(set(pids)) == 2
        assert blocked == set(pids), (
            "Ambos workers deben estar bloqueados simultáneamente en PostgreSQL"
        )
        results = [job.result(timeout=10) for job in jobs]
    assert results[0] == results[1]
    assert ledger.counts(pg_app, payment_case[1]) == (1, 1, 3)


@pytest.mark.parametrize(
    "mutation",
    ["omit_entries", "wrong_fee", "wrong_delivery", "wrong_reversal", "wrong_actor"],
)
def test_existing_money_oracles_detect_deliberately_broken_behaviour(
    pg_app, payment_case, monkeypatch, mutation
):
    original = service.append_approval
    original_reverse = service._reverse

    def broken_approval(payment, event):
        if mutation == "omit_entries":
            return
        original(payment, event)
        for row in db.session.new:
            if (
                isinstance(row, LedgerEntry)
                and mutation == "wrong_actor"
                and row.kind == "platform_fee"
            ):
                row.actor = "merchant"
            if isinstance(row, LedgerEntry) and (
                (mutation == "wrong_fee" and row.kind == "platform_fee")
                or (mutation == "wrong_delivery" and row.kind == "delivery_fund")
            ):
                row.amount += 1

    def omitted_reversal(payment, event):
        # El original se conserva para señalar exactamente qué comportamiento se sustituye.
        assert callable(original_reverse)

    monkeypatch.setattr(service, "append_approval", broken_approval)
    if mutation == "wrong_reversal":
        monkeypatch.setattr(service, "_reverse", omitted_reversal)
        oracle = ledger.test_full_refund_appends_exact_reversals_once_and_keeps_approval_claim
    else:
        oracle = ledger.test_duplicate_event_is_noop_and_each_peso_has_a_source
    # Un mutante debe romper las aserciones de negocio originales, no simplemente
    # lanzar un error cualquiera de conexión/importación/fixtures.
    with pytest.raises(AssertionError):
        oracle(pg_app, payment_case)
