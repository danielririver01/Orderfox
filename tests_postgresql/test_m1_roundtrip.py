"""VLZ-48: comandos Alembic reales y legado sintético intacto en PostGIS aislado."""
from pathlib import Path

import pytest
from sqlalchemy import create_engine, inspect, text

pytestmark = pytest.mark.integration
BASE = '9f0e1d2c3b4a'
M1 = '2f01a1b2c3d4'
M1_TABLES = {'delivery_zones', 'marketplace_categories',
             'restaurant_marketplace_categories', 'push_devices'}


def snapshot(connection, tables):
    """Esquema y contenido de todas las tablas previas, no solo conteos."""
    inspector = inspect(connection)
    quote = connection.dialect.identifier_preparer.quote
    return {
        name: {
            'columns': [(c['name'], str(c['type']), c['nullable'], c['default'])
                        for c in inspector.get_columns(name)],
            'rows': connection.execute(text(
                'SELECT coalesce(jsonb_agg(to_jsonb(r) ORDER BY to_jsonb(r)::text), '
                "'[]'::jsonb) FROM " + quote(name) + ' r'
            )).scalar_one(),
        }
        for name in sorted(tables)
    }


def test_m1_upgrade_downgrade_preserves_legacy(m1_roundtrip):
    assert m1_roundtrip is True


def run_m1_roundtrip(pg_target):
    from app import create_app
    from app.models import db

    pg_target.authorize(pg_target.target.url)
    application = create_app({
        'TESTING': True, 'TEST_POSTGRESQL_TARGET': pg_target,
        'SQLALCHEMY_DATABASE_URI': pg_target.target.url,
        'WTF_CSRF_ENABLED': False, 'SESSION_COOKIE_SECURE': False,
    })
    observer = create_engine(pg_target.target.url)
    runner = application.test_cli_runner()

    def migrate(command, revision):
        pg_target.authorize(pg_target.target.url)  # Revalidar antes de cada upgrade/downgrade.
        result = runner.invoke(args=['db', command, '-d', str(Path(__file__).resolve().parents[1] / 'migrations'), revision])
        assert result.exit_code == 0, result.output
        with observer.connect() as connection:
            assert connection.execute(text('SELECT version_num FROM alembic_version')).scalar_one() == revision

    try:
        migrate('upgrade', BASE)
        with observer.begin() as connection:
            restaurant_id = connection.execute(text("""
                INSERT INTO restaurants
                (name,slug,whatsapp_phone,plan_type,is_active,is_open,has_used_trial,pending_expiry_hours)
                VALUES ('M1 sintético','m1-roundtrip-synthetic','3000000000','emprendedor',true,true,false,0)
                RETURNING id
            """)).scalar_one()
            connection.execute(text("""
                INSERT INTO orders (restaurant_id,order_number,status,total,payment_method)
                VALUES (:restaurant,'M1-SYNTHETIC-1','pending',12500,'cash')
            """), {'restaurant': restaurant_id})
        with observer.connect() as connection:
            legacy_tables = set(inspect(connection).get_table_names()) - {'alembic_version'}
            baseline = snapshot(connection, legacy_tables)

        migrate('upgrade', M1)
        with observer.begin() as connection:
            assert set(inspect(connection).get_table_names()) == legacy_tables | M1_TABLES | {'alembic_version'}
            assert snapshot(connection, legacy_tables) == baseline
            connection.execute(text("""
                INSERT INTO delivery_zones (city,name,polygon,base_fee)
                VALUES ('Sintética','Prueba',ST_GeomFromText('POLYGON((0 0,0 1,1 1,1 0,0 0))',4326),4500)
            """))
            assert connection.execute(text('SELECT ST_Contains(polygon,ST_SetSRID(ST_Point(0.5,0.5),4326)) FROM delivery_zones')).scalar_one()
            index = connection.execute(text("SELECT indexdef FROM pg_indexes WHERE indexname='ix_delivery_zones_polygon_gist'")).scalar_one()
            assert 'using gist' in index.lower()
            category = connection.execute(text("INSERT INTO marketplace_categories(name,slug) VALUES ('Prueba','m1-synthetic') RETURNING id")).scalar_one()
            connection.execute(text('INSERT INTO restaurant_marketplace_categories VALUES (:restaurant,:category)'),
                               {'restaurant': restaurant_id, 'category': category})
            connection.execute(text("INSERT INTO push_devices(actor_type,actor_id,token,platform) VALUES ('merchant',:restaurant,'m1-synthetic-token','android')"),
                               {'restaurant': restaurant_id})

        migrate('downgrade', BASE)
        with observer.connect() as connection:
            assert set(inspect(connection).get_table_names()) == legacy_tables | {'alembic_version'}
            assert snapshot(connection, legacy_tables) == baseline
            assert connection.execute(text("SELECT count(*) FROM pg_extension WHERE extname IN ('postgis','pg_trgm')")).scalar_one() == 2

        migrate('upgrade', M1)
        with observer.connect() as connection:
            assert snapshot(connection, legacy_tables) == baseline
            for name in M1_TABLES:
                assert connection.execute(text('SELECT count(*) FROM ' + connection.dialect.identifier_preparer.quote(name))).scalar_one() == 0
        # El siguiente fixture aplicará las revisiones posteriores desde M1.
    finally:
        with application.app_context():
            db.session.remove()
            db.engine.dispose()
        observer.dispose()
