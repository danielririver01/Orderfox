"""Caída de PostGIS con UNA instancia Flask ficticia viva durante todo el ensayo.

Solo CI hospedado. No iniciar este programa con servicios o datos reales.
"""
import os
from pathlib import Path
import socket
import sys
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
from scripts.marketplace.test_m1_db_outage import (  # noqa: E402
    docker, validate_outage_environment, verify_container, wait_until_ready,
)
from scripts.marketplace.test_m1_recovery import require  # noqa: E402

STAGE = 'inicio'


def rehearse(target, container, healthy, offline):
    """Las llamadas son sobre la misma app; reinicia incluso si falla el ensayo."""
    global STAGE
    STAGE = 'comprobar instancia antes de detener'
    healthy()
    try:
        STAGE = 'detener PostGIS y comprobar la misma instancia'
        docker('stop', '--time', '5', container)
        offline()
    finally:
        STAGE = 'reiniciar PostGIS de CI'
        docker('start', container)
        wait_until_ready(target)
    STAGE = 'comprobar la misma instancia tras reinicio'
    healthy()


def run():
    global STAGE
    STAGE = 'validar entorno y contenedor'
    target, old_app, container = validate_outage_environment()
    verify_container(container)
    safe_env = {'PATH': os.environ.get('PATH', ''),
                'DATABASE_URL': target.render_as_string(hide_password=False),
                'SECRET_KEY': 'ci-test-secret-key-do-not-use-in-prod',
                'JWT_SECRET_KEY': 'ci-test-jwt-secret-key-do-not-use-in-prod',
                'CLERK_PUBLISHABLE_KEY': 'pk_test_dummy', 'CLERK_SECRET_KEY': 'sk_test_dummy',
                'PYTHON_DOTENV_DISABLED': '1', 'RATELIMIT_STORAGE_URL': 'memory://'}
    original_connect = socket.socket.connect

    def local_only(sock, address):
        if not isinstance(address, tuple) or address[0] != '127.0.0.1' or address[1] != 5432:
            raise RuntimeError('Red externa bloqueada durante el simulacro')
        return original_connect(sock, address)

    # La app y settings se importan desde el código anterior, con un entorno
    # mínimo y sin red externa Python. psycopg se limita por la URL validada.
    sys.path.insert(0, str(old_app))
    with patch.dict(os.environ, safe_env, clear=True), patch.object(socket.socket, 'connect', local_only):
        import app
        require(Path(app.__file__).resolve().is_relative_to(old_app), 'fuente de aplicación inesperada')
        from app.extensions import scheduler
        from app.models import db, Restaurant, Order
        import app.tasks
        with patch.object(scheduler, 'start'), patch.object(app.tasks, 'init_tasks'):
            application = app.create_app()
        application.config['TESTING'] = True
        client = application.test_client()

        def healthy():
            response = client.get('/health')
            require(response.status_code == 200 and response.get_json().get('db') == 'ok',
                    'la app no recuperó salud')
            with application.app_context():
                restaurant = Restaurant.query.filter_by(slug='m1-prueba', name='M1 prueba').one()
                order = Order.query.filter_by(restaurant_id=restaurant.id, order_number='M1-FAKE-1').one()
                require(order.total == 12500 and order.payment_method == 'cash', 'pedido ficticio inesperado')
                db.session.remove()

        def offline():
            response = client.get('/health')  # sin mock de DB ni excepción inyectada
            require(response.status_code == 503 and response.get_json().get('db') == 'down',
                    'la app no detectó la caída de DB')

        try:
            rehearse(target, container, healthy, offline)
        finally:
            with application.app_context():
                db.session.remove()
                db.engine.dispose()
    print('Misma instancia Flask sintética: salud 200 → 503 → 200 y lectura recuperada OK')


if __name__ == '__main__':
    try:
        run()
    except Exception as exc:
        print(f'::error::Ensayo de instancia persistente falló en {STAGE}: {type(exc).__name__}', file=sys.stderr)
        sys.exit(1)
