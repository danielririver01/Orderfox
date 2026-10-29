"""Ensayo del prototipo M2 en una copia exclusivamente sintética de GitHub CI.

NO es una migración Alembic y nunca usa datos reales. Crea y destruye objetos en
una base local desechable que debe estar vacía al arrancar.
"""
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile

from alembic.migration import MigrationContext
from alembic.operations import Operations
from sqlalchemy import create_engine, inspect, text
from sqlalchemy.exc import IntegrityError

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
from scripts.marketplace import m2_draft_schema as draft  # noqa: E402
from scripts.marketplace.test_m1_full_restore import fake_order, old_app_smoke, validate_setup  # noqa: E402
from scripts.marketplace.test_m1_recovery import (  # noqa: E402
    clean_environment, empty_database, require, validated_url,
)

STAGE = 'inicio'
M2_ACTION = 'sin operación'


class TracedOperations:
    """Identifica solo la operación y objeto de esquema, nunca SQL o datos."""
    def __init__(self, operations):
        self.operations = operations

    def __getattr__(self, name):
        operation = getattr(self.operations, name)

        def invoke(*args, **kwargs):
            global M2_ACTION
            target = args[0] if args and isinstance(args[0], str) else ''
            if not re.fullmatch(r'[a-z0-9_]*', target):
                target = ''
            column = getattr(args[1], 'name', '') if name == 'add_column' and len(args) > 1 else ''
            if not isinstance(column, str) or not re.fullmatch(r'[a-z0-9_]*', column):
                column = ''
            M2_ACTION = f'{name}:{target}:{column}'
            return operation(*args, **kwargs)
        return invoke


def traced(conn):
    return TracedOperations(Operations(MigrationContext.configure(conn)))


def validate():
    if (os.environ.get('CI') != 'true' or os.environ.get('GITHUB_ACTIONS') != 'true'
            or os.environ.get('M2_DRAFT_SYNTHETIC_ONLY') != 'yes'):
        raise RuntimeError('Prueba M2 exclusiva de GitHub CI')
    _, source, old_app = validate_setup()
    target = validated_url(os.environ.get('M2_DRAFT_DATABASE_URL', ''), draft.DATABASE)
    if source.password != target.password:
        raise ValueError('Las bases de CI deben usar el mismo usuario')
    return source, target, old_app


def schema(conn):
    ins = inspect(conn)
    return {table: [(c['name'], str(c['type']), c['nullable'], c['default'])
                    for c in ins.get_columns(table)] for table in ('restaurants', 'orders', 'users')}


def assert_rejected(conn, sql, params, expected_constraint):
    try:
        with conn.begin_nested():
            conn.execute(text(sql), params)
    except IntegrityError as exc:
        require(getattr(getattr(exc.orig, 'diag', None), 'constraint_name', None) == expected_constraint,
                'rechazado por una restricción distinta a la esperada')
    else:
        raise RuntimeError('se aceptó una operación que debía ser rechazada')


def duplicate_restaurant(conn):
    # Clonar una sola fila sintética incluyendo campos NOT NULL legados; la fila
    # nueva siempre usa slug y nombre ficticios diferentes.
    columns = [c['name'] for c in inspect(conn).get_columns('restaurants') if c['name'] != 'id']
    quote = conn.dialect.identifier_preparer.quote
    expressions = [':name' if c == 'name' else ':slug' if c == 'slug'
                   else 'NULL' if c == 'ntfy_topic' else quote(c) for c in columns]
    sql = ('INSERT INTO restaurants (' + ', '.join(quote(c) for c in columns) + ') SELECT '
           + ', '.join(expressions) + " FROM restaurants WHERE slug='m1-prueba' RETURNING id")
    return conn.execute(text(sql), {'name': 'M2 tienda ficticia', 'slug': 'm2-tienda-ficticia'}).scalar_one()


def exercise_constraints(conn):
    customer = conn.execute(text("INSERT INTO customers(name,phone,clerk_id) "
                                 "VALUES ('Cliente ficticio','3000000000','fake-clerk') RETURNING id")).scalar_one()
    assert_rejected(conn, "INSERT INTO customers(name,phone,clerk_id) VALUES ('Otro','300','fake-clerk')",
                    {}, 'customers_clerk_id_key')
    conn.execute(text("INSERT INTO customer_addresses(customer_id,label,address,location,zone_id) "
                      "VALUES (:c,'Casa ficticia','Calle ficticia',ST_SetSRID(ST_Point(-75.7,5.4),4326),NULL)"),
                 {'c': customer})
    require(conn.execute(text('SELECT zone_id IS NULL FROM customer_addresses WHERE customer_id=:c'),
                         {'c': customer}).scalar_one(), 'dirección extendida rechazada')
    restaurant = conn.execute(text("SELECT id FROM restaurants WHERE slug='m1-prueba'")).scalar_one()
    conn.execute(text("INSERT INTO business_hours(restaurant_id,weekday,opens_at,closes_at) "
                      "VALUES (:r,1,'08:00','18:00')"), {'r': restaurant})
    assert_rejected(conn, "INSERT INTO business_hours(restaurant_id,weekday,opens_at,closes_at) "
                    "VALUES (:r,7,'08:00','18:00')", {'r': restaurant}, 'ck_business_hours_weekday')
    assert_rejected(conn, "INSERT INTO business_hours(restaurant_id,weekday,opens_at,closes_at) "
                    "VALUES (:r,1,'09:00','19:00')", {'r': restaurant},
                    'uq_business_hours_restaurant_weekday')
    other_restaurant = duplicate_restaurant(conn)
    sql = ("INSERT INTO orders(restaurant_id,order_number,status,total,customer_id,channel,idempotency_key) "
           "VALUES (:r,:number,'pending',1000,:c,'marketplace','fake-checkout-key')")
    conn.execute(text(sql), {'r': restaurant, 'number': 'M2-FAKE-1', 'c': customer})
    # Tiendas distintas evita confundir la restricción nueva con la antigua por tienda.
    assert_rejected(conn, sql, {'r': other_restaurant, 'number': 'M2-FAKE-2', 'c': customer},
                    'uq_m2_draft_customer_checkout')


def run():
    global STAGE
    STAGE = 'validar entorno y destinos'
    source, target, old_app = validate()
    for name in list(os.environ):
        if name.startswith('PG'):
            del os.environ[name]
    src_engine = create_engine(source, connect_args={'connect_timeout': 5})
    dst_engine = create_engine(target, connect_args={'connect_timeout': 5})
    try:
        STAGE = 'verificar destino vacío y origen sintético'
        empty_database(dst_engine)
        with src_engine.connect() as conn:
            require(fake_order(conn) == (12500, 'cash'), 'no coincide el pedido ficticio')
            require(conn.execute(text('SELECT version_num FROM alembic_version')).scalar_one() == '2f01a1b2c3d4',
                    'el origen sintético no está en M1')
        STAGE = 'copiar estructura y datos ficticios'
        with tempfile.TemporaryDirectory(prefix='velzia_m2_draft_') as tmp:
            archive = str(Path(tmp) / 'synthetic.dump')
            subprocess.run(['pg_dump', '--format=custom', '--file', archive, '--dbname', source.database],
                           env=clean_environment(source), check=True, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
            subprocess.run(['pg_restore', '--exit-on-error', '--no-owner', '--no-privileges',
                            '--dbname', target.database, archive], env=clean_environment(target), check=True,
                           stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
        with dst_engine.connect() as conn:
            before = schema(conn)
            require(fake_order(conn) == (12500, 'cash'), 'falló la copia del pedido ficticio')
        STAGE = 'fallo M2 antes del commit'
        try:
            with dst_engine.begin() as conn:
                draft.upgrade(traced(conn))
                raise RuntimeError('fallo inducido de M2')
        except RuntimeError as exc:
            if str(exc) != 'fallo inducido de M2':
                raise
        with dst_engine.connect() as conn:
            require('customers' not in inspect(conn).get_table_names(), 'falló rollback transaccional')
            require(schema(conn) == before and fake_order(conn) == (12500, 'cash'), 'se alteró el legado')
        STAGE = 'aplicar M2 de prueba'
        with dst_engine.begin() as conn:
            draft.upgrade(traced(conn))
        with dst_engine.connect() as conn:
            after = schema(conn)
            for table, columns in before.items():
                require(after[table][:len(columns)] == columns, 'cambiaron columnas legadas')
            require(fake_order(conn) == (12500, 'cash'), 'cambió el pedido ficticio')
            require(conn.execute(text("SELECT marketplace_enabled, marketplace_status FROM restaurants "
                                      "WHERE slug='m1-prueba'")).one() == (False, 'none'), 'opt-in inesperado')
        STAGE = 'verificar aplicación anterior con M2 de prueba'
        old_app_smoke(target, old_app)
        STAGE = 'verificar integridad de los datos de prueba'
        with dst_engine.connect() as conn:
            transaction = conn.begin()
            try:
                exercise_constraints(conn)
            finally:
                transaction.rollback()  # Solo datos de la prueba, nunca cambios persistentes.
        STAGE = 'deshacer M2 en base desechable'
        with dst_engine.begin() as conn:
            draft.downgrade(traced(conn))
        with dst_engine.connect() as conn:
            require(schema(conn) == before and fake_order(conn) == (12500, 'cash'), 'el legado cambió')
            require('customers' not in inspect(conn).get_table_names(), 'quedaron tablas prototipo')
        old_app_smoke(target, old_app)
        print('Prototipo M2 sintético: upgrade, rollback inducido, integridad y app anterior OK')
    finally:
        src_engine.dispose()
        dst_engine.dispose()


if __name__ == '__main__':
    try:
        run()
    except Exception as exc:
        code = getattr(getattr(exc, 'orig', None), 'pgcode', '') or ''
        if not re.fullmatch(r'[0-9A-Z]{0,5}', code):
            code = ''
        diag = getattr(getattr(exc, 'orig', None), 'diag', None)
        column = getattr(diag, 'column_name', '') or ''
        table = getattr(diag, 'table_name', '') or ''
        if not re.fullmatch(r'[a-z0-9_]*', column) or not re.fullmatch(r'[a-z0-9_]*', table):
            column, table = '', ''
        print(f'::error::Prototipo M2 falló en {STAGE}, operación {M2_ACTION}: '
              f'{type(exc).__name__} SQLSTATE={code} tabla={table} columna={column}', file=sys.stderr)
        sys.exit(1)
