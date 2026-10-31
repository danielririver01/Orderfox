"""Restauración de esquema completo SOLO con datos sintéticos en CI.

Destructivo: modifica una fila ficticia y restaura un dump a una base vacía. No
usar en máquinas con datos reales ni con archivos de respaldo ajenos al ejercicio.
"""
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import time

from sqlalchemy import create_engine, inspect, text

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
from scripts.marketplace.test_m1_recovery import (  # noqa: E402
    clean_environment, empty_database, require, validated_url,
)

SOURCE = 'orderfox_m1_test'
TARGET = 'orderfox_full_restore_m1_test'
STAGE = 'inicio'


def validate_setup():
    if (os.environ.get('CI') != 'true' or os.environ.get('GITHUB_ACTIONS') != 'true'
            or os.environ.get('M1_FULL_RECOVERY_SYNTHETIC_ONLY') != 'yes'):
        raise RuntimeError('Ejercicio sintético exclusivo de GitHub CI')
    source = validated_url(os.environ.get('M1_FULL_RECOVERY_SOURCE_URL', ''), SOURCE)
    target = validated_url(os.environ.get('M1_FULL_RECOVERY_TARGET_URL', ''), TARGET)
    if source.password != target.password:
        raise ValueError('Las bases del ejercicio deben usar el mismo usuario de CI')
    old_app = os.environ.get('M1_OLD_APP_DIR', '')
    runner_temp = os.environ.get('RUNNER_TEMP', '')
    if not old_app or not runner_temp:
        raise ValueError('Se requiere la fuente anterior aislada de CI')
    expected = Path(runner_temp).resolve() / 'orderfox-old-app'
    if Path(old_app).resolve() != expected or not expected.is_dir():
        raise ValueError('Fuente anterior del ejercicio inválida')
    return source, target, expected


def fake_order(conn):
    return conn.execute(text("""
        SELECT o.total, o.payment_method FROM orders o
        JOIN restaurants r ON o.restaurant_id = r.id
        WHERE r.slug = 'm1-prueba' AND r.name = 'M1 prueba'
          AND o.order_number = 'M1-FAKE-1'
    """)).one()


def old_app_smoke(target, old_app, mode='healthy'):
    if mode not in ('healthy', 'database_offline'):
        raise ValueError('Modo no permitido para la app anterior')
    script = ROOT / 'scripts' / 'marketplace' / 'test_m1_app_recovery_smoke.py'
    env = {'PATH': os.environ.get('PATH', ''), 'CI': 'true',
           'M1_APP_SYNTHETIC_ONLY': 'yes', 'M1_HEALTH_MODE': mode,
           'DATABASE_URL': target.render_as_string(hide_password=False),
           'SECRET_KEY': 'ci-test-secret-key-do-not-use-in-prod',
           'JWT_SECRET_KEY': 'ci-test-jwt-secret-key-do-not-use-in-prod',
           'CLERK_PUBLISHABLE_KEY': 'pk_test_dummy', 'CLERK_SECRET_KEY': 'sk_test_dummy',
           'PYTHON_DOTENV_DISABLED': '1', 'PYTHONPATH': str(old_app),
           'RATELIMIT_STORAGE_URL': 'memory://'}
    result = subprocess.run([sys.executable, str(script)], cwd=str(old_app), env=env,
                            capture_output=True, text=True, timeout=60)
    require(result.returncode == 0, f'falló el smoke ({mode}) de la app anterior sobre el respaldo restaurado')


def run():
    global STAGE
    STAGE = 'validar entorno'
    source, target, old_app = validate_setup()
    # Ni psycopg ni comandos pg_* deben heredar parámetros libpq externos.
    for name in list(os.environ):
        if name.startswith('PG'):
            del os.environ[name]
    src_engine = create_engine(source, connect_args={'connect_timeout': 5})
    dst_engine = create_engine(target, connect_args={'connect_timeout': 5})
    started = time.monotonic()
    try:
        STAGE = 'verificar destino y datos ficticios'
        empty_database(dst_engine)
        with src_engine.connect() as conn:
            tables = set(inspect(conn).get_table_names())
            require({'restaurants', 'orders', 'delivery_zones', 'push_devices'} <= tables,
                    'faltan tablas del esquema de prueba')
            require(fake_order(conn) == (12500, 'cash'), 'pedido de prueba inesperado')
            versions = conn.execute(text('SELECT version_num FROM alembic_version ORDER BY version_num')).all()
            require(versions == [('2f01a1b2c3d4',)], 'revisión M1 de prueba inesperada')
        with tempfile.TemporaryDirectory(prefix='velzia_full_synthetic_') as tmp:
            archive = str(Path(tmp) / 'synthetic.dump')
            STAGE = 'respaldar esquema completo de prueba'
            subprocess.run(['pg_dump', '--format=custom', '--file', archive, '--dbname', SOURCE],
                           env=clean_environment(source), check=True,
                           stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
            STAGE = 'cambiar pedido ficticio después del respaldo'
            with src_engine.begin() as conn:
                result = conn.execute(text("""
                    UPDATE orders SET total = 17000
                    WHERE order_number = 'M1-FAKE-1' AND restaurant_id =
                      (SELECT id FROM restaurants WHERE slug = 'm1-prueba' AND name = 'M1 prueba')
                """))
                require(result.rowcount == 1 and fake_order(conn) == (17000, 'cash'),
                        'no se aplicó el cambio ficticio posterior')
            STAGE = 'restaurar esquema completo en destino vacío'
            subprocess.run(['pg_restore', '--exit-on-error', '--no-owner', '--no-privileges',
                            '--dbname', TARGET, archive], env=clean_environment(target), check=True,
                           stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
            with dst_engine.connect() as conn:
                require(set(inspect(conn).get_table_names()) == tables, 'no coinciden las tablas restauradas')
                require(conn.execute(text('SELECT version_num FROM alembic_version ORDER BY version_num')).all()
                        == versions, 'no coincide la revisión restaurada')
                require(fake_order(conn) == (12500, 'cash'), 'el respaldo no conserva el pedido ficticio')
            STAGE = 'leer respaldo con la app anterior'
            old_app_smoke(target, old_app)
        print(f'Restauración y smoke de esquema completo sintético OK en {time.monotonic() - started:.2f}s; '
              'el cambio posterior al respaldo no aparece en la copia')
    finally:
        src_engine.dispose()
        dst_engine.dispose()


if __name__ == '__main__':
    try:
        run()
    except Exception as exc:
        # Nunca publicar direcciones, credenciales ni salida de pg_dump/pg_restore.
        print(f'::error::Ensayo completo sintético falló en {STAGE}: {type(exc).__name__}', file=sys.stderr)
        sys.exit(1)
