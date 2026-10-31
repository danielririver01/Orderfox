"""Apagar y reiniciar SOLO el contenedor PostGIS desechable de GitHub CI.

No ejecutar fuera de runners hospedados de GitHub. Se detiene el contenedor del
servicio de CI, no procesos de aplicación ni máquinas del usuario. No es un
sandbox contra quien manipule deliberadamente el entorno de ejecución.
"""
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import time

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
from scripts.marketplace.test_m1_full_restore import old_app_smoke, validate_setup  # noqa: E402
from scripts.marketplace.test_m1_recovery import clean_environment, require  # noqa: E402

STAGE = 'inicio'


def validate_outage_environment():
    if (os.environ.get('M1_DB_OUTAGE_SYNTHETIC_ONLY') != 'yes'
            or os.environ.get('GITHUB_ACTIONS') != 'true'
            or os.environ.get('CI') != 'true'
            or os.environ.get('RUNNER_ENVIRONMENT') != 'github-hosted'
            or os.environ.get('GITHUB_JOB') != 'test'
            or not os.environ.get('GITHUB_RUN_ID', '').isdigit()):
        raise RuntimeError('Caída permitida solo en el servicio desechable del job test de GitHub CI')
    _, target, old_app = validate_setup()
    container = os.environ.get('M1_CI_POSTGRES_CONTAINER_ID', '')
    if not re.fullmatch(r'[0-9a-f]{12,64}', container):
        raise ValueError('Identificador del contenedor de CI inválido')
    return target, old_app, container


def docker(*args):
    # No heredar DOCKER_HOST ni opciones que puedan redirigir el daemon.
    return subprocess.run(['docker', *args], env={'PATH': os.environ.get('PATH', '')},
                          check=True, capture_output=True, text=True, timeout=90)


def verify_container(container):
    data = json.loads(docker('inspect', container).stdout)
    require(isinstance(data, list) and len(data) == 1, 'no se pudo identificar el servicio de prueba')
    obj = data[0]
    require(obj.get('Id') == container and obj.get('Config', {}).get('Image') == 'postgis/postgis:14-3.4',
            'el contenedor no corresponde a PostGIS de prueba')
    require(obj.get('State', {}).get('Running') is True, 'el servicio de prueba no está activo')
    bindings = obj.get('NetworkSettings', {}).get('Ports', {}).get('5432/tcp') or []
    require(any(b.get('HostPort') == '5432' and b.get('HostIp') in ('0.0.0.0', '127.0.0.1', '::')
                for b in bindings), 'el puerto de prueba no coincide')


def wait_until_ready(target):
    deadline = time.monotonic() + 90
    while time.monotonic() < deadline:
        result = subprocess.run(['pg_isready', '-d', target.database], env=clean_environment(target),
                                stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=5)
        if result.returncode == 0:
            return
        time.sleep(1)
    raise RuntimeError('El PostGIS de CI no volvió a estar disponible dentro del límite')


def rehearse(target, old_app, container):
    global STAGE
    STAGE = 'comprobar contenedor y aplicación antes de detener'
    verify_container(container)
    old_app_smoke(target, old_app, 'healthy')
    try:
        STAGE = 'detener PostGIS de CI y comprobar fallo real de conexión'
        # Aunque stop devuelva error, intentar start: podría haber detenido el
        # servicio antes de fallar. No borrar contenedores, volúmenes ni datos.
        docker('stop', '--time', '5', container)
        old_app_smoke(target, old_app, 'database_offline')
    finally:
        STAGE = 'reiniciar PostGIS de CI'
        docker('start', container)
        wait_until_ready(target)
    STAGE = 'comprobar aplicación y pedido tras reinicio'
    old_app_smoke(target, old_app, 'healthy')


def run():
    global STAGE
    STAGE = 'validar entorno'
    target, old_app, container = validate_outage_environment()
    started = time.monotonic()
    rehearse(target, old_app, container)
    print(f'Caída real de PostGIS de CI: health 503 y recuperación 200 con lectura ficticia OK '
          f'en {time.monotonic() - started:.2f}s')


if __name__ == '__main__':
    try:
        run()
    except Exception as exc:
        # No imprimir credenciales, direcciones ni salidas de Docker/servicios.
        print(f'::error::Ensayo de caída falló en {STAGE}: {type(exc).__name__}', file=sys.stderr)
        sys.exit(1)
