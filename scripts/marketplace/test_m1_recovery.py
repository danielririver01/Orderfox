"""Simulacro sintético y destructivo SOLO en bases desechables de CI.

Nunca usa respaldos reales. No despliega, no abre la aplicación ni conecta servicios
externos. Las dos bases deben crearse vacías por separado desde template0.
"""
import importlib.util
import os
from pathlib import Path
import subprocess
import sys
import tempfile

from alembic.migration import MigrationContext
from alembic.operations import Operations
from sqlalchemy import create_engine, inspect, text
from sqlalchemy.engine import make_url
from sqlalchemy.exc import ArgumentError

ROOT = Path(__file__).resolve().parents[2]
MIGRATION = ROOT / 'migrations' / 'versions' / '2f01a1b2c3d4_marketplace_m1.py'
SOURCE = 'orderfox_recovery_src_m1_test'
TARGET = 'orderfox_recovery_dst_m1_test'
STAGE = 'inicio'
M1_TABLES = {'delivery_zones', 'marketplace_categories',
             'restaurant_marketplace_categories', 'push_devices'}


def validated_url(raw, expected_database):
    """Solo direcciones exactas de los dos ensayos locales de CI; sin opciones libpq."""
    try:
        url = make_url(raw)
        valid = (url.drivername == 'postgresql' and url.host == '127.0.0.1'
                 and url.port == 5432 and url.database == expected_database
                 and url.username == 'orderfox' and bool(url.password) and not url.query)
    except (ArgumentError, ValueError, TypeError):
        valid = False
    if not valid:
        raise ValueError('URL de simulacro inválida; solo se permiten las bases locales de CI')
    return url


def clean_environment(url):
    """Los comandos pg_* reciben solo lo necesario; nunca heredan PG* del usuario."""
    return {'PATH': os.environ.get('PATH', ''), 'PGHOST': url.host,
            'PGPORT': str(url.port), 'PGUSER': url.username,
            'PGPASSWORD': url.password, 'PGCONNECT_TIMEOUT': '5'}


def empty_database(engine):
    with engine.connect() as conn:
        # Rechazar no solo tablas públicas: también esquemas, vistas, secuencias
        # y extensiones no predeterminadas. No es una protección contra actores maliciosos.
        extras = conn.execute(text("""
            SELECT count(*) FROM pg_namespace
            WHERE nspname NOT IN ('public', 'information_schema')
              AND left(nspname, 3) <> 'pg_'
        """)).scalar_one()
        objects = conn.execute(text("""
            SELECT count(*) FROM pg_class c JOIN pg_namespace n ON n.oid = c.relnamespace
            WHERE n.nspname = 'public' AND c.relkind IN ('r', 'p', 'v', 'm', 'f', 'S')
        """)).scalar_one()
        extensions = conn.execute(text("SELECT count(*) FROM pg_extension WHERE extname <> 'plpgsql'")).scalar_one()
        if extras or objects or extensions:
            raise RuntimeError('La base del simulacro debe estar vacía y sin extensiones adicionales')


def apply_m1(conn):
    spec = importlib.util.spec_from_file_location('m1_recovery_migration', MIGRATION)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    ctx = MigrationContext.configure(conn)
    with Operations.context(ctx):
        module.upgrade()


def rows(conn):
    """Solo lee datos inventados creados por este ensayo."""
    return conn.execute(text(
        'SELECT r.name, o.label, o.amount FROM restaurants r '
        'JOIN orders o ON o.restaurant_id=r.id ORDER BY o.id'
    )).all()


def require(condition, message):
    if not condition:
        raise RuntimeError(message)


def run():
    global STAGE
    STAGE = 'validar destinos'
    if os.environ.get('CI') != 'true' or os.environ.get('M1_RECOVERY_SYNTHETIC_ONLY') != 'yes':
        raise RuntimeError('Simulacro exclusivo de CI con autorización sintética explícita')
    source = validated_url(os.environ.get('M1_RECOVERY_SOURCE_URL', ''), SOURCE)
    target = validated_url(os.environ.get('M1_RECOVERY_TARGET_URL', ''), TARGET)
    if source.password != target.password:
        raise ValueError('Las dos bases de prueba deben usar el mismo usuario de CI')
    # El módulo de ejemplo no toca la red ni escribe datos, solo compara pruebas ficticias.
    if str(ROOT) not in sys.path:
        sys.path.insert(0, str(ROOT))
    from scripts.marketplace.synthetic_reconciliation import FakePayment, compare_synthetic

    # Evitar que variables libpq del entorno modifiquen host, servicio o conexión.
    for name in list(os.environ):
        if name.startswith('PG'):
            del os.environ[name]
    # La contraseña nunca se imprime ni pasa por argv.
    src_engine = create_engine(source, connect_args={'connect_timeout': 5})
    dst_engine = create_engine(target, connect_args={'connect_timeout': 5})
    try:
        STAGE = 'comprobar bases vacías'
        empty_database(src_engine)
        empty_database(dst_engine)
        STAGE = 'crear datos sintéticos'
        with src_engine.begin() as conn:
            conn.execute(text('CREATE EXTENSION postgis'))
            conn.execute(text('CREATE EXTENSION pg_trgm'))
            conn.execute(text('CREATE TABLE restaurants (id integer PRIMARY KEY, name text NOT NULL)'))
            conn.execute(text('CREATE TABLE orders (id integer PRIMARY KEY, restaurant_id integer '
                              'NOT NULL REFERENCES restaurants(id), label text NOT NULL, amount integer NOT NULL)'))
            conn.execute(text('CREATE TABLE toy_payments (id text PRIMARY KEY, order_id integer '
                              'NOT NULL REFERENCES orders(id), amount integer NOT NULL)'))
            conn.execute(text("INSERT INTO restaurants VALUES (1, 'Restaurante ficticio')"))
            conn.execute(text("INSERT INTO orders VALUES (1, 1, 'Pedido ficticio previo', 12500)"))
            conn.execute(text("INSERT INTO orders VALUES (3, 1, 'Pedido previo sin pago ficticio', 4200)"))
            conn.execute(text("INSERT INTO toy_payments VALUES ('fake-payment-before', 1, 12500)"))
        with src_engine.connect() as conn:
            before = rows(conn)

        # Respaldo antes de cualquier migración; solamente contiene datos inventados.
        with tempfile.TemporaryDirectory(prefix='velzia_m1_synthetic_') as tmp:
            backup = str(Path(tmp) / 'synthetic.dump')
            env = clean_environment(source)
            STAGE = 'respaldar datos sintéticos'
            subprocess.run(['pg_dump', '--format=custom', '--file', backup, '--dbname', SOURCE],
                           env=env, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)

            STAGE = 'verificar respaldos'
            # Un archivo corrupto debe rechazarse, no confundirse con un backup válido.
            corrupt = Path(tmp) / 'corrupt.dump'
            corrupt.write_bytes(b'not a postgres archive')
            bad = subprocess.run(['pg_restore', '--list', str(corrupt)], env=env,
                                 stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            require(bad.returncode != 0, 'un respaldo corrupto fue aceptado')
            subprocess.run(['pg_restore', '--list', backup], env=env, check=True,
                           stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)

            STAGE = 'fallo transaccional inducido'
            # El fallo inducido ocurre tras crear las tablas pero ANTES del commit.
            try:
                with src_engine.begin() as conn:
                    apply_m1(conn)
                    raise RuntimeError('fallo sintético antes del commit')
            except RuntimeError as exc:
                if str(exc) != 'fallo sintético antes del commit':
                    raise
            with src_engine.connect() as conn:
                require(not M1_TABLES.intersection(inspect(conn).get_table_names()),
                        'quedaron tablas M1 tras abortar')
                require(rows(conn) == before, 'cambió el legado sintético')

            STAGE = 'aplicar M1 y leer datos sintéticos'
            # Tras un upgrade exitoso, las filas ficticias antiguas siguen legibles.
            with src_engine.begin() as conn:
                apply_m1(conn)
                require(rows(conn) == before, 'cambió el legado sintético')
            with src_engine.connect() as conn:
                require(M1_TABLES.issubset(inspect(conn).get_table_names()), 'faltan tablas M1')
                require(rows(conn) == before, 'cambió el legado sintético')

            STAGE = 'restaurar en base aislada'
            # Escribir después del respaldo demuestra que restaurarlo puede perder datos.
            with src_engine.begin() as conn:
                conn.execute(text("INSERT INTO orders VALUES (2, 1, 'Pedido ficticio posterior', 8000)"))
                conn.execute(text("INSERT INTO toy_payments VALUES ('fake-payment-after', 2, 8000)"))
                conn.execute(text("INSERT INTO toy_payments VALUES ('fake-payment-late', 3, 4200)"))
                require(len(rows(conn)) == 3, 'no se conservó el pedido posterior')
            # Libro externo INVENTADO mantenido en memoria independientemente del respaldo.
            # El duplicado y la contradicción representan avisos, no un proveedor real.
            provider = [
                FakePayment('fake-payment-before', 'fake-order-1', 12500, 'approved'),
                FakePayment('fake-payment-after', 'fake-order-2', 8000, 'approved'),
                FakePayment('fake-payment-after', 'fake-order-2', 8000, 'approved'),
                FakePayment('fake-payment-late', 'fake-order-3', 4200, 'approved'),
                FakePayment('fake-payment-conflict', 'fake-order-1', 12500, 'approved'),
                FakePayment('fake-payment-conflict', 'fake-order-1', 12500, 'pending'),
            ]
            subprocess.run(['pg_restore', '--exit-on-error', '--no-owner', '--no-privileges',
                            '--dbname', TARGET, backup], env=clean_environment(target), check=True,
                           stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
            with dst_engine.connect() as conn:
                require(rows(conn) == before, 'cambió el legado sintético')
                require(len(rows(conn)) == 2, 'el pedido posterior apareció en el respaldo previo')
                require(not M1_TABLES.intersection(inspect(conn).get_table_names()),
                        'aparecieron tablas M1 en el respaldo anterior')
                STAGE = 'comparar evidencia ficticia sin corregir datos'
                restored_orders = {f'fake-order-{r.id}': r.amount for r in
                                   conn.execute(text('SELECT id, amount FROM orders'))}
                restored_payments = {r.id: (f'fake-order-{r.order_id}', r.amount) for r in
                                     conn.execute(text('SELECT id, order_id, amount FROM toy_payments'))}
                findings = compare_synthetic(restored_orders, restored_payments, provider)
                require(findings == {'fake-payment-before': 'coincide_en_ejercicio',
                                     'fake-payment-after': 'pedido_ausente',
                                     'fake-payment-late': 'pago_ausente',
                                     'fake-payment-conflict': 'evidencia_conflictiva'},
                        'la comparación ficticia no detectó las diferencias esperadas')
                require(len(rows(conn)) == 2 and len(restored_payments) == 1,
                        'la comparación no debe modificar los registros')
        print('Simulacro sintético OK: fallo transaccional, restauración y comparación ficticia; '
              'las diferencias requieren revisión humana')
    finally:
        src_engine.dispose()
        dst_engine.dispose()


if __name__ == '__main__':
    try:
        run()
    except Exception as exc:
        # No imprimir URL, contraseña ni salida de pg_restore/pg_dump.
        print(f'::error::Simulacro sintético falló en {STAGE}: {type(exc).__name__}', file=sys.stderr)
        sys.exit(1)
