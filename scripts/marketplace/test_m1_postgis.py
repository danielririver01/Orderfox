"""Prueba destructiva M1 SOLO en una BD desechable terminada en _m1_test.

POSTGIS_TEST_DATABASE_URL=postgresql://.../orderfox_m1_test python scripts/marketplace/test_m1_postgis.py
La BD debe existir, estar vacía y permitir CREATE EXTENSION. Nunca usar copia de producción.
"""
import os
import subprocess
import sys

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
sys.path.insert(0, os.getcwd())
from app import create_app  # noqa: E402
from app.models import db, Restaurant  # noqa: E402
app = create_app()
with app.app_context():
    restaurant = Restaurant(name='M1 prueba', slug='m1-prueba', whatsapp_phone='3000000000')
    db.session.add(restaurant)
    db.session.commit()
    restaurant_id = restaurant.id

def old_schema(conn):
    inspector = inspect(conn)
    return {table: [(c['name'], str(c['type']), c['nullable'], c['default'])
                    for c in inspector.get_columns(table)]
            for table in ('restaurants', 'orders')}


with engine.connect() as conn:
    baseline = old_schema(conn)

flask_db('upgrade')
with engine.begin() as conn:
    assert old_schema(conn) == baseline
    conn.execute(text("INSERT INTO delivery_zones (city,name,polygon,base_fee) VALUES ('Riosucio','Prueba',ST_GeomFromText('POLYGON((0 0,0 1,1 1,1 0,0 0))',4326),4500)"))
    assert conn.execute(text("SELECT ST_Contains(polygon, ST_SetSRID(ST_Point(0.5,0.5),4326)) FROM delivery_zones")).scalar_one()
    assert conn.execute(text("SELECT indexdef FROM pg_indexes WHERE indexname='ix_delivery_zones_polygon_gist'")).scalar_one().lower().find('using gist') >= 0
    category_id = conn.execute(text("INSERT INTO marketplace_categories(name,slug) VALUES ('Comida','comida') RETURNING id")).scalar_one()
    conn.execute(text('INSERT INTO restaurant_marketplace_categories(restaurant_id,category_id) VALUES (:r,:c)'), {'r': restaurant_id, 'c': category_id})
    conn.execute(text("INSERT INTO push_devices(actor_type,actor_id,token,platform) VALUES ('merchant',:r,'test-token','android')"), {'r': restaurant_id})

flask_db('downgrade', '9f0e1d2c3b4a')
with engine.connect() as conn:
    assert old_schema(conn) == baseline
    assert conn.execute(text('SELECT name FROM restaurants WHERE id=:r'), {'r': restaurant_id}).scalar_one() == 'M1 prueba'
    assert not set(('delivery_zones', 'marketplace_categories', 'restaurant_marketplace_categories', 'push_devices')) & set(inspect(conn).get_table_names())
    assert conn.execute(text("SELECT count(*) FROM pg_extension WHERE extname IN ('postgis','pg_trgm')")).scalar_one() == 2
flask_db('upgrade')
print('M1: guard, upgrade, PostGIS/GiST, legado, downgrade y re-upgrade OK')
