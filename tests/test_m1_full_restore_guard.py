"""No ejecutar el ensayo de restauración fuera de los destinos ficticios de CI."""
from pathlib import Path

import pytest

from scripts.marketplace import test_m1_full_restore as full


@pytest.fixture
def enabled(monkeypatch, tmp_path):
    old = tmp_path / 'orderfox-old-app'
    old.mkdir()
    values = {'CI': 'true', 'GITHUB_ACTIONS': 'true',
              'M1_FULL_RECOVERY_SYNTHETIC_ONLY': 'yes', 'RUNNER_TEMP': str(tmp_path),
              'M1_OLD_APP_DIR': str(old),
              'M1_FULL_RECOVERY_SOURCE_URL': 'postgresql://orderfox:fake@127.0.0.1:5432/orderfox_m1_test',
              'M1_FULL_RECOVERY_TARGET_URL': 'postgresql://orderfox:fake@127.0.0.1:5432/orderfox_full_restore_m1_test'}
    for key, value in values.items():
        monkeypatch.setenv(key, value)
    return values


def test_explicit_ci_and_exact_test_databases_accepted(enabled):
    source, target, old = full.validate_setup()
    assert source.database == full.SOURCE and target.database == full.TARGET
    assert old == Path(enabled['M1_OLD_APP_DIR'])


@pytest.mark.parametrize('key', ['CI', 'GITHUB_ACTIONS', 'M1_FULL_RECOVERY_SYNTHETIC_ONLY'])
def test_must_be_explicitly_enabled_in_github_ci(enabled, monkeypatch, key):
    monkeypatch.delenv(key)
    with pytest.raises(RuntimeError, match='exclusivo'):
        full.run()


@pytest.mark.parametrize('key,url', [
    ('M1_FULL_RECOVERY_SOURCE_URL', 'postgresql://orderfox:fake@remote:5432/orderfox_m1_test'),
    ('M1_FULL_RECOVERY_SOURCE_URL', 'postgresql://orderfox:fake@127.0.0.1:5432/production'),
    ('M1_FULL_RECOVERY_TARGET_URL', 'postgresql://orderfox:fake@127.0.0.1:5432/orderfox_m1_test'),
    ('M1_FULL_RECOVERY_TARGET_URL', 'postgresql://orderfox:fake@localhost:5432/orderfox_full_restore_m1_test'),
    ('M1_FULL_RECOVERY_TARGET_URL', 'postgresql://orderfox:fake@127.0.0.1:5432/orderfox_full_restore_m1_test?host=remote'),
    ('M1_FULL_RECOVERY_TARGET_URL', 'postgresql://orderfox:other@127.0.0.1:5432/orderfox_full_restore_m1_test'),
])
def test_rejects_untrusted_destinations_before_connecting(enabled, monkeypatch, key, url):
    monkeypatch.setenv(key, url)
    monkeypatch.setattr(full, 'create_engine', lambda *a, **k: pytest.fail('intentó conectar'))
    with pytest.raises(ValueError):
        full.run()


def test_old_app_path_cannot_escape_runner_temp(enabled, monkeypatch, tmp_path):
    monkeypatch.setenv('M1_OLD_APP_DIR', str(tmp_path))
    monkeypatch.setattr(full, 'create_engine', lambda *a, **k: pytest.fail('intentó conectar'))
    with pytest.raises(ValueError, match='Fuente anterior'):
        full.run()
