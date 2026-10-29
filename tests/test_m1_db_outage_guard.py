"""Guardas y reinicio garantizado para el apagado del contenedor CI ficticio."""
import json
from types import SimpleNamespace

import pytest

from scripts.marketplace import test_m1_db_outage as outage


@pytest.fixture
def enabled(monkeypatch, tmp_path):
    old = tmp_path / 'orderfox-old-app'
    old.mkdir()
    values = {'CI': 'true', 'GITHUB_ACTIONS': 'true', 'RUNNER_ENVIRONMENT': 'github-hosted',
              'GITHUB_JOB': 'test', 'GITHUB_RUN_ID': '12345678',
              'M1_DB_OUTAGE_SYNTHETIC_ONLY': 'yes', 'M1_FULL_RECOVERY_SYNTHETIC_ONLY': 'yes',
              'RUNNER_TEMP': str(tmp_path), 'M1_OLD_APP_DIR': str(old),
              'M1_FULL_RECOVERY_SOURCE_URL': 'postgresql://orderfox:fake@127.0.0.1:5432/orderfox_m1_test',
              'M1_FULL_RECOVERY_TARGET_URL': 'postgresql://orderfox:fake@127.0.0.1:5432/orderfox_full_restore_m1_test',
              'M1_CI_POSTGRES_CONTAINER_ID': 'a' * 64}
    for key, value in values.items():
        monkeypatch.setenv(key, value)
    return values


@pytest.mark.parametrize('key', ['CI', 'GITHUB_ACTIONS', 'RUNNER_ENVIRONMENT', 'GITHUB_JOB',
                                 'GITHUB_RUN_ID', 'M1_DB_OUTAGE_SYNTHETIC_ONLY'])
def test_no_docker_sin_guardas_de_ci(enabled, monkeypatch, key):
    monkeypatch.delenv(key)
    monkeypatch.setattr(outage, 'docker', lambda *args: pytest.fail('se llamó Docker'))
    with pytest.raises(RuntimeError):
        outage.run()


@pytest.mark.parametrize('container', ['', 'postgres', 'a' * 11, 'a' * 65, 'g' * 64, '-a' * 32])
def test_rechaza_ids_invalidos_antes_de_docker(enabled, monkeypatch, container):
    monkeypatch.setenv('M1_CI_POSTGRES_CONTAINER_ID', container)
    monkeypatch.setattr(outage, 'docker', lambda *args: pytest.fail('se llamó Docker'))
    with pytest.raises(ValueError):
        outage.run()


def test_rechaza_bd_no_sintetica_antes_de_docker(enabled, monkeypatch):
    monkeypatch.setenv('M1_FULL_RECOVERY_TARGET_URL', 'postgresql://orderfox:fake@remote:5432/production')
    monkeypatch.setattr(outage, 'docker', lambda *args: pytest.fail('se llamó Docker'))
    with pytest.raises(ValueError):
        outage.run()


def test_identidad_y_estado_del_contenedor_se_validan_antes_de_detener(monkeypatch):
    container = 'a' * 64
    doc = {'Id': container, 'Config': {'Image': 'postgis/postgis:14-3.4'},
           'State': {'Running': True}, 'NetworkSettings': {'Ports': {
               '5432/tcp': [{'HostIp': '0.0.0.0', 'HostPort': '5432'}]}}}
    monkeypatch.setattr(outage, 'docker', lambda *args: SimpleNamespace(stdout=json.dumps([doc])))
    outage.verify_container(container)
    doc['Config']['Image'] = 'otro:imagen'
    with pytest.raises(RuntimeError):
        outage.verify_container(container)
    doc['Config']['Image'] = 'postgis/postgis:14-3.4'
    doc['State']['Running'] = False
    with pytest.raises(RuntimeError):
        outage.verify_container(container)
    doc['State']['Running'] = True
    doc['NetworkSettings']['Ports']['5432/tcp'][0]['HostPort'] = '5433'
    with pytest.raises(RuntimeError):
        outage.verify_container(container)


def test_reinicia_si_el_smoke_de_caida_falla(monkeypatch):
    calls = []
    monkeypatch.setattr(outage, 'verify_container', lambda c: calls.append('verified'))
    monkeypatch.setattr(outage, 'docker', lambda *args: calls.append(args[0]))
    monkeypatch.setattr(outage, 'wait_until_ready', lambda target: calls.append('ready'))

    def smoke(target, old_app, mode):
        calls.append(mode)
        if mode == 'database_offline':
            raise RuntimeError('fallo en prueba')
    monkeypatch.setattr(outage, 'old_app_smoke', smoke)
    with pytest.raises(RuntimeError, match='fallo en prueba'):
        outage.rehearse('target', 'old', 'a' * 64)
    assert calls == ['verified', 'healthy', 'stop', 'database_offline', 'start', 'ready']


def test_reinicia_incluso_si_stop_devuelve_error(monkeypatch):
    calls = []
    monkeypatch.setattr(outage, 'verify_container', lambda c: None)
    monkeypatch.setattr(outage, 'old_app_smoke', lambda target, old, mode: calls.append(mode))
    monkeypatch.setattr(outage, 'wait_until_ready', lambda target: calls.append('ready'))

    def docker(*args):
        calls.append(args[0])
        if args[0] == 'stop':
            raise RuntimeError('falló stop')
    monkeypatch.setattr(outage, 'docker', docker)
    with pytest.raises(RuntimeError, match='falló stop'):
        outage.rehearse('target', 'old', 'a' * 64)
    assert calls == ['healthy', 'stop', 'start', 'ready']


def test_secuencia_salud_caida_y_recuperacion(monkeypatch):
    calls = []
    monkeypatch.setattr(outage, 'verify_container', lambda c: calls.append('verified'))
    monkeypatch.setattr(outage, 'old_app_smoke', lambda target, old, mode: calls.append(mode))
    monkeypatch.setattr(outage, 'docker', lambda *args: calls.append(args[0]))
    monkeypatch.setattr(outage, 'wait_until_ready', lambda target: calls.append('ready'))
    outage.rehearse('target', 'old', 'a' * 64)
    assert calls == ['verified', 'healthy', 'stop', 'database_offline', 'start', 'ready', 'healthy']
