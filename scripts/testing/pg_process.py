"""Proceso transaccional: entorno sin secretos y conexiones solo al destino verificado."""
import socket
from contextlib import ExitStack
from unittest.mock import patch

import psycopg2
from psycopg2.extensions import parse_dsn
from sqlalchemy import event
from sqlalchemy.engine import Engine


def clean_environment(env):
    allowed = {
        'PATH', 'SYSTEMROOT', 'WINDIR', 'COMSPEC', 'PATHEXT', 'TEMP', 'TMP', 'TMPDIR',
        'HOME', 'USERPROFILE', 'LANG', 'LC_ALL', 'CI', 'GITHUB_ACTIONS', 'RUNNER_TEMP',
        'GITHUB_RUN_ID', 'GITHUB_RUN_ATTEMPT', 'GITHUB_SHA', 'GITHUB_REPOSITORY',
        'GITHUB_WORKSPACE', 'TEST_POSTGRESQL_URL', 'TEST_POSTGRESQL_MANIFEST',
        'TEST_POSTGRESQL_CONTAINER_ID', 'TEST_POSTGRESQL_PORT',
        'TEST_POSTGRESQL_PROVIDER', 'TEST_POSTGRESQL_ROOT', 'TEST_POSTGRESQL_NONCE',
        'TEST_POSTGRESQL_EXPECTED_SHA',
    }
    result = {k: v for k, v in env.items() if k in allowed}
    result.update(PYTHON_DOTENV_DISABLED='1', VELZIA_TESTING='1',
                  VELZIA_TESTING_PROFILE='postgresql', DATABASE_URL='sqlite:///:memory:',
                  SECRET_KEY='transaction-tests-only-secret-key',
                  JWT_SECRET_KEY='transaction-tests-only-jwt-secret', RATELIMIT_STORAGE_URL='memory://',
                  CLERK_SECRET_KEY='test-clerk-secret', CLERK_PUBLISHABLE_KEY='pk_test_dummy')
    return result


def validate_parameters(target, args, kwargs):
    if len(args) > 1:
        raise ValueError('Unexpected PostgreSQL connection arguments')
    supplied = parse_dsn(args[0]) if args and args[0] else {}
    supplied.update(kwargs)
    expected = target.parameters()
    if set(supplied) - set(expected) or any(
        str(supplied.get(k)) != str(v) for k, v in expected.items() if k != 'connect_timeout'
    ) or int(supplied.get('connect_timeout', 5)) != 5:
        raise ValueError('Connection does not match the isolated PostgreSQL target')
    return expected


def install_connections(target):
    stack = ExitStack()
    original_connect = psycopg2.connect

    def connect(*args, **kwargs):
        return original_connect(**validate_parameters(target, args, kwargs))

    def before_connect(dialect, record, args, kwargs):
        if dialect.name != 'postgresql':
            raise ValueError('Transactional suite only permits its PostgreSQL engine')
        validate_parameters(target, args, kwargs)

    def deny(*args, **kwargs):
        raise OSError('External network disabled in transactional tests')

    for name in ('connect', 'connect_ex', 'sendto', 'sendmsg'):
        if hasattr(socket.socket, name):
            stack.enter_context(patch.object(socket.socket, name, deny))
    stack.enter_context(patch.object(socket, 'create_connection', deny))
    stack.enter_context(patch.object(socket, 'getaddrinfo', deny))
    stack.enter_context(patch.object(psycopg2, 'connect', connect))
    event.listen(Engine, 'do_connect', before_connect)
    stack.callback(event.remove, Engine, 'do_connect', before_connect)
    return stack
