"""Identidad PostgreSQL ligada al servicio efímero de un job GitHub Actions."""
import json
import os
import re
import subprocess
import hashlib
import tempfile
from dataclasses import dataclass, field
from pathlib import Path

import psycopg2
from psycopg2.extras import RealDictCursor
from sqlalchemy.engine import make_url

IMAGE = 'postgis/postgis:14-3.4'
_SEAL = object()


def ci_context(env):
    if env.get('CI') != 'true' or env.get('GITHUB_ACTIONS') != 'true':
        raise ValueError('An isolated GitHub Actions job is required')
    if not all(re.fullmatch(r'[1-9][0-9]*', env.get(k, ''))
               for k in ('GITHUB_RUN_ID', 'GITHUB_RUN_ATTEMPT')):
        raise ValueError('Invalid job identity')
    if not re.fullmatch(r'[0-9a-f]{40}', env.get('GITHUB_SHA', '')):
        raise ValueError('Invalid commit identity')
    if not re.fullmatch(r'[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+', env.get('GITHUB_REPOSITORY', '')):
        raise ValueError('Invalid repository identity')
    root = Path(env.get('RUNNER_TEMP', ''))
    if not root.is_absolute() or not root.is_dir():
        raise ValueError('Missing runner temporary directory')
    return root.resolve()


def checked_out_commit():
    result = subprocess.run(['git', 'rev-parse', 'HEAD'], capture_output=True,
                            text=True, timeout=10, check=True)
    return result.stdout.strip()


def source_digest():
    """Huella del código ejecutable actual, incluidos cambios locales; nunca .env."""
    root = Path(__file__).resolve().parents[2]
    paths = {root / p for p in ('settings.py', 'pytest-postgresql.ini', 'requirements.txt',
                               'requirements-dev.txt', '.github/workflows/ci.yml')}
    for folder in ('app', 'migrations', 'scripts/testing', 'tests_postgresql'):
        paths.update((root / folder).rglob('*.py'))
    digest = hashlib.sha256()
    for path in sorted(paths):
        digest.update(path.relative_to(root).as_posix().encode())
        digest.update(path.read_bytes())
    return digest.hexdigest()


def execution_context(env):
    provider = env.get('TEST_POSTGRESQL_PROVIDER', 'github-actions')
    if provider == 'github-actions':
        root = ci_context(env)
        return root, env['GITHUB_RUN_ID'], env['GITHUB_RUN_ATTEMPT'], env['GITHUB_SHA'], env['GITHUB_REPOSITORY']
    if provider != 'local-docker' or env.get('GITHUB_ACTIONS') == 'true':
        raise ValueError('Invalid PostgreSQL execution provider')
    nonce = env.get('TEST_POSTGRESQL_NONCE', '')
    root = Path(env.get('TEST_POSTGRESQL_ROOT', ''))
    sha = env.get('TEST_POSTGRESQL_EXPECTED_SHA', '')
    if (not re.fullmatch(r'[0-9a-f]{24}', nonce) or not re.fullmatch(r'[0-9a-f]{40}', sha)
            or not root.is_absolute() or not root.is_dir()
            or not root.resolve().is_relative_to(Path(tempfile.gettempdir()).resolve())
            or not root.name.startswith('velzia-local-postgresql-' + nonce + '-')):
        raise ValueError('Missing disposable local PostgreSQL run identity')
    return root.resolve(), nonce, '1', sha, 'local/worktree'


def inspect_service(container, port, local_nonce=None):
    """No imprimir inspect: el payload de Docker puede contener credenciales."""
    if not re.fullmatch(r'[0-9a-f]{64}', container) or not 1024 <= port <= 65535 or port == 5432:
        raise ValueError('Invalid isolated container endpoint')
    result = subprocess.run(['docker', 'inspect', container], capture_output=True,
                            text=True, timeout=10, check=True)
    data = json.loads(result.stdout)[0]
    mounts = data.get('Mounts', [])
    ports = data.get('NetworkSettings', {}).get('Ports', {}).get('5432/tcp', [])
    if (data.get('Id') != container or data.get('Config', {}).get('Image') != IMAGE
            or data.get('State', {}).get('Running') is not True
            or data.get('HostConfig', {}).get('Binds')
            or any(m.get('Type') != 'volume' or not re.fullmatch(r'[0-9a-f]{64}', m.get('Name', ''))
                   for m in mounts)
            or not ports or any(int(p['HostPort']) != port for p in ports)):
        raise ValueError('Container is not the expected disposable PostGIS service')
    addresses = {n['IPAddress'] for n in data['NetworkSettings']['Networks'].values() if n.get('IPAddress')}
    if not addresses:
        raise ValueError('Missing isolated service address')
    if local_nonce is not None:
        labels = data.get('Config', {}).get('Labels', {}) or {}
        if (labels.get('shop.velzia.test.run') != local_nonce
                or labels.get('shop.velzia.test.purpose') != 'postgresql-transactions'
                or data.get('HostConfig', {}).get('AutoRemove') is not True
                or any(p.get('HostIp') != '127.0.0.1' for p in ports)):
            raise ValueError('Local container is not owned by this disposable run')
    return addresses


IDENTITY_SQL = """
SELECT current_database() AS database, current_user AS role,
       host(inet_server_addr()) AS address, inet_server_port() AS port,
       r.rolsuper, r.rolcreatedb, r.rolcreaterole, r.rolreplication, r.rolbypassrls,
       (SELECT count(*) FROM pg_auth_members WHERE member=r.oid) AS memberships,
       (SELECT pg_get_userbyid(datdba) FROM pg_database WHERE datname=current_database()) AS owner,
       (SELECT count(*) FROM pg_database WHERE datallowconn AND datname<>current_database()
        AND has_database_privilege(current_user, oid, 'CONNECT')) AS other_databases,
       has_database_privilege(current_user, current_database(), 'CREATE') AS database_create,
       has_schema_privilege(current_user, 'velzia_test_guard', 'CREATE') AS guard_create,
       has_table_privilege(current_user, 'velzia_test_guard.identity',
                          'INSERT,UPDATE,DELETE,TRUNCATE,REFERENCES,TRIGGER') AS guard_write,
       (SELECT count(*) FROM pg_extension WHERE extname IN ('postgis','pg_trgm')) AS extensions
FROM pg_roles r WHERE rolname=current_user
"""


@dataclass(frozen=True)
class Target:
    url: str = field(repr=False)
    nonce: str
    port: int
    container: str
    run_id: str
    attempt: str
    commit: str
    repository: str
    provider: str = 'github-actions'
    source_hash: str = ''

    def validate_url(self, value):
        url, expected = make_url(value), make_url(self.url)
        if (not re.fullmatch(r'[0-9a-f]{24}', self.nonce)
                or url.drivername not in ('postgresql', 'postgresql+psycopg2')
                or url.host != '127.0.0.1' or url.port != self.port
                or not 1024 <= self.port <= 65535 or self.port == 5432 or url.query
                or url.database != 'velzia_test_' + self.nonce
                or url.username != 'velzia_role_' + self.nonce
                or not url.password or url.password != expected.password):
            raise ValueError('URL does not match the provisioned PostgreSQL target')
        return url

    def parameters(self):
        url = self.validate_url(self.url)
        return dict(host=url.host, port=url.port, dbname=url.database,
                    user=url.username, password=url.password, connect_timeout=5)

    def validate_context(self):
        _, run_id, attempt, commit, repository = execution_context(os.environ)
        expected = (run_id, attempt, commit, repository)
        if ((self.run_id, self.attempt, self.commit, self.repository) != expected
                or self.provider != os.environ.get('TEST_POSTGRESQL_PROVIDER', 'github-actions')
                or self.container != os.environ.get('TEST_POSTGRESQL_CONTAINER_ID')
                or checked_out_commit() != self.commit
                or not re.fullmatch(r'[0-9a-f]{64}', self.source_hash)
                or source_digest() != self.source_hash):
            raise ValueError('Stale commit or mismatched job identity')
        if self.provider == 'local-docker':
            return inspect_service(self.container, self.port, self.nonce)
        return inspect_service(self.container, self.port)

    def verify(self):
        addresses = self.validate_context()  # Antes de abrir la primera conexión.
        with psycopg2.connect(**self.parameters()) as connection:
            connection.set_session(readonly=True, autocommit=True)
            with connection.cursor(cursor_factory=RealDictCursor) as cursor:
                cursor.execute(IDENTITY_SQL)
                row = cursor.fetchone()
                self.check_identity(row, addresses)
                cursor.execute('SELECT nonce, run_id, attempt, commit_sha, container_id, repository, provider, source_hash '
                               'FROM velzia_test_guard.identity')
                records = cursor.fetchall()
                expected = dict(nonce=self.nonce, run_id=self.run_id, attempt=self.attempt,
                                commit_sha=self.commit, container_id=self.container, repository=self.repository,
                                provider=self.provider, source_hash=self.source_hash)
                if records != [expected]:
                    raise ValueError('PostgreSQL job marker does not match')
        return VerifiedTarget(self, _SEAL)

    def check_identity(self, row, addresses):
        url = self.validate_url(self.url)
        if (not row or row['database'] != url.database or row['role'] != url.username
                or row['address'] not in addresses or row['port'] != 5432
                or row['owner'] == url.username or row['extensions'] != 2
                or any(row[k] for k in ('rolsuper', 'rolcreatedb', 'rolcreaterole', 'rolreplication',
                                       'rolbypassrls', 'memberships', 'other_databases',
                                       'database_create', 'guard_create', 'guard_write'))):
            raise ValueError('PostgreSQL identity or restricted privileges do not match')


@dataclass(frozen=True)
class VerifiedTarget:
    target: Target
    proof: object = field(repr=False)

    def authorize(self, url):
        if self.proof is not _SEAL:
            raise ValueError('A verified PostgreSQL target is required')
        self.target.validate_url(url)
        self.target.verify()  # Revalidar antes de inicializar la aplicación.


def load_target(env=None):
    env = os.environ if env is None else env
    root, *_ = execution_context(env)
    path = Path(env.get('TEST_POSTGRESQL_MANIFEST', '')).resolve()
    if (not path.is_relative_to(root) or path.name != 'postgresql-target.json'
            or not re.fullmatch(r'velzia-postgresql-[0-9a-f]{24}', path.parent.name)):
        raise ValueError('Missing provisioned PostgreSQL manifest')
    target = Target(**json.loads(path.read_text(encoding='utf-8')))
    if path.parent.name != 'velzia-postgresql-' + target.nonce:
        raise ValueError('Manifest nonce does not match')
    target.validate_url(env.get('TEST_POSTGRESQL_URL', ''))
    target.validate_context()
    return target
