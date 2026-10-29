"""La prueba de instancia persistente también debe reiniciar el servicio de CI."""
import pytest

from scripts.marketplace import test_m1_same_app_outage as same


def test_misma_instancia_en_secuencia_y_reinicio(monkeypatch):
    calls = []
    monkeypatch.setattr(same, 'docker', lambda *args: calls.append(args[0]))
    monkeypatch.setattr(same, 'wait_until_ready', lambda target: calls.append('ready'))
    same.rehearse('fake-target', 'a' * 64, lambda: calls.append('healthy'), lambda: calls.append('offline'))
    assert calls == ['healthy', 'stop', 'offline', 'start', 'ready', 'healthy']


def test_reinicia_si_la_app_no_detecta_la_caida(monkeypatch):
    calls = []
    monkeypatch.setattr(same, 'docker', lambda *args: calls.append(args[0]))
    monkeypatch.setattr(same, 'wait_until_ready', lambda target: calls.append('ready'))

    def fails():
        raise RuntimeError('falló la comprobación')

    with pytest.raises(RuntimeError, match='falló la comprobación'):
        same.rehearse('fake-target', 'a' * 64, lambda: calls.append('healthy'), fails)
    assert calls == ['healthy', 'stop', 'start', 'ready']


def test_no_se_inicia_fuera_del_entorno_aprobado(monkeypatch):
    monkeypatch.delenv('GITHUB_ACTIONS', raising=False)
    monkeypatch.setattr(same, 'verify_container', lambda c: pytest.fail('no debe consultar Docker'))
    with pytest.raises(RuntimeError, match='solo'):
        same.run()
