"""El smoke de la app antigua solo puede apuntar a la base sintética de CI."""
import importlib.util
from pathlib import Path

import pytest

SCRIPT = Path(__file__).resolve().parents[1] / 'scripts' / 'marketplace' / 'test_m1_app_recovery_smoke.py'
spec = importlib.util.spec_from_file_location('m1_app_smoke', SCRIPT)
smoke = importlib.util.module_from_spec(spec)
spec.loader.exec_module(smoke)


@pytest.mark.parametrize('url', [
    '',
    'postgresql://orderfox:test@remote.example:5432/orderfox_m1_test',
    'postgresql://orderfox:test@127.0.0.1:5432/production',
    'postgresql://orderfox:test@127.0.0.1:5432/orderfox_m1_test?hostaddr=192.0.2.1',
    'postgresql://orderfox:test@localhost:5432/orderfox_m1_test',
    'postgresql://other:test@127.0.0.1:5432/orderfox_m1_test',
])
def test_rejects_dangerous_urls(url):
    with pytest.raises(ValueError, match='sintética'):
        smoke.validate_url(url)


@pytest.mark.parametrize('database', ['orderfox_m1_test', 'orderfox_full_restore_m1_test', 'orderfox_m2_draft_test'])
def test_only_synthetic_ci_database_is_accepted(database):
    url = f'postgresql://orderfox:test@127.0.0.1:5432/{database}'
    assert smoke.validate_url(url).database == database


def test_refuses_to_run_without_ci(monkeypatch):
    monkeypatch.delenv('CI', raising=False)
    monkeypatch.setenv('M1_APP_SYNTHETIC_ONLY', 'yes')
    with pytest.raises(RuntimeError, match='exclusivo'):
        smoke.run()
