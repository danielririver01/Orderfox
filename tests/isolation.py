"""Guardas de proceso instaladas antes de importar Flask y recolectar tests.

No abrir sockets, SMTP o PostgreSQL; SQLite solo en memoria o directorio temporal.
Los adaptadores externos se simulan en sus respectivos tests. Estas guardas no
se importan en producción ni en los ensayos PostGIS independientes de CI.
"""
import os
import socket
import sqlite3
import sqlite3.dbapi2
import sys
from collections import Counter
from contextlib import ExitStack
from pathlib import Path
from unittest.mock import patch

import psycopg2
from sqlalchemy import event
from sqlalchemy.engine import Engine, URL


class IsolationViolation(RuntimeError):
    """Conexión de base de datos rechazada antes de abrirla."""


ATTEMPTS = Counter()
_patches = None
_getaddrinfo = socket.getaddrinfo
_coverage_data_file = None


def _deny_network(*args, **kwargs):
    ATTEMPTS['network'] += 1
    raise OSError('Network disabled in pytest; mock the external dependency')


def _resolve_loopback(host, *args, **kwargs):
    # Werkzeug necesita resolver su dirección numérica para hacer bind. Esto no
    # consulta DNS; connect sigue bloqueado incluso para estas direcciones.
    if host in ('127.0.0.1', '::1'):
        return _getaddrinfo(host, *args, **kwargs)
    return _deny_network()


def _deny_postgres(*args, **kwargs):
    ATTEMPTS['database'] += 1
    raise IsolationViolation('PostgreSQL connections are disabled in the SQLite test suite')


def _validate_sqlite(database):
    from app.runtime import validate_test_database
    try:
        validate_test_database(URL.create('sqlite', database=str(database)))
    except (ValueError, TypeError):
        ATTEMPTS['database'] += 1
        raise IsolationViolation('Non-isolated SQLite database blocked') from None


def _before_connect(dialect, connection_record, cargs, cparams):
    if dialect.name != 'sqlite':
        _deny_postgres()
    _validate_sqlite(cargs[0] if cargs else cparams.get('database', ':memory:'))


def _is_coverage_artifact(database, caller_module):
    if caller_module != 'coverage.sqlitedb' or _coverage_data_file is None:
        return False
    path = Path(database).resolve()
    base = _coverage_data_file
    # pytest-cov escribe fragmentos con sufijo antes de combinarlos. Solo la
    # biblioteca coverage puede abrir su archivo configurado y esos fragmentos;
    # la aplicación no obtiene permiso para conectar SQLite fuera de temporales.
    return path.parent == base.parent and (
        path.name == base.name or path.name.startswith(base.name + '.')
    )


def install():
    global _patches, _coverage_data_file
    if _patches is not None:
        return
    _patches = ExitStack()
    coverage_file = os.environ.get('COV_CORE_DATAFILE')
    _coverage_data_file = Path(coverage_file).resolve() if coverage_file else None
    # Deshabilitar dotenv y sustituir credenciales ANTES de importar app/settings.
    environment = {
        'PYTHON_DOTENV_DISABLED': '1', 'VELZIA_TESTING': '1',
        'VELZIA_TESTING_PROFILE': 'sqlite',
        'DATABASE_URL': 'sqlite:///:memory:',
        'SECRET_KEY': 'test-secret-key-for-testing-only',
        'JWT_SECRET_KEY': 'test-secret-key-for-testing-only',
        'RATELIMIT_STORAGE_URL': 'memory://',
        'CLERK_SECRET_KEY': 'test-clerk-secret',
        'CLERK_PUBLISHABLE_KEY': 'pk_test_dummy',
        'BASE_URL': 'http://localhost:5000',
        'ASTRO_BASE_URL': 'http://localhost:4321',
    }
    for name in (
        'SENTRY_DSN', 'MAIL_USERNAME', 'MAIL_PASSWORD', 'MAIL_DEFAULT_SENDER',
        'MP_ACCESS_TOKEN', 'MP_PUBLIC_KEY', 'MP_WEBHOOK_SECRET',
        'DEEPSEEK_API_KEY', 'TAVILY_API_KEY', 'GOOGLE_ROUTES_API_KEY',
        'UNSPLASH_ACCESS_KEY', 'GEMINI_API_KEY', 'CLOUDINARY_API_KEY',
        'CLOUDINARY_API_SECRET', 'CLOUDINARY_URL', 'CLERK_WEBHOOK_SECRET',
        'SERVICE_API_KEY', 'MERCHANT_EVIDENCE_KEY',
    ):
        environment[name] = ''
    _patches.enter_context(patch.dict(os.environ, environment))
    for name in ('connect', 'connect_ex', 'sendto', 'sendmsg'):
        if hasattr(socket.socket, name):
            _patches.enter_context(patch.object(socket.socket, name, _deny_network))
    _patches.enter_context(patch.object(socket, 'create_connection', _deny_network))
    _patches.enter_context(patch.object(socket, 'getaddrinfo', _resolve_loopback))
    _patches.enter_context(patch.object(psycopg2, 'connect', _deny_postgres))
    connect = sqlite3.dbapi2.connect

    def isolated_sqlite(database, *args, **kwargs):
        caller_module = sys._getframe(1).f_globals.get('__name__')
        if not _is_coverage_artifact(database, caller_module):
            _validate_sqlite(database)
        return connect(database, *args, **kwargs)

    _patches.enter_context(patch.object(sqlite3, 'connect', isolated_sqlite))
    _patches.enter_context(patch.object(sqlite3.dbapi2, 'connect', isolated_sqlite))
    event.listen(Engine, 'do_connect', _before_connect)
    _patches.callback(event.remove, Engine, 'do_connect', _before_connect)


def uninstall():
    global _patches
    if _patches is not None:
        _patches.close()
        _patches = None
