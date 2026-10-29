"""El ensayo de M1 no debe ejecutar comandos mientras esté deshabilitado."""
import os
import runpy
import subprocess
import sys
from pathlib import Path

import pytest


ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / 'scripts' / 'marketplace' / 'run_m1_mirror.py'


@pytest.mark.parametrize('database_url', [
    'postgresql://test:secret@127.0.0.1:5436/orderfox_mirror',
    'postgresql://test:secret@remote.example:5436/orderfox_mirror',
    'postgresql://test:secret@127.0.0.1:5436/orderfox_mirror?host=remote.example',
    '',
])
def test_mirror_is_disabled_before_any_subprocess_or_connection(monkeypatch, database_url, capsys):
    monkeypatch.setenv('MIRROR_DATABASE_URL', database_url)
    monkeypatch.setenv('M1_DUMP', 'any-backup.sql.gz')
    monkeypatch.setattr(subprocess, 'run', lambda *args, **kwargs: pytest.fail('ejecutó un comando'))
    monkeypatch.setattr(subprocess, 'Popen', lambda *args, **kwargs: pytest.fail('inició un proceso'))
    # El módulo se carga sin arrancar una aplicación ni importar un driver de BD.
    module = runpy.run_path(str(SCRIPT))
    assert module['main']() == 1
    captured = capsys.readouterr()
    assert 'deshabilitado' in captured.err
    assert 'secret' not in captured.err


def test_mirror_cli_fails_closed(tmp_path):
    # No se debe necesitar Docker, credenciales ni un archivo de respaldo.
    env = {'PATH': os.environ.get('PATH', ''), 'MIRROR_DATABASE_URL':
           'postgresql://test:secret@remote.example:5436/orderfox_mirror'}
    result = subprocess.run([sys.executable, str(SCRIPT)], env=env, cwd=tmp_path,
                            capture_output=True, text=True)
    assert result.returncode != 0
    assert 'deshabilitado' in result.stderr
    assert 'secret' not in result.stderr


def test_manual_workflow_cannot_access_sensitive_resources():
    workflow = (ROOT / '.github' / 'workflows' / 'mirror-m1.yml').read_text(encoding='utf-8')
    assert 'permissions: {}' in workflow
    assert 'exit 1' in workflow
    assert 'secrets.' not in workflow
    assert 'actions/checkout' not in workflow
    assert 'docker ' not in workflow
    assert 'ssh ' not in workflow
    assert 'scp ' not in workflow
