"""Smoke aislado de una versión de la app sobre datos sintéticos de M1 (solo CI).

Importa la aplicación de una carpeta especificada, sin cargar .env, arrancar
scheduler, conectarse a servicios HTTP externos o usar credenciales reales.
"""
import os
import socket
import sys
from unittest.mock import patch

from sqlalchemy.engine import make_url
from sqlalchemy.exc import ArgumentError, SQLAlchemyError


def validate_url(raw):
    try:
        url = make_url(raw)
        valid = (url.drivername == 'postgresql' and url.host == '127.0.0.1'
                 and url.port == 5432 and url.database in {
                     'orderfox_m1_test', 'orderfox_full_restore_m1_test', 'orderfox_m2_draft_test'}
                 and url.username == 'orderfox' and bool(url.password) and not url.query)
    except (ArgumentError, ValueError, TypeError):
        valid = False
    if not valid:
        raise ValueError('Solo se permite la BD sintética local de CI')
    return url


def run():
    if os.environ.get('CI') != 'true' or os.environ.get('M1_APP_SYNTHETIC_ONLY') != 'yes':
        raise RuntimeError('Smoke exclusivo de CI con autorización sintética explícita')
    validate_url(os.environ.get('DATABASE_URL', ''))
    mode = os.environ.get('M1_HEALTH_MODE')
    if mode not in ('healthy', 'db_failure', 'database_offline'):
        raise ValueError('Modo de salud sintética no permitido')
    # La carpeta del código se entrega como PYTHONPATH por el proceso de CI.
    # Nunca heredar opciones libpq de una instalación local.
    for name in list(os.environ):
        if name.startswith('PG'):
            del os.environ[name]
    os.environ['PYTHON_DOTENV_DISABLED'] = '1'
    os.environ['RATELIMIT_STORAGE_URL'] = 'memory://'

    # La prueba Flask es interna; bloquear conexiones Python externas. La
    # conexión psycopg usa libpq en C y se limita mediante la URL anterior.
    original_connect = socket.socket.connect

    def connect_local_only(sock, address):
        if not isinstance(address, tuple) or address[0] != '127.0.0.1' or address[1] != 5432:
            raise RuntimeError('Conexión de red fuera del simulacro bloqueada')
        return original_connect(sock, address)

    with patch.object(socket.socket, 'connect', connect_local_only):
        from app.extensions import scheduler
        from app import create_app
        from app.models import db, Restaurant, Order
        import app.tasks
        # No hay cron, scheduler ni peticiones reales a servicios de terceros.
        with patch.object(scheduler, 'start'), patch.object(app.tasks, 'init_tasks'):
            application = create_app()
        application.config['TESTING'] = True
        with application.app_context():
            # Si el servidor está detenido de verdad, la lectura ORM no puede
            # funcionar: comprobarla en los smokes sanos antes y después.
            if mode != 'database_offline':
                # Columnas explícitas: como en el INSERT de test_m1_postgis.py,
                # el ORM completo traería columnas M2 que el esquema base aún no
                # tiene (mismo UndefinedColumn que rompía el alta del registro).
                restaurant_id, restaurant_name = db.session.execute(
                    Restaurant.__table__.select().with_only_columns(
                        Restaurant.__table__.c.id, Restaurant.__table__.c.name
                    ).where(Restaurant.__table__.c.slug == 'm1-prueba')
                ).one()
                order_total, order_payment = db.session.execute(
                    Order.__table__.select().with_only_columns(
                        Order.__table__.c.total, Order.__table__.c.payment_method
                    ).where(Order.__table__.c.restaurant_id == restaurant_id,
                            Order.__table__.c.order_number == 'M1-FAKE-1')
                ).one()
                if restaurant_name != 'M1 prueba' or order_total != 12500 or order_payment != 'cash':
                    raise RuntimeError('Datos sintéticos inesperados')
            client = application.test_client()
            if mode == 'db_failure':
                with patch('app.routes.health.db.session.execute', side_effect=SQLAlchemyError('simulated')):
                    status = client.get('/health').status_code
                expected = 503
            elif mode == 'database_offline':
                response = client.get('/health')  # sin mock de DB: debe fallar la conexión real
                status = response.status_code
                expected = 503
                if response.get_json().get('db') != 'down':
                    raise RuntimeError('La caída real no fue reportada como DB indisponible')
            else:
                status = client.get('/health').status_code
                expected = 200
            if status != expected:
                raise RuntimeError('Resultado de salud distinto del esperado')
            db.session.remove()
            db.engine.dispose()
    print('Smoke de app sintética OK')


if __name__ == '__main__':
    try:
        run()
    except Exception as exc:
        print(f'::error::Smoke sintético falló: {type(exc).__name__}', file=sys.stderr)
        sys.exit(1)
