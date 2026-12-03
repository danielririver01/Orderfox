"""Suite independiente: nunca cargar tests/conftest.py ni credenciales locales."""
import os
from pathlib import Path
from unittest.mock import patch

import pytest

from scripts.testing.pg_process import clean_environment, install_connections

_environment = patch.dict(os.environ, clean_environment(os.environ), clear=True)
_environment.start()  # Antes de importar cualquier módulo de app/settings.
ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture(scope='session')
def pg_target():
    from scripts.testing.pg_identity import load_target
    try:
        target = load_target()
    except (ValueError, OSError, KeyError) as exc:
        pytest.exit('PostgreSQL NOT EXECUTED: no verified disposable job target '
                    f'({type(exc).__name__}).', returncode=4)
    with install_connections(target):
        yield target.verify()


@pytest.fixture(scope='session')
def m1_roundtrip(pg_target):
    # Ejecutar antes de migrar a head, independientemente del orden de colección.
    from .test_m1_roundtrip import run_m1_roundtrip
    run_m1_roundtrip(pg_target)
    return True


@pytest.fixture(scope='session')
def pg_app(pg_target, m1_roundtrip):
    from app import create_app
    from app.models import db
    from flask_migrate import upgrade

    application = create_app({
        'TESTING': True,
        'TEST_POSTGRESQL_TARGET': pg_target,
        'SQLALCHEMY_DATABASE_URI': pg_target.target.url,
        'SQLALCHEMY_ENGINE_OPTIONS': {
            'pool_size': 4, 'max_overflow': 2, 'pool_timeout': 10,
            'connect_args': {'connect_timeout': 5},
        },
        'WTF_CSRF_ENABLED': False, 'SESSION_COOKIE_SECURE': False,
    })
    with application.app_context():
        pg_target.authorize(application.config['SQLALCHEMY_DATABASE_URI'])
        upgrade(directory=str(ROOT / 'migrations'))
        db.session.remove()
    # Ningún app_context global alrededor del yield: el request debe ejecutar
    # su teardown real y cerrar/rollback su propia sesión, también al fallar.
    try:
        yield application
    finally:
        with application.app_context():
            db.session.remove()
            db.engine.dispose()


@pytest.fixture
def scenario(pg_app, pg_target, monkeypatch):
    from .scenario import create_scenario
    result = create_scenario(pg_app, pg_target.target, monkeypatch)
    try:
        yield result
    finally:
        result.observer.dispose()


def pytest_unconfigure(config):
    _environment.stop()
