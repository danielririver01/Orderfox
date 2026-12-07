"""Crear, verificar y destruir un PostGIS NUEVO; nunca usar servicios existentes."""
import argparse
import json
import os
import secrets
import subprocess
import sys
import tempfile
import time
from pathlib import Path

import psycopg2

from .pg_identity import IMAGE, checked_out_commit, inspect_service
from .pg_process import clean_environment
from .provision_postgresql import main as provision

ROOT = Path(__file__).resolve().parents[2]


def select_tests(paths=None, *, all_tests=False):
    """Solo archivos/node IDs propios; la suite entera requiere opt-in explícito."""
    if all_tests:
        if paths:
            raise ValueError('No combinar selección de archivos con --all')
        return ['tests_postgresql']
    if not isinstance(paths, (list, tuple)) or not paths:
        raise ValueError('Se requiere seleccionar archivos/casos con --tests o usar --all explícitamente')
    selected = []
    for value in paths:
        if not isinstance(value, str) or any(ord(c) < 32 or ord(c) == 127 for c in value):
            raise ValueError('Selector de prueba inválido')
        filename, separator, node = value.partition('::')
        candidate = (ROOT / filename).resolve()
        if (not candidate.is_relative_to(ROOT / 'tests_postgresql')
                or not candidate.is_file() or candidate.suffix != '.py'
                or not candidate.name.startswith('test_') or (separator and not node)):
            raise ValueError('Seleccionar solo archivos/casos existentes de tests_postgresql')
        normalized = candidate.relative_to(ROOT).as_posix() + (separator + node if separator else '')
        if normalized not in selected:
            selected.append(normalized)
    return selected


def pytest_command(artifacts, selection):
    return [sys.executable, '-B', '-m', 'pytest', '-c', 'pytest-postgresql.ini', *selection,
            '--no-cov', '-p', 'no:cacheprovider', '--junitxml=' + str(artifacts / 'postgresql.xml')]


def docker(*args, env=None, check=True):
    return subprocess.run(['docker', *args], env=env, check=check, capture_output=True,
                          text=True, encoding='utf-8', errors='replace', timeout=30)


def wait_removed(container):
    # --rm retira el contenedor de forma asíncrona después de docker stop.
    for _ in range(50):
        if docker('inspect', container, check=False).returncode != 0:
            return
        time.sleep(.1)
    raise RuntimeError('Disposable container was not removed')


def run(artifacts, tests=None, *, all_tests=False):
    selection = select_tests(tests, all_tests=all_tests)  # Antes de cualquier llamada a Docker.
    if os.environ.get('GITHUB_ACTIONS') == 'true':
        raise ValueError('Use the dedicated service job in GitHub Actions')
    context = docker('context', 'inspect').stdout
    endpoint = json.loads(context)[0]['Endpoints']['docker']['Host']
    if not endpoint.startswith(('npipe://', 'unix://')):
        raise ValueError('Local runner refuses remote Docker engines')
    before = set(docker('ps', '-q', '--no-trunc').stdout.split())
    image_id = docker('image', 'inspect', IMAGE, '--format', '{{.Id}}').stdout.strip()
    nonce = secrets.token_hex(12)
    root = Path(tempfile.mkdtemp(prefix='velzia-local-postgresql-' + nonce + '-')).resolve()
    artifacts = artifacts.resolve()
    artifacts.mkdir(parents=True, exist_ok=True)
    (artifacts / 'selection.json').write_text(json.dumps({'tests': selection}, indent=2), encoding='utf-8')
    print('Selected PostgreSQL tests: ' + ', '.join(selection), flush=True)
    os.environ['PYTHON_DOTENV_DISABLED'] = '1'
    os.environ.update(TEST_POSTGRESQL_PROVIDER='local-docker', TEST_POSTGRESQL_NONCE=nonce,
                      TEST_POSTGRESQL_ROOT=str(root), TEST_POSTGRESQL_EXPECTED_SHA=checked_out_commit(),
                      PG_TEST_ADMIN_PASSWORD=secrets.token_urlsafe(32))
    environment = dict(os.environ, POSTGRES_PASSWORD=os.environ['PG_TEST_ADMIN_PASSWORD'])
    container, manifest, result = None, None, None
    try:
        container = docker(
            'run', '--detach', '--rm', '--pull=never', '--name', 'velzia-pg-test-' + nonce,
            '--label', 'shop.velzia.test.run=' + nonce,
            '--label', 'shop.velzia.test.purpose=postgresql-transactions',
            '--publish', '127.0.0.1::5432', '--env', 'POSTGRES_USER=velzia_ci_admin',
            '--env', 'POSTGRES_DB=velzia_ci_control', '--env', 'POSTGRES_PASSWORD', IMAGE,
            env=environment,
        ).stdout.strip()
        ports = json.loads(docker('inspect', '--format', '{{json .NetworkSettings.Ports}}', container).stdout)
        port = int(ports['5432/tcp'][0]['HostPort'])
        inspect_service(container, port, nonce)
        os.environ.update(TEST_POSTGRESQL_CONTAINER_ID=container, TEST_POSTGRESQL_PORT=str(port))
        deadline = time.monotonic() + 60
        while docker('exec', container, 'pg_isready', '-h', '127.0.0.1', '-p', '5432', '-U', 'velzia_ci_admin',
                     '-d', 'velzia_ci_control', check=False).returncode:
            if time.monotonic() >= deadline:
                raise RuntimeError('Disposable PostGIS did not become ready')
            time.sleep(1)
        print('Owned disposable service is ready on TCP; provisioning restricted target.', flush=True)
        _target, manifest = provision()
        print(f'Local disposable PostGIS verified: image={image_id}, port={port}, nonce={nonce}', flush=True)
        os.environ.pop('PG_TEST_ADMIN_PASSWORD', None)
        child_env = clean_environment(os.environ)
        child_env['PYTHONIOENCODING'] = 'utf-8'
        completed = subprocess.run(
            pytest_command(artifacts, selection),
            cwd=ROOT, env=child_env, capture_output=True, text=True, encoding='utf-8',
            errors='replace', timeout=180, check=False,
        )
        (artifacts / 'postgresql.log').write_text(completed.stdout + completed.stderr, encoding='utf-8')
        print(completed.stdout[-14000:], flush=True)
        if completed.stderr:
            print(completed.stderr[-3000:], flush=True)
        result = completed.returncode
        print(f'POSTGRESQL_EXIT={result}', flush=True)
    finally:
        if container:
            # El borrado es solo del ID devuelto por este docker run, después de
            # comprobar etiquetas, imagen, mounts anónimos y binding de loopback.
            inspect_service(container, int(os.environ['TEST_POSTGRESQL_PORT']), nonce)
            docker('stop', '--time', '10', container)
            wait_removed(container)
            if not before <= set(docker('ps', '-q', '--no-trunc').stdout.split()):
                raise RuntimeError('An existing container stopped during the test run')
            print('Cleanup verified: owned container removed; previous running containers preserved.', flush=True)
        if manifest and manifest.exists():
            manifest.unlink()
            manifest.parent.rmdir()
        # Nunca borrado recursivo ni limpieza de rutas construidas sin validar.
        if root.is_relative_to(Path(tempfile.gettempdir()).resolve()) and root.name.startswith(
            'velzia-local-postgresql-' + nonce + '-'
        ):
            root.rmdir()
    return result


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--artifacts', type=Path, default=Path('.pytest_cache/postgresql'))
    selection = parser.add_mutually_exclusive_group(required=True)
    selection.add_argument('--tests', nargs='+', metavar='FILE_OR_NODE_ID')
    selection.add_argument('--all', dest='all_tests', action='store_true', help='Toda la suite PostGIS, explícitamente')
    args = parser.parse_args()
    try:
        raise SystemExit(run(args.artifacts, args.tests, all_tests=args.all_tests))
    except Exception as exc:  # noqa: BLE001 - Evitar volcar credenciales de drivers o Docker.
        detail = ''
        if isinstance(exc, (psycopg2.OperationalError, ValueError)):
            detail = str(exc)
            for key in ('PG_TEST_ADMIN_PASSWORD', 'TEST_POSTGRESQL_URL'):
                secret = os.environ.get(key)
                if secret:
                    detail = detail.replace(secret, '[redacted]')
        raise SystemExit(f'Disposable PostgreSQL runner failed ({type(exc).__name__}); '
                         f'no existing DB used. {detail}') from None
