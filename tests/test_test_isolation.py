"""Contratos del entorno de pruebas, sin contactar servicios reales."""
from unittest.mock import Mock

import pytest
from flask import Flask

from app import create_app
from app.models import db
from app.services.mail_service import send_email


def test_test_config_is_applied_before_database_initialization(monkeypatch):
    class BootstrapStopped(Exception):
        pass

    observed = {}

    def inspect_config(application):
        observed.update(application.config)
        raise BootstrapStopped

    monkeypatch.setattr(db, 'init_app', inspect_config)
    with pytest.raises(BootstrapStopped):
        create_app({'TESTING': True, 'SQLALCHEMY_DATABASE_URI': 'sqlite:///:memory:'})
    assert observed['TESTING'] is True
    assert observed['SQLALCHEMY_DATABASE_URI'] == 'sqlite:///:memory:'
    assert observed['MAIL_SUPPRESS_SEND'] is True
    assert not observed['SENTRY_DSN']


@pytest.mark.parametrize('testing,suppressed', [(True, False), (False, True)])
def test_mail_is_captured_without_smtp_even_with_credentials(monkeypatch, testing, suppressed):
    application = Flask(__name__)
    application.config.update(
        TESTING=testing, MAIL_SUPPRESS_SEND=suppressed,
        MAIL_USERNAME='fake@example.test', MAIL_PASSWORD='fake-password',
    )
    smtp = Mock(side_effect=AssertionError('SMTP must not be opened'))
    monkeypatch.setattr('app.services.mail_service.smtplib.SMTP', smtp)
    with application.app_context():
        result = send_email('recipient@example.test', 'OTP', '<b>123456</b>', '123456')
    smtp.assert_not_called()
    assert result is True
    assert application.extensions['mail_outbox'] == [{
        'to': 'recipient@example.test', 'subject': 'OTP',
        'html_body': '<b>123456</b>', 'text_body': '123456', 'sender_name': 'Velzia',
    }]


@pytest.mark.parametrize('uri', [
    'postgresql://user:secret@127.0.0.1/orderfox',
    'postgresql://user:secret@remote.example/orderfox_test',
    'sqlite:///instance/real.db',
    'sqlite:///file:real.db?uri=true',
])
def test_factory_rejects_unsafe_database_before_initializing_extensions(monkeypatch, uri):
    initialize = Mock(side_effect=AssertionError('Database must not initialize'))
    monkeypatch.setattr(db, 'init_app', initialize)
    with pytest.raises(ValueError, match='isolated'):
        create_app({'TESTING': True, 'SQLALCHEMY_DATABASE_URI': uri})
    initialize.assert_not_called()


def test_factory_rejects_unsafe_secondary_bind(monkeypatch):
    initialize = Mock()
    monkeypatch.setattr(db, 'init_app', initialize)
    with pytest.raises(ValueError, match='isolated'):
        create_app({'TESTING': True, 'SQLALCHEMY_BINDS': {
            'other': {'url': 'postgresql://user:secret@localhost/orderfox'},
        }})
    initialize.assert_not_called()


def test_default_factory_under_pytest_cannot_disable_testing(monkeypatch):
    class BootstrapStopped(Exception):
        pass

    def inspect_config(application):
        assert application.testing
        assert application.config['SQLALCHEMY_DATABASE_URI'] == 'sqlite:///:memory:'
        raise BootstrapStopped

    monkeypatch.setattr(db, 'init_app', inspect_config)
    with pytest.raises(BootstrapStopped):
        create_app({'TESTING': False})


def test_testing_apps_do_not_share_database_options():
    from app.runtime import configure_app

    first, second = Flask('first'), Flask('second')
    configure_app(first, {'TESTING': True})
    configure_app(second, {'TESTING': True})
    first.config['SQLALCHEMY_ENGINE_OPTIONS']['echo'] = True
    first.config['SQLALCHEMY_BINDS']['temporary'] = 'sqlite:///:memory:'
    assert second.config['SQLALCHEMY_ENGINE_OPTIONS'] == {}
    assert second.config['SQLALCHEMY_BINDS'] == {}


def test_no_argument_factory_keeps_non_testing_bootstrap_outside_pytest(monkeypatch):
    class BootstrapStopped(Exception):
        pass

    monkeypatch.delenv('VELZIA_TESTING')

    def inspect_config(application):
        assert not application.testing
        assert 'SCHEDULER_ENABLED' not in application.config
        raise BootstrapStopped

    monkeypatch.setattr(db, 'init_app', inspect_config)
    with pytest.raises(BootstrapStopped):
        create_app()


def test_scheduler_does_not_start_or_register_jobs_by_default(app):
    from app.extensions import scheduler
    assert app.testing
    assert not scheduler.running
    assert scheduler.get_jobs() == []


@pytest.mark.parametrize('testing,enabled,starts', [
    (True, None, False), (True, True, True),
    (False, None, True), (False, False, False),
])
def test_scheduler_requires_explicit_test_opt_in(monkeypatch, testing, enabled, starts):
    from app.runtime import start_scheduler

    application = Flask(__name__)
    application.testing = testing
    if enabled is not None:
        application.config['SCHEDULER_ENABLED'] = enabled
    scheduler = Mock()
    tasks = Mock()
    monkeypatch.setattr('app.tasks.init_tasks', tasks)
    start_scheduler(application, scheduler)
    assert scheduler.start.call_count == int(starts)
    assert scheduler.init_app.call_count == int(starts)
    assert tasks.call_count == int(starts)
    if starts:
        scheduler.init_app.assert_called_once_with(application)
        tasks.assert_called_once_with(scheduler)


def test_opted_in_scheduler_runs_a_local_job_and_shuts_down(monkeypatch):
    from threading import Event
    from flask_apscheduler import APScheduler
    from app.runtime import start_scheduler

    application = Flask(__name__)
    application.config.update(TESTING=True, SCHEDULER_ENABLED=True)
    scheduler = APScheduler()
    completed = Event()
    # Verificar el planificador real sin registrar tareas del negocio.
    monkeypatch.setattr('app.tasks.init_tasks', lambda scheduler: None)
    try:
        start_scheduler(application, scheduler)
        assert scheduler.running
        scheduler.add_job(id='isolated-proof', func=completed.set, trigger='date')
        assert completed.wait(3), 'The isolated scheduler did not execute its job'
    finally:
        if scheduler.running:
            scheduler.shutdown(wait=True)
    assert not scheduler.running


@pytest.mark.parametrize('driver', ['sqlalchemy', 'psycopg2'])
def test_postgres_cannot_connect_even_when_bypassing_the_app(driver):
    from tests.isolation import IsolationViolation

    with pytest.raises(IsolationViolation, match='PostgreSQL'):
        if driver == 'sqlalchemy':
            from sqlalchemy import create_engine
            engine = create_engine('postgresql://user:fake@127.0.0.1/orderfox')
            try:
                engine.connect()
            finally:
                engine.dispose()
        else:
            import psycopg2
            psycopg2.connect('dbname=orderfox user=fake password=fake')


@pytest.mark.parametrize('driver', ['sqlalchemy', 'sqlite3'])
def test_persistent_sqlite_outside_temp_is_rejected_without_creating_a_file(driver):
    from pathlib import Path
    from tests.isolation import IsolationViolation

    path = Path(__file__).parent / 'must-never-be-created.db'
    assert not path.exists()
    with pytest.raises(IsolationViolation, match='SQLite'):
        if driver == 'sqlalchemy':
            from sqlalchemy import create_engine
            engine = create_engine('sqlite:///' + path.as_posix())
            try:
                engine.connect()
            finally:
                engine.dispose()
        else:
            import sqlite3
            sqlite3.connect(path)
    assert not path.exists()


def test_isolated_temporary_sqlite_can_persist_between_connections(tmp_path):
    from sqlalchemy import create_engine, text

    engine = create_engine('sqlite:///' + (tmp_path / 'isolated.db').as_posix())
    try:
        with engine.begin() as connection:
            connection.execute(text('CREATE TABLE proof (value INTEGER)'))
            connection.execute(text('INSERT INTO proof VALUES (42)'))
        with engine.connect() as connection:
            assert connection.execute(text('SELECT value FROM proof')).scalar_one() == 42
    finally:
        engine.dispose()


@pytest.mark.parametrize('transport', ['tcp', 'udp'])
def test_sockets_are_blocked_before_sending_data(transport):
    import socket

    kind = socket.SOCK_STREAM if transport == 'tcp' else socket.SOCK_DGRAM
    with socket.socket(socket.AF_INET, kind) as connection:
        with pytest.raises(OSError, match='Network disabled'):
            if transport == 'tcp':
                connection.connect(('127.0.0.1', 5432))
            else:
                connection.sendto(b'test-only', ('127.0.0.1', 5432))


def test_testing_process_does_not_load_dotenv(tmp_path):
    import os
    from dotenv import load_dotenv

    env = tmp_path / '.env'
    env.write_text('VELZIA_DOTENV_PROBE=must-not-load\n', encoding='utf-8')
    assert load_dotenv(env) is False
    assert 'VELZIA_DOTENV_PROBE' not in os.environ


def test_non_testing_mail_keeps_the_existing_smtp_delivery(monkeypatch):
    application = Flask(__name__)
    application.config.update(
        MAIL_USERNAME='fake@example.test', MAIL_PASSWORD='fake',
        MAIL_SERVER='smtp.example.test', MAIL_PORT=587, MAIL_USE_TLS=True,
    )
    smtp = Mock()
    delivery = smtp.return_value.__enter__ = Mock(return_value=Mock())
    smtp.return_value.__exit__ = Mock(return_value=False)
    monkeypatch.setattr('app.services.mail_service.smtplib.SMTP', smtp)
    with application.app_context():
        assert send_email('recipient@example.test', 'Subject', '<b>Body</b>', 'Body') is True
    smtp.assert_called_once_with('smtp.example.test', 587, timeout=15)
    delivery.return_value.starttls.assert_called_once_with()
    delivery.return_value.login.assert_called_once_with('fake@example.test', 'fake')
    message = delivery.return_value.send_message.call_args.args[0]
    assert message['To'] == 'recipient@example.test'
    assert message['Subject'] == 'Subject'
    assert message.get_body(preferencelist=('plain',)).get_content().strip() == 'Body'


def test_coverage_can_write_its_artifact_but_application_code_cannot(monkeypatch):
    import sqlite3
    import uuid
    from pathlib import Path
    from coverage.debug import NoDebugging
    from coverage.sqlitedb import SqliteDb
    from tests import isolation

    path = Path.cwd() / ('.coverage-isolation-' + uuid.uuid4().hex)
    other_path = path.with_name(path.name + '-unregistered')
    monkeypatch.setattr(isolation, '_coverage_data_file', path, raising=False)
    database = SqliteDb(str(path), NoDebugging())
    unexpected = SqliteDb(str(other_path), NoDebugging())
    try:
        with pytest.raises(isolation.IsolationViolation):
            sqlite3.connect(path)
        assert not path.exists()
        with pytest.raises(isolation.IsolationViolation):
            with unexpected:
                pass
        assert not other_path.exists()
        with database:
            database.execute_void('CREATE TABLE proof (value INTEGER)')
            database.execute_void('INSERT INTO proof VALUES (42)')
            assert database.execute_one('SELECT value FROM proof') == (42,)
        assert path.exists()
    finally:
        database.close(force=True)
        unexpected.close(force=True)
        path.unlink(missing_ok=True)
