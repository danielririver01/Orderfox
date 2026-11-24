"""Provisionar SOLO el contenedor efímero identificado por GitHub Actions."""
import json
import os
import secrets
from dataclasses import asdict

import psycopg2
from psycopg2 import sql
from sqlalchemy.engine import URL

from .pg_identity import IMAGE, Target, checked_out_commit, execution_context, inspect_service, source_digest


def check_initial_catalog(databases):
    # La imagen oficial también crea template_postgis en su inicialización.
    expected = {'postgres', 'template0', 'template1', 'template_postgis', 'velzia_ci_control'}
    if databases != expected:
        raise ValueError('Service is not a fresh isolated cluster')


def main():
    root, run_id, attempt, expected_commit, repository = execution_context(os.environ)
    commit = checked_out_commit()
    if commit != expected_commit:
        raise ValueError('Refusing to provision for a stale commit')
    container = os.environ.get('TEST_POSTGRESQL_CONTAINER_ID', '')
    port = int(os.environ.get('TEST_POSTGRESQL_PORT', '0'))
    provider = os.environ.get('TEST_POSTGRESQL_PROVIDER', 'github-actions')
    nonce = os.environ['TEST_POSTGRESQL_NONCE'] if provider == 'local-docker' else secrets.token_hex(12)
    addresses = inspect_service(container, port, nonce) if provider == 'local-docker' else inspect_service(container, port)
    password, source_hash = secrets.token_urlsafe(32), source_digest()
    database, role = 'velzia_test_' + nonce, 'velzia_role_' + nonce
    admin_password = os.environ.get('PG_TEST_ADMIN_PASSWORD')
    if not admin_password:
        raise ValueError('Missing ephemeral service credential')
    for key in list(os.environ):
        if key.startswith('PG') and key != 'PG_TEST_ADMIN_PASSWORD':
            os.environ.pop(key)
    admin = dict(host='127.0.0.1', port=port, user='velzia_ci_admin',
                 password=admin_password, dbname='velzia_ci_control', connect_timeout=5)
    connection = psycopg2.connect(**admin)
    try:
        connection.autocommit = True
        with connection.cursor() as cursor:
            cursor.execute('SELECT current_user, current_database(), host(inet_server_addr())')
            user, current, address = cursor.fetchone()
            cursor.execute('SELECT datname FROM pg_database')
            databases = {r[0] for r in cursor.fetchall()}
            check_initial_catalog(databases)
            if user != admin['user'] or current != admin['dbname'] or address not in addresses:
                raise ValueError('Service is not a fresh isolated cluster')
            print('Fresh isolated cluster identity and catalog verified.', flush=True)
            cursor.execute(sql.SQL('CREATE ROLE {} LOGIN PASSWORD %s NOSUPERUSER NOCREATEDB '
                                   'NOCREATEROLE NOREPLICATION NOBYPASSRLS CONNECTION LIMIT 12')
                           .format(sql.Identifier(role)), (password,))
            cursor.execute(sql.SQL('CREATE DATABASE {} OWNER velzia_ci_admin TEMPLATE template0')
                           .format(sql.Identifier(database)))
            for name in databases | {database}:
                cursor.execute(sql.SQL('REVOKE ALL ON DATABASE {} FROM PUBLIC').format(sql.Identifier(name)))
            cursor.execute(sql.SQL('GRANT CONNECT, TEMPORARY ON DATABASE {} TO {}')
                           .format(sql.Identifier(database), sql.Identifier(role)))
            for setting, value in [('statement_timeout', '15s'), ('lock_timeout', '10s'),
                                   ('idle_in_transaction_session_timeout', '15s')]:
                cursor.execute(sql.SQL('ALTER ROLE {} IN DATABASE {} SET {} = %s').format(
                    sql.Identifier(role), sql.Identifier(database), sql.Identifier(setting)), (value,))
    finally:
        connection.close()
    admin['dbname'] = database
    with psycopg2.connect(**admin) as connection:
        with connection.cursor() as cursor:
            cursor.execute('CREATE EXTENSION postgis; CREATE EXTENSION pg_trgm')
            cursor.execute('REVOKE ALL ON SCHEMA public FROM PUBLIC')
            cursor.execute(sql.SQL('GRANT USAGE, CREATE ON SCHEMA public TO {}').format(sql.Identifier(role)))
            cursor.execute('CREATE SCHEMA velzia_test_guard AUTHORIZATION velzia_ci_admin')
            cursor.execute('CREATE TABLE velzia_test_guard.identity (nonce text PRIMARY KEY, '
                           'run_id text NOT NULL, attempt text NOT NULL, commit_sha text NOT NULL, '
                           'container_id text NOT NULL, repository text NOT NULL, '
                           'provider text NOT NULL, source_hash text NOT NULL)')
            cursor.execute('INSERT INTO velzia_test_guard.identity VALUES (%s,%s,%s,%s,%s,%s,%s,%s)',
                           (nonce, run_id, attempt, commit, container, repository, provider, source_hash))
            cursor.execute(sql.SQL('GRANT USAGE ON SCHEMA velzia_test_guard TO {}').format(sql.Identifier(role)))
            cursor.execute(sql.SQL('GRANT SELECT ON velzia_test_guard.identity TO {}').format(sql.Identifier(role)))
    url = URL.create('postgresql+psycopg2', username=role, password=password,
                     host='127.0.0.1', port=port, database=database).render_as_string(hide_password=False)
    target = Target(url, nonce, port, container, run_id, attempt, commit, repository, provider, source_hash)
    target.verify()
    folder = root / ('velzia-postgresql-' + nonce)
    folder.mkdir(mode=0o700)
    manifest = folder / 'postgresql-target.json'
    manifest.write_text(json.dumps(asdict(target)), encoding='utf-8')
    manifest.chmod(0o600)
    if provider == 'github-actions':
        print('::add-mask::' + password)
        print('::add-mask::' + url)
        with open(os.environ['GITHUB_ENV'], 'a', encoding='utf-8') as output:
            output.write(f'TEST_POSTGRESQL_URL={url}\nTEST_POSTGRESQL_MANIFEST={manifest}\n')
    else:
        os.environ.update(TEST_POSTGRESQL_URL=url, TEST_POSTGRESQL_MANIFEST=str(manifest))
    print(f'Provisioned restricted transactional target using {IMAGE} for commit {commit}.')
    return target, manifest


if __name__ == '__main__':
    try:
        main()
    except Exception as exc:
        # No volcar DSN, SQL de creación de rol ni payload Docker en logs.
        raise SystemExit(f'PostgreSQL provisioning refused/failed ({type(exc).__name__}).') from None
