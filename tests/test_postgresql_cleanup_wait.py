"""Docker stop puede terminar antes de que --rm retire el contenedor."""
from types import SimpleNamespace

import pytest

from scripts.testing import run_local_postgresql as runner


def test_cleanup_waits_for_owned_container_removal(monkeypatch):
    results = iter((0, 0, 1))
    calls = []

    def inspect(*args, **kwargs):
        calls.append((args, kwargs))
        return SimpleNamespace(returncode=next(results))

    monkeypatch.setattr(runner, 'docker', inspect)
    monkeypatch.setattr(runner.time, 'sleep', lambda _: None)
    runner.wait_removed('owned-test-container')
    assert len(calls) == 3
    assert all(args == ('inspect', 'owned-test-container') and kwargs == {'check': False} for args, kwargs in calls)


def test_cleanup_fails_when_removal_does_not_finish(monkeypatch):
    monkeypatch.setattr(runner, 'docker', lambda *args, **kwargs: SimpleNamespace(returncode=0))
    monkeypatch.setattr(runner.time, 'sleep', lambda _: None)
    with pytest.raises(RuntimeError, match='not removed'):
        runner.wait_removed('owned-test-container')
