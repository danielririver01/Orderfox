"""Preparación explícita en orderfox local; nunca publica ni arranca servicios."""
import argparse
import json
import secrets
from pathlib import Path

from sqlalchemy import create_engine, text
from sqlalchemy.engine import make_url
from sqlalchemy.exc import SQLAlchemyError

ROOT = Path(__file__).resolve().parents[2]
BASE = 'bc81e2f3a4b5'
HEAD = 'de03a4b5c6d7'
COMPATIBLE_HEADS = (HEAD, 'ef14b5c6d7e8', 'fa25c6d7e8f9', '0b36d7e8f9a0', '1c47e8f9a0b1', '2d58f9a0b1c2', '3e69a0b1c2d3', '4f7ab1c2d3e4', '508bc2d3e4f5')  # Aditivos.
ACTOR_EMAIL = 'pilot-loader@local.velzia.invalid'


def checked_url(value):
    url = make_url(value)
    if (url.drivername not in {'postgresql', 'postgresql+psycopg2'}
            or url.host not in {'localhost', '127.0.0.1', '::1'}
            or (url.port or 5432) != 5432 or url.database != 'orderfox' or url.query):
        raise ValueError('Se requiere PostgreSQL local orderfox:5432, sin parámetros alternativos')
    return url


def verify(connection):
    identity = connection.execute(text(
        'SELECT current_database(),host(inet_server_addr()),inet_server_port()')).one()
    if identity[0] != 'orderfox' or identity[1] not in {'127.0.0.1', '::1'} or identity[2] != 5432:
        raise ValueError('El servidor no corresponde al destino local esperado')
    versions = connection.execute(text('SELECT version_num FROM alembic_version')).scalars().all()
    if versions not in ([BASE], *([head] for head in COMPATIBLE_HEADS)):
        raise ValueError('Revisión local inesperada; no migrar automáticamente')
    return versions[0]


def minimal_app(url):
    # No create_app(): sin scheduler, email, proveedores ni rutas de la aplicación.
    from flask import Flask
    from flask_migrate import Migrate

    from app.models import db

    app = Flask('local-pilot-loader')
    app.config.update(SQLALCHEMY_DATABASE_URI=url,
                      SQLALCHEMY_ENGINE_OPTIONS={'connect_args': {'connect_timeout': 5}},
                      SQLALCHEMY_TRACK_MODIFICATIONS=False)
    db.init_app(app)
    Migrate(app, db)
    return app


def local_actor(create=False):
    from app.models import User, db

    existing = User.query.filter_by(email=ACTOR_EMAIL).first()
    if existing:
        if (existing.role != 'operator' or not existing.is_active
                or existing.restaurant_id is not None or existing.clerk_id is not None):
            raise ValueError('La identidad técnica reservada tiene otro alcance')
        return existing.id
    if not create:
        raise ValueError('Selecciona un operador existente o crea explícitamente el actor técnico local')
    actor = User(username='LOCAL ONLY - pilot preparation', email=ACTOR_EMAIL,
                 role='operator', is_active=True)
    # Se descarta el secreto inmediatamente; no se entregan credenciales de acceso.
    actor.set_password(secrets.token_urlsafe(48))
    db.session.add(actor)
    db.session.commit()
    return actor.id


def stage(manifest, *, operator_id, category_id):
    from app.models import (
        DeliveryZone,
        MarketplaceCategory,
        OperatingPublication,
        Restaurant,
        db,
    )
    from app.services.pilot_configuration_service import (
        preview_configuration,
        read_configuration,
        stage_configuration,
    )

    category = db.session.get(MarketplaceCategory, category_id)
    if category is None or category.slug != 'supermercados':
        raise ValueError('Selecciona explícitamente la categoría supermercados')
    before = (OperatingPublication.query.count(), DeliveryZone.query.filter_by(is_active=True).count(),
              [(r.id, r.zone_id) for r in Restaurant.query.order_by(Restaurant.id)])
    row, created = stage_configuration(manifest, operator_id=operator_id, supermarket_category_id=category_id)
    saved = read_configuration(row.id)
    after = (OperatingPublication.query.count(), DeliveryZone.query.filter_by(is_active=True).count(),
             [(r.id, r.zone_id) for r in Restaurant.query.order_by(Restaurant.id)])
    if before != after or saved['public_traffic_enabled'] or saved['status'] != 'staged':
        raise RuntimeError('La preparación alteró el alcance público o ya está publicada')
    return {'configuration_id': row.id, 'created': created, 'zone_id': row.zone_id,
            'status': saved['status'], 'public_traffic_enabled': False,
            'manifest_sha256': saved['manifest_sha256'],
            'preview': preview_configuration(row.id, coverage='promise', distance_meters=2001, products_cop=10000)}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--upgrade', action='store_true', help='Solo migraciones aditivas BASE → HEAD fijados')
    parser.add_argument('--stage', action='store_true', help='Preparar datos con zona inactiva')
    parser.add_argument('--operator-id', type=int)
    parser.add_argument('--create-local-actor', action='store_true')
    parser.add_argument('--supermarket-category-id', type=int)
    args = parser.parse_args(argv)
    if args.create_local_actor and (not args.stage or args.operator_id is not None):
        parser.error('El actor técnico requiere --stage y no se combina con --operator-id')
    if args.stage and (not args.supermarket_category_id or not (args.operator_id or args.create_local_actor)):
        parser.error('Preparar requiere categoría explícita y operador explícito o actor local')
    from dotenv import dotenv_values

    url = checked_url(dotenv_values(ROOT / '.env').get('DATABASE_URL', ''))
    engine = create_engine(url, connect_args={'connect_timeout': 5})
    try:
        with engine.connect() as connection:
            revision = verify(connection)
    finally:
        engine.dispose()
    result = {'local_target_verified': True, 'revision': revision, 'public_traffic_enabled': False}
    if not (args.upgrade or args.stage):
        print(json.dumps(result))
        return 0
    app = minimal_app(url)
    from app.models import db

    with app.app_context():
        try:
            if args.upgrade and revision == BASE:
                from flask_migrate import upgrade
                upgrade(directory=str(ROOT / 'migrations'), revision=HEAD)
                db.session.remove()
            with db.engine.connect() as connection:
                result['revision'] = verify(connection)
            if args.stage:
                if result['revision'] not in COMPATIBLE_HEADS:
                    raise ValueError('Falta aplicar la migración aditiva local')
                path = ROOT / 'docs/05-MARKETPLACE/datos/riosucio-piloto-v1-zona-v0.json'
                manifest = json.loads(path.read_text(encoding='utf-8'))
                actor = local_actor(create=True) if args.create_local_actor else args.operator_id
                result.update(stage(manifest, operator_id=actor, category_id=args.supermarket_category_id))
        finally:
            db.session.remove()
            db.engine.dispose()
    print(json.dumps(result, ensure_ascii=False))
    return 0


if __name__ == '__main__':
    try:
        raise SystemExit(main())
    except (SQLAlchemyError, ValueError, RuntimeError, OSError) as exc:
        # Excepciones SQL pueden contener credenciales o parámetros; no imprimirlas.
        print(json.dumps({'success': False, 'error_type': type(exc).__name__}))
        raise SystemExit(1) from None
