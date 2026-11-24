"""Prueba destructiva M1 SOLO en una BD desechable terminada en _m1_test.

POSTGIS_TEST_DATABASE_URL=postgresql://.../orderfox_m1_test python scripts/marketplace/test_m1_postgis.py
La BD debe existir, estar vacía y permitir CREATE EXTENSION. Nunca usar copia de producción.
"""
import os
import subprocess
import sys
import time

from sqlalchemy import create_engine, inspect, text
from sqlalchemy.engine import make_url

url = os.environ.get('POSTGIS_TEST_DATABASE_URL', '')
if not url or not (make_url(url).database or '').endswith('_m1_test'):
    sys.exit('Se requiere POSTGIS_TEST_DATABASE_URL con base desechable terminada en _m1_test')
os.environ['DATABASE_URL'] = url
os.environ.setdefault('SECRET_KEY', 'test-only')
os.environ.setdefault('JWT_SECRET_KEY', 'test-only')
os.environ.setdefault('RATELIMIT_STORAGE_URL', 'memory://')
os.environ['FLASK_APP'] = 'app'
engine = create_engine(url)
with engine.connect() as conn:
    if inspect(conn).get_table_names() or conn.execute(text("SELECT count(*) FROM pg_extension WHERE extname IN ('postgis','pg_trgm')")).scalar_one():
        sys.exit('La base desechable debe estar vacía y sin extensiones PostGIS/pg_trgm')


def flask_db(*args, ok=True):
    result = subprocess.run([sys.executable, '-m', 'flask', 'db', *args], text=True, capture_output=True)
    if (result.returncode == 0) != ok:
        raise AssertionError(f'flask db {args}: {result.stdout}\n{result.stderr}')
    return result


flask_db('upgrade', '9f0e1d2c3b4a')
# El guard debe abortar limpiamente antes de crear nada si faltan extensiones.
result = flask_db('upgrade', ok=False)
assert 'requiere postgis y pg_trgm' in result.stderr
with engine.begin() as conn:
    assert 'delivery_zones' not in inspect(conn).get_table_names()
    conn.execute(text('CREATE EXTENSION postgis'))
result = flask_db('upgrade', ok=False)
assert 'requiere postgis y pg_trgm' in result.stderr
with engine.begin() as conn:
    assert 'delivery_zones' not in inspect(conn).get_table_names()
    conn.execute(text('CREATE EXTENSION pg_trgm'))

# Un registro vivo demuestra que la migración y el rollback no lo alteran.
# INSERT Core con columnas explícitas: el modelo actual trae columnas M2 que
# aún no existen en el esquema base, y el INSERT del ORM las incluía como
# NULL reventando con UndefinedColumn (CI rota desde f4f8555, 2026-11-06).
sys.path.insert(0, os.getcwd())
from app import create_app  # noqa: E402
from app.models import db, Restaurant, Order  # noqa: E402
app = create_app()
with app.app_context():
    restaurant_id = db.session.execute(
        Restaurant.__table__.insert().values(
            name='M1 prueba', slug='m1-prueba', whatsapp_phone='3000000000'
        ).returning(Restaurant.__table__.c.id)
    ).scalar_one()
    db.session.execute(
        Order.__table__.insert().values(
            restaurant_id=restaurant_id, order_number='M1-FAKE-1',
            total=12500, payment_method='cash'))
    db.session.commit()


def app_smoke(source_dir, mode):
    # Opcional y SOLO para CI: ejecuta código conocido en un proceso nuevo, sin
    # heredar secretos ni .env. No permite una URL diferente a la BD sintética.
    if os.environ.get('M1_APP_REHEARSAL') != 'yes':
        return
    if os.environ.get('CI') != 'true' or not source_dir:
        raise RuntimeError('Ensayo de app permitido solo en CI con una fuente explícita')
    script = os.path.join(os.getcwd(), 'scripts', 'marketplace', 'test_m1_app_recovery_smoke.py')
    env = {'PATH': os.environ.get('PATH', ''), 'CI': 'true',
           'M1_APP_SYNTHETIC_ONLY': 'yes', 'M1_HEALTH_MODE': mode,
           'DATABASE_URL': url, 'SECRET_KEY': 'ci-test-secret-key-do-not-use-in-prod',
           'JWT_SECRET_KEY': 'ci-test-jwt-secret-key-do-not-use-in-prod',
           'CLERK_PUBLISHABLE_KEY': 'pk_test_dummy', 'CLERK_SECRET_KEY': 'sk_test_dummy',
           'PYTHON_DOTENV_DISABLED': '1', 'PYTHONPATH': source_dir,
           'RATELIMIT_STORAGE_URL': 'memory://'}
    started = time.monotonic()
    result = subprocess.run([sys.executable, script], cwd=source_dir, env=env,
                            capture_output=True, text=True)
    if result.returncode:
        # No imprimir rutas, URL, credenciales ni salida de servicios.
        raise RuntimeError(f'Smoke de aplicación sintética falló ({mode})')
    print(f'Smoke sintético ({mode}): OK en {time.monotonic() - started:.2f}s')


# Ensayar salud averiada y regreso a la app anterior ANTES de la migración.
old_app = os.environ.get('M1_OLD_APP_DIR')
current_app = os.getcwd()
app_smoke(current_app, 'db_failure')
app_smoke(old_app, 'healthy')


def old_schema(conn):
    inspector = inspect(conn)
    return {table: [(c['name'], str(c['type']), c['nullable'], c['default'])
                    for c in inspector.get_columns(table)]
            for table in ('restaurants', 'orders')}


with engine.connect() as conn:
    baseline = old_schema(conn)

flask_db('upgrade')
with engine.begin() as conn:
    upgraded = old_schema(conn)
    # M1/M2 son aditivos: crean tablas y agregan columnas, pero ninguna columna
    # base de restaurants/orders puede desaparecer ni cambiar tipo/nulabilidad.
    # La igualdad exacta solo aplica al downgrade (M2 agrega 6+9 columnas).
    for table, columns in baseline.items():
        actual = {name: (type_, nullable, default)
                  for name, type_, nullable, default in upgraded[table]}
        for name, type_, nullable, default in columns:
            assert name in actual, f'{table}.{name} desapareció tras upgrade'
            assert actual[name] == (type_, nullable, default), (
                f'{table}.{name} cambió tras upgrade: '
                f'{actual[name]} != {(type_, nullable, default)}')
    conn.execute(text("INSERT INTO delivery_zones (city,name,polygon,base_fee) VALUES ('Riosucio','Prueba',ST_GeomFromText('POLYGON((0 0,0 1,1 1,1 0,0 0))',4326),4500)"))
    assert conn.execute(text("SELECT ST_Contains(polygon, ST_SetSRID(ST_Point(0.5,0.5),4326)) FROM delivery_zones")).scalar_one()
    assert conn.execute(text("SELECT indexdef FROM pg_indexes WHERE indexname='ix_delivery_zones_polygon_gist'")).scalar_one().lower().find('using gist') >= 0
    category_id = conn.execute(text("INSERT INTO marketplace_categories(name,slug) VALUES ('Comida','comida') RETURNING id")).scalar_one()
    conn.execute(text('INSERT INTO restaurant_marketplace_categories(restaurant_id,category_id) VALUES (:r,:c)'), {'r': restaurant_id, 'c': category_id})
    conn.execute(text("INSERT INTO push_devices(actor_type,actor_id,token,platform) VALUES ('merchant',:r,'test-token','android')"), {'r': restaurant_id})

# Ensayar salud averiada y regreso a la app anterior CON M1 instalada. No se
# restaura ni borra la BD para recuperar el código en este caso sintético.
app_smoke(current_app, 'db_failure')
app_smoke(old_app, 'healthy')

flask_db('downgrade', '9f0e1d2c3b4a')
with engine.connect() as conn:
    assert old_schema(conn) == baseline
    assert conn.execute(text('SELECT name FROM restaurants WHERE id=:r'), {'r': restaurant_id}).scalar_one() == 'M1 prueba'
    assert not set(('delivery_zones', 'marketplace_categories', 'restaurant_marketplace_categories', 'push_devices')) & set(inspect(conn).get_table_names())
    assert conn.execute(text("SELECT count(*) FROM pg_extension WHERE extname IN ('postgis','pg_trgm')")).scalar_one() == 2
flask_db('upgrade')
app_smoke(old_app, 'healthy')
print('M1: guard, upgrade, PostGIS/GiST, legado, downgrade y re-upgrade OK')
