"""Configuración previa a extensiones y arranque de servicios de la aplicación."""
import os
import tempfile
from copy import deepcopy
from pathlib import Path

from sqlalchemy.engine import make_url

TEST_DEFAULTS = {
    'TESTING': True,
    'SQLALCHEMY_DATABASE_URI': 'sqlite:///:memory:',
    'SQLALCHEMY_ENGINE_OPTIONS': {},
    'SQLALCHEMY_BINDS': {},
    'SCHEDULER_ENABLED': False,
    'RATELIMIT_STORAGE_URI': 'memory://',
    'MAIL_SUPPRESS_SEND': True,
    'MAIL_USERNAME': '',
    'MAIL_PASSWORD': '',
    'SENTRY_DSN': '',
    'TAVILY_API_KEY': '',
    'GOOGLE_ROUTES_API_KEY': '',
    'CLERK_SECRET_KEY': 'test-clerk-secret',
    'MP_ACCESS_TOKEN': '',
    'MP_CONNECT_CLIENT_ID': '',
    'MP_CONNECT_CLIENT_SECRET': '',
    'MP_CONNECT_REDIRECT_URI': '',
    'MP_CONNECT_ENCRYPTION_KEY': '',
    'MP_CONNECT_REQUESTS_ENABLED': False,
    'MP_CONNECT_REVOCATION_WORKER_ENABLED': False,
    'MP_CONNECT_WEBHOOK_SECRET': '',
    'MP_CONNECT_CHECKOUT_SUCCESS_URL': '',
    'MP_CONNECT_CHECKOUT_PENDING_URL': '',
    'MP_CONNECT_CHECKOUT_FAILURE_URL': '',
    'DEEPSEEK_API_KEY': '',
    'UNSPLASH_ACCESS_KEY': '',
    'GEMINI_API_KEY': '',
    'CLOUDINARY_API_KEY': '',
    'CLOUDINARY_API_SECRET': '',
}


def validate_test_database(value):
    """Solo SQLite en memoria o archivos temporales, nunca un servidor real.

    PostgreSQL requiere una suite independiente con identidad y rol verificados;
    una bandera TESTING o un nombre terminado en _test no son garantías.
    """
    url = make_url(value)
    if (url.get_backend_name() != 'sqlite' or url.host or url.username
            or url.password or url.port or url.query):
        raise ValueError('Testing requires an isolated SQLite database')
    if not url.database or url.database == ':memory:':
        return
    path = Path(url.database)
    temporary_root = Path(tempfile.gettempdir()).resolve()
    if (url.database.startswith('file:') or not path.is_absolute()
            or not path.is_relative_to(temporary_root)
            or not path.resolve().is_relative_to(temporary_root)):
        raise ValueError('Testing requires an isolated temporary SQLite database')


def configure_app(app, config=None):
    """Aplicar todas las opciones antes de db.init_app y de servicios externos."""
    app.config.from_object('settings.Config')
    overrides = dict(config or {})
    testing = os.environ.get('VELZIA_TESTING') == '1' or overrides.get('TESTING', app.testing)
    if testing:
        app.config.update(deepcopy(TEST_DEFAULTS))
    app.config.update(overrides)
    if testing:
        # Bajo pytest no se puede desactivar accidentalmente el aislamiento.
        app.config.update(TESTING=True, MAIL_SUPPRESS_SEND=True, SENTRY_DSN='')
        if os.environ.get('VELZIA_TESTING_PROFILE') == 'postgresql':
            from scripts.testing.pg_identity import VerifiedTarget
            target = app.config.pop('TEST_POSTGRESQL_TARGET', None)
            if not isinstance(target, VerifiedTarget):
                raise ValueError('A verified PostgreSQL target is required')
            if app.config.get('SQLALCHEMY_BINDS'):
                raise ValueError('Secondary binds are forbidden in the PostgreSQL profile')
            target.authorize(app.config['SQLALCHEMY_DATABASE_URI'])
        else:
            validate_test_database(app.config['SQLALCHEMY_DATABASE_URI'])
        for bind in (app.config.get('SQLALCHEMY_BINDS') or {}).values():
            validate_test_database(bind['url'] if isinstance(bind, dict) else bind)


def start_scheduler(app, scheduler):
    """Producción conserva el arranque; en pruebas hace falta opt-in explícito."""
    if not app.config.get('SCHEDULER_ENABLED', not app.testing):
        return
    scheduler.init_app(app)
    scheduler.start()
    from .tasks import init_tasks
    init_tasks(scheduler)
