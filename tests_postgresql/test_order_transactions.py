"""BACKLOG 2.1/VLZ-57: un pedido por reintento y ninguna escritura parcial."""
from concurrent.futures import ThreadPoolExecutor
from threading import Barrier, Lock, local

import pytest
from sqlalchemy import event, text
from sqlalchemy.orm import Session

from .scenario import snapshot

pytestmark = pytest.mark.integration
URL = '/api/v1/marketplace/orders'


def test_concurrent_same_key_creates_one_complete_order(scenario, monkeypatch):
    from app.models import db
    from app.services import marketplace_checkout_service as checkout

    barrier, state, lock = Barrier(2, timeout=10), local(), Lock()
    backends = []
    original = checkout._existing

    def synchronized_lookup(*args):
        result = original(*args)  # Ejecutar la consulta REAL, no simularla.
        if not getattr(state, 'looked_up', False):
            state.looked_up = True
            assert result is None
            backend = db.session.execute(text('SELECT pg_backend_pid()')).scalar_one()
            with lock:
                backends.append(backend)
            barrier.wait()  # Ambos han leído "no existe" antes de crear.
        return result

    monkeypatch.setattr(checkout, '_existing', synchronized_lookup)

    def request():
        with scenario.app.test_client() as client:
            response = client.post(URL, json=scenario.body, headers=scenario.headers)
            return response.status_code, response.get_json()

    with ThreadPoolExecutor(max_workers=2) as workers:
        futures = [workers.submit(request) for _ in range(2)]
        responses = [future.result(timeout=25) for future in futures]
    assert sorted(status for status, _ in responses) == [200, 201], responses
    data = [body['data'] for _, body in responses]
    assert all(body['success'] is True for _, body in responses)
    assert len({result['order']['id'] for result in data}) == 1
    assert sorted(result['created'] for result in data) == [False, True]
    assert all(result['totals']['total'] == scenario.total for result in data)
    assert len(set(backends)) == 2, 'Workers must use independent PostgreSQL connections'
    observed = scenario.observe()
    assert observed['backend'] not in backends
    assert {key: observed[key] for key in ('orders', 'items', 'events', 'counter_rows', 'counter')} == {
        'orders': 1, 'items': 1, 'events': 1, 'counter_rows': 1, 'counter': 1,
    }
    with scenario.observer.connect() as connection:
        row = connection.execute(text('SELECT id, total, status, paid_at FROM orders '
                                      'WHERE restaurant_id=:store'), {'store': scenario.store_id}).one()
        assert (row.id, row.total, row.status, row.paid_at) == (
            data[0]['order']['id'], scenario.total, 'pending', None,
        )


@pytest.mark.parametrize('existing_counter', [False, True])
def test_failure_after_partial_writes_rolls_back_every_component(scenario, existing_counter):
    from datetime import date
    from app.models import OrderCounter, db

    if existing_counter:
        with scenario.app.app_context():
            db.session.add(OrderCounter(restaurant_id=scenario.store_id, date=date.today(), counter=7))
            db.session.commit()
    before, written = scenario.observe(), []

    class InjectedFailure(RuntimeError):
        pass

    def fail_after_writes(session, context):
        current = snapshot(session.connection(), scenario.store_id)
        if current['orders'] == current['items'] == current['events'] == 1:
            written.append(current)
            raise InjectedFailure('Controlled failure after actual SQL writes, before commit')

    event.listen(Session, 'after_flush_postexec', fail_after_writes)
    try:
        with scenario.app.test_client() as client, pytest.raises(InjectedFailure):
            client.post(URL, json=scenario.body, headers=scenario.headers)
    finally:
        event.remove(Session, 'after_flush_postexec', fail_after_writes)
    assert len(written) == 1, 'Fault must occur after order, lines and event reached PostgreSQL'
    assert written[0]['counter'] == before['counter'] + 1
    after = scenario.observe()
    assert after['backend'] != written[0]['backend']
    assert {k: after[k] for k in before if k != 'backend'} == {
        k: before[k] for k in before if k != 'backend'
    }, 'Rollback must restore rows and counter, including a newly created counter'
    # La clave y el contador deben poder reutilizarse después del rollback.
    with scenario.app.test_client() as client:
        retry = client.post(URL, json=scenario.body, headers=scenario.headers)
    assert retry.status_code == 201, retry.get_data(as_text=True)
    final = scenario.observe()
    assert final['orders'] == final['items'] == final['events'] == 1
    assert final['counter'] == before['counter'] + 1
