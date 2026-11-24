"""Guardas PostgreSQL: unitarias, sin servidores ni credenciales comerciales."""
from unittest.mock import Mock
from dataclasses import asdict
import json
from types import SimpleNamespace

import pytest


def test_postgresql_profile_requires_verified_target_before_extensions(monkeypatch):
    from app import create_app
    from app.models import db

    monkeypatch.setenv('VELZIA_TESTING_PROFILE', 'postgresql')
    initialize = Mock(side_effect=AssertionError('Must reject before initializing'))
    monkeypatch.setattr(db, 'init_app', initialize)
    with pytest.raises(ValueError, match='verified'):
        create_app({'TESTING': True})
    initialize.assert_not_called()


@pytest.fixture
def target():
    from scripts.testing.pg_identity import Target
    nonce = 'a' * 24
    return Target(f'postgresql+psycopg2://velzia_role_{nonce}:unit-only@127.0.0.1:35432/velzia_test_{nonce}',
                  nonce, 35432, 'b' * 64, '12345', '1', 'c' * 40, 'example/repo', source_hash='f' * 64)


def test_default_sqlite_guard_rejects_postgres_even_with_a_profile_shaped_mapping(monkeypatch, target):
    from app import create_app
    from app.models import db
    initialize = Mock()
    monkeypatch.setattr(db, 'init_app', initialize)
    with pytest.raises(ValueError, match='isolated'):
        create_app({'TESTING': True, 'SQLALCHEMY_DATABASE_URI': target.url,
                    'TEST_POSTGRESQL_TARGET': asdict(target)})
    initialize.assert_not_called()


def test_forged_certificate_cannot_authorize_postgres(monkeypatch, target):
    from app import create_app
    from app.models import db
    from scripts.testing.pg_identity import VerifiedTarget
    monkeypatch.setenv('VELZIA_TESTING_PROFILE', 'postgresql')
    initialize = Mock()
    monkeypatch.setattr(db, 'init_app', initialize)
    with pytest.raises(ValueError, match='verified'):
        create_app({'TESTING': True, 'SQLALCHEMY_DATABASE_URI': target.url,
                    'TEST_POSTGRESQL_TARGET': VerifiedTarget(target, object())})
    initialize.assert_not_called()


@pytest.mark.parametrize('change', [
    {'host': 'remote.example'}, {'host': 'localhost'}, {'port': 5432},
    {'database': 'orderfox'}, {'username': 'postgres'}, {'password': 'different'},
    {'query': {'hostaddr': '192.0.2.1'}}, {'query': {'service': 'commercial'}},
    {'query': {'options': '-c search_path=public'}}, {'drivername': 'sqlite'},
])
def test_target_rejects_url_redirection_before_connecting(target, change):
    from sqlalchemy.engine import make_url
    with pytest.raises(ValueError, match='provisioned'):
        target.validate_url(make_url(target.url).set(**change))


def test_only_exact_provisioned_url_is_accepted(target):
    assert target.validate_url(target.url).port == 35432
    assert target.parameters()['dbname'] == 'velzia_test_' + target.nonce


@pytest.fixture
def job_environment(monkeypatch, tmp_path, target):
    from scripts.testing import pg_identity
    values = dict(CI='true', GITHUB_ACTIONS='true', RUNNER_TEMP=str(tmp_path),
                  TEST_POSTGRESQL_PROVIDER='github-actions',
                  GITHUB_RUN_ID=target.run_id, GITHUB_RUN_ATTEMPT=target.attempt,
                  GITHUB_SHA=target.commit, GITHUB_REPOSITORY=target.repository,
                  TEST_POSTGRESQL_CONTAINER_ID=target.container, TEST_POSTGRESQL_URL=target.url)
    for key, value in values.items():
        monkeypatch.setenv(key, value)
    monkeypatch.setattr(pg_identity, 'checked_out_commit', lambda: target.commit)
    monkeypatch.setattr(pg_identity, 'source_digest', lambda: target.source_hash)
    inspect = Mock(return_value={'172.18.0.2'})
    monkeypatch.setattr(pg_identity, 'inspect_service', inspect)
    folder = tmp_path / ('velzia-postgresql-' + target.nonce)
    folder.mkdir()
    path = folder / 'postgresql-target.json'
    path.write_text(json.dumps(asdict(target)), encoding='utf-8')
    monkeypatch.setenv('TEST_POSTGRESQL_MANIFEST', str(path))
    return inspect


def test_manifest_and_commit_are_validated_without_sql(job_environment, target):
    from scripts.testing.pg_identity import load_target
    assert load_target() == target
    job_environment.assert_called_once_with(target.container, target.port)


@pytest.mark.parametrize('field,value', [
    ('GITHUB_SHA', 'd' * 40), ('GITHUB_RUN_ID', '99'),
    ('GITHUB_RUN_ATTEMPT', '2'), ('TEST_POSTGRESQL_CONTAINER_ID', 'e' * 64),
])
def test_stale_job_or_commit_is_rejected_before_sql(monkeypatch, job_environment, field, value):
    from scripts.testing.pg_identity import load_target
    monkeypatch.setenv(field, value)
    with pytest.raises(ValueError, match='Stale|mismatched'):
        load_target()
    job_environment.assert_not_called()


def test_manifest_outside_runner_temp_is_rejected(monkeypatch, job_environment):
    from scripts.testing.pg_identity import load_target
    monkeypatch.setenv('TEST_POSTGRESQL_MANIFEST', str(__file__))
    with pytest.raises(ValueError, match='manifest'):
        load_target()
    job_environment.assert_not_called()


@pytest.fixture
def identity_row(target):
    return dict(database='velzia_test_' + target.nonce, role='velzia_role_' + target.nonce,
                address='172.18.0.2', port=5432, owner='velzia_ci_admin', extensions=2,
                rolsuper=False, rolcreatedb=False, rolcreaterole=False, rolreplication=False,
                rolbypassrls=False, memberships=0, other_databases=0, database_create=False,
                guard_create=False, guard_write=False)


@pytest.mark.parametrize('field', [
    'rolsuper', 'rolcreatedb', 'rolcreaterole', 'rolreplication', 'rolbypassrls',
    'memberships', 'other_databases', 'database_create', 'guard_create', 'guard_write',
])
def test_excess_privileges_are_rejected(target, identity_row, field):
    identity_row[field] = True
    with pytest.raises(ValueError, match='privileges'):
        target.check_identity(identity_row, {'172.18.0.2'})


@pytest.mark.parametrize('field,value', [
    ('database', 'orderfox'), ('role', 'postgres'), ('address', '192.0.2.1'),
    ('port', 5433), ('extensions', 0),
])
def test_wrong_database_server_or_role_is_rejected(target, identity_row, field, value):
    identity_row[field] = value
    with pytest.raises(ValueError, match='identity'):
        target.check_identity(identity_row, {'172.18.0.2'})


def test_marker_mismatch_fails_closed(monkeypatch, job_environment, identity_row, target):
    from unittest.mock import MagicMock
    connection = MagicMock()
    cursor = connection.__enter__.return_value.cursor.return_value.__enter__.return_value
    cursor.fetchone.return_value = identity_row
    cursor.fetchall.return_value = [{'nonce': 'wrong'}]
    connect = Mock(return_value=connection)
    monkeypatch.setattr('scripts.testing.pg_identity.psycopg2.connect', connect)
    with pytest.raises(ValueError, match='marker'):
        target.verify()
    connect.assert_called_once_with(**target.parameters())
    connection.__enter__.return_value.set_session.assert_called_once_with(readonly=True, autocommit=True)


def test_readonly_identity_can_issue_certificate(monkeypatch, job_environment, identity_row, target):
    from unittest.mock import MagicMock
    from scripts.testing.pg_identity import VerifiedTarget
    connection = MagicMock()
    cursor = connection.__enter__.return_value.cursor.return_value.__enter__.return_value
    cursor.fetchone.return_value = identity_row
    cursor.fetchall.return_value = [dict(nonce=target.nonce, run_id=target.run_id, attempt=target.attempt,
                                       commit_sha=target.commit, container_id=target.container,
                                       repository=target.repository, provider=target.provider,
                                       source_hash=target.source_hash)]
    monkeypatch.setattr('scripts.testing.pg_identity.psycopg2.connect', Mock(return_value=connection))
    certificate = target.verify()
    assert isinstance(certificate, VerifiedTarget) and certificate.target == target


def test_clean_process_discards_all_commercial_and_libpq_settings():
    from scripts.testing.pg_process import clean_environment
    env = clean_environment({'PATH': 'tools', 'DATABASE_URL': 'commercial', 'MAIL_PASSWORD': 'secret',
                             'PGSERVICE': 'commercial', 'PGPASSFILE': 'private',
                             'CLERK_SECRET_KEY': 'commercial', 'TEST_POSTGRESQL_URL': 'synthetic'})
    assert env['PATH'] == 'tools' and env['TEST_POSTGRESQL_URL'] == 'synthetic'
    assert env['DATABASE_URL'] == 'sqlite:///:memory:'
    assert env['PYTHON_DOTENV_DISABLED'] == '1'
    assert env['CLERK_SECRET_KEY'] == 'test-clerk-secret'
    assert not {'MAIL_PASSWORD', 'PGSERVICE', 'PGPASSFILE'} & env.keys()


@pytest.mark.parametrize('change', [
    {'host': 'remote.example'}, {'dbname': 'orderfox'}, {'user': 'postgres'},
    {'port': 5432}, {'service': 'commercial'}, {'options': '-c role=postgres'},
    {'connect_timeout': 0},
])
def test_libpq_cannot_override_provisioned_connection(target, change):
    from scripts.testing.pg_process import validate_parameters
    parameters = {**target.parameters(), **change}
    with pytest.raises(ValueError, match='isolated'):
        validate_parameters(target, (), parameters)


def test_connection_guard_blocks_before_dbapi(monkeypatch, target):
    from scripts.testing.pg_process import install_connections
    import psycopg2
    original = Mock()
    monkeypatch.setattr(psycopg2, 'connect', original)
    with install_connections(target):
        with pytest.raises(ValueError, match='isolated'):
            psycopg2.connect(**{**target.parameters(), 'dbname': 'orderfox'})
        original.assert_not_called()
        psycopg2.connect(**target.parameters())
        original.assert_called_once_with(**target.parameters())


def test_provisioner_requires_ci_before_any_sql(monkeypatch):
    from scripts.testing import provision_postgresql
    monkeypatch.delenv('CI', raising=False)
    monkeypatch.setenv('TEST_POSTGRESQL_PROVIDER', 'github-actions')
    connect = Mock()
    monkeypatch.setattr(provision_postgresql.psycopg2, 'connect', connect)
    with pytest.raises(ValueError, match='GitHub Actions'):
        provision_postgresql.main()
    connect.assert_not_called()


def test_fresh_postgis_catalog_includes_its_official_template():
    from scripts.testing.provision_postgresql import check_initial_catalog
    databases = {'postgres', 'template0', 'template1', 'template_postgis', 'velzia_ci_control'}
    check_initial_catalog(databases)
    with pytest.raises(ValueError, match='fresh isolated'):
        check_initial_catalog(databases | {'orderfox'})


@pytest.mark.parametrize('change', [
    {'Config': {'Image': 'postgres:14'}}, {'State': {'Running': False}},
    {'Mounts': [{'Type': 'bind', 'Name': 'production'}]},
    {'Mounts': [{'Type': 'volume', 'Name': 'real-data'}]},
    {'HostConfig': {'Binds': ['/real-data:/var/lib/postgresql/data']}},
])
def test_container_with_real_volumes_or_wrong_image_is_rejected(monkeypatch, target, change):
    from scripts.testing.pg_identity import inspect_service, IMAGE
    data = dict(Id=target.container, Config={'Image': IMAGE}, State={'Running': True}, Mounts=[],
                HostConfig={'Binds': None}, NetworkSettings={
                    'Ports': {'5432/tcp': [{'HostPort': str(target.port)}]},
                    'Networks': {'test': {'IPAddress': '172.18.0.2'}},
                })
    data.update(change)
    monkeypatch.setattr('scripts.testing.pg_identity.subprocess.run',
                        Mock(return_value=SimpleNamespace(stdout=json.dumps([data]))))
    with pytest.raises(ValueError, match='disposable'):
        inspect_service(target.container, target.port)


def test_local_profile_cannot_impersonate_github_actions(monkeypatch, tmp_path):
    from scripts.testing.pg_identity import execution_context
    with pytest.raises(ValueError, match='provider'):
        execution_context({'TEST_POSTGRESQL_PROVIDER': 'local-docker', 'GITHUB_ACTIONS': 'true'})
    with pytest.raises(ValueError, match='local'):
        execution_context({'TEST_POSTGRESQL_PROVIDER': 'local-docker', 'TEST_POSTGRESQL_ROOT': str(tmp_path)})


def test_local_container_requires_owned_labels_and_loopback(monkeypatch, target):
    from scripts.testing.pg_identity import inspect_service, IMAGE
    data = dict(Id=target.container, Config={'Image': IMAGE, 'Labels': {}},
                State={'Running': True}, Mounts=[], HostConfig={'Binds': None, 'AutoRemove': True},
                NetworkSettings={'Ports': {'5432/tcp': [{'HostPort': str(target.port), 'HostIp': '127.0.0.1'}]},
                                 'Networks': {'test': {'IPAddress': '172.18.0.2'}}})
    fake = Mock()
    monkeypatch.setattr('scripts.testing.pg_identity.subprocess.run', fake)
    fake.return_value = SimpleNamespace(stdout=json.dumps([data]))
    with pytest.raises(ValueError, match='owned'):
        inspect_service(target.container, target.port, target.nonce)
    data['Config']['Labels'] = {'shop.velzia.test.run': target.nonce,
                               'shop.velzia.test.purpose': 'postgresql-transactions'}
    fake.return_value = SimpleNamespace(stdout=json.dumps([data]))
    assert inspect_service(target.container, target.port, target.nonce) == {'172.18.0.2'}
    data['NetworkSettings']['Ports']['5432/tcp'][0]['HostIp'] = '0.0.0.0'
    fake.return_value = SimpleNamespace(stdout=json.dumps([data]))
    with pytest.raises(ValueError, match='owned'):
        inspect_service(target.container, target.port, target.nonce)
