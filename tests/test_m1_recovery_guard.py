"""Nadie debe redirigir el simulacro a una base no autorizada."""
import importlib.util
from pathlib import Path

import pytest

SCRIPT = Path(__file__).resolve().parents[1] / 'scripts' / 'marketplace' / 'test_m1_recovery.py'
spec = importlib.util.spec_from_file_location('m1_recovery_test_script', SCRIPT)
recovery = importlib.util.module_from_spec(spec)
spec.loader.exec_module(recovery)


@pytest.mark.parametrize('url', [
    '',
    'postgresql://orderfox:secret@remote.example:5432/orderfox_recovery_src_m1_test',
    'postgresql://orderfox:secret@127.0.0.1:5432/production',
    'postgresql://orderfox:secret@127.0.0.1:5433/orderfox_recovery_src_m1_test',
    'postgresql://orderfox:secret@127.0.0.1:5432/orderfox_recovery_src_m1_test?host=remote.example',
    'postgresql://orderfox:secret@127.0.0.1:5432/orderfox_recovery_src_m1_test?hostaddr=192.0.2.1',
    'postgresql://orderfox:secret@localhost:5432/orderfox_recovery_src_m1_test',
    'postgresql://other:secret@127.0.0.1:5432/orderfox_recovery_src_m1_test',
    'postgresql://orderfox@127.0.0.1:5432/orderfox_recovery_src_m1_test',
])
def test_rejects_untrusted_target(url):
    with pytest.raises(ValueError, match='simulacro'):
        recovery.validated_url(url, recovery.SOURCE)


def test_accepts_only_explicit_local_synthetic_database():
    url = 'postgresql://orderfox:synthetic@127.0.0.1:5432/orderfox_recovery_src_m1_test'
    assert recovery.validated_url(url, recovery.SOURCE).database == recovery.SOURCE
    with pytest.raises(ValueError):
        recovery.validated_url(url, recovery.TARGET)


def test_not_enabled_outside_ci(monkeypatch):
    monkeypatch.delenv('CI', raising=False)
    monkeypatch.setenv('M1_RECOVERY_SYNTHETIC_ONLY', 'yes')
    with pytest.raises(RuntimeError, match='exclusivo'):
        recovery.run()


def test_pg_environment_is_explicit_and_does_not_inherit_overrides(monkeypatch):
    monkeypatch.setenv('PGHOSTADDR', '192.0.2.1')
    monkeypatch.setenv('PGSERVICE', 'production')
    url = recovery.validated_url(
        'postgresql://orderfox:synthetic@127.0.0.1:5432/orderfox_recovery_src_m1_test',
        recovery.SOURCE,
    )
    env = recovery.clean_environment(url)
    assert env['PGHOST'] == '127.0.0.1'
    assert 'PGHOSTADDR' not in env and 'PGSERVICE' not in env
