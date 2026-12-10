"""VLZ-58: contrato OAuth y aislamiento; no invoca Mercado Pago real."""
import base64
import hashlib
from unittest.mock import Mock, patch
from urllib.parse import parse_qs, urlsplit

import pytest
import requests

from app.services.marketplace_mp_client import (
    MPConnectClient,
    MPConnectError,
    persisted_scopes,
    pkce_pair,
)


@pytest.fixture
def configured(app):
    with patch.dict(app.config, MP_CONNECT_CLIENT_ID='123456', MP_CONNECT_CLIENT_SECRET='synthetic-client-secret',
                    MP_CONNECT_REDIRECT_URI='https://hub.example.test/api/mp/callback',
                    MP_CONNECT_REQUESTS_ENABLED=False):
        yield app


def tokens(**changes):
    return {'access_token': 'TEST-synthetic-access', 'refresh_token': 'synthetic-refresh',
            'user_id': 123, 'token_type': 'bearer', 'live_mode': False,
            'expires_in': 3600, 'scope': 'read write offline_access', **changes}


def test_pkce_is_random_s256_and_authorization_does_not_expose_secrets(configured):
    verifier, challenge = pkce_pair()
    assert 43 <= len(verifier) <= 128 and pkce_pair()[0] != verifier
    assert challenge == base64.urlsafe_b64encode(hashlib.sha256(verifier.encode()).digest()).rstrip(b'=').decode()
    state = 's' * 43
    with patch('requests.post') as network:
        url = MPConnectClient().authorization_url(state, challenge)
    parsed = urlsplit(url)
    query = parse_qs(parsed.query)
    assert parsed.scheme == 'https' and parsed.netloc == 'auth.mercadopago.com'
    assert query['state'] == [state] and query['code_challenge'] == [challenge]
    assert query['code_challenge_method'] == ['S256']
    assert query['redirect_uri'] == [configured.config['MP_CONNECT_REDIRECT_URI']]
    assert 'synthetic-client-secret' not in url and verifier not in url
    network.assert_not_called()


def test_token_calls_are_disabled_even_with_credentials(configured):
    with patch('requests.post') as network, pytest.raises(MPConnectError):
        MPConnectClient().exchange('synthetic-code', 'v' * 43)
    network.assert_not_called()


def test_user(user_id=123, tags=('test_user', 'normal')):
    return Mock(status_code=200, json=lambda: {'id': user_id, 'tags': list(tags)})


def test_exchange_uses_only_test_users_and_explicit_pkce(configured):
    response = Mock(status_code=200, json=lambda: tokens(access_token='APP_USR-synthetic-access'))
    with patch.dict(configured.config, MP_CONNECT_REQUESTS_ENABLED=True), \
            patch('requests.post', return_value=response) as network, \
            patch('requests.get', return_value=test_user()) as identity:
        result = MPConnectClient().exchange('synthetic-code', 'v' * 43)
    assert result.seller_id == 123 and result.expires_in == 3600
    assert 'APP_USR-synthetic-access' not in repr(result) and 'synthetic-refresh' not in repr(result)
    args = network.call_args
    assert args.args == ('https://api.mercadopago.com/oauth/token',)
    # Usuarios de prueba + credenciales de producción: sin token TEST- legado.
    assert 'test_token' not in args.kwargs['json']
    assert identity.call_args.args == ('https://api.mercadopago.com/users/me',)
    assert identity.call_args.kwargs['headers'] == {'Authorization': 'Bearer APP_USR-synthetic-access'}
    assert args.kwargs['json']['code_verifier'] == 'v' * 43
    assert args.kwargs['json']['grant_type'] == 'authorization_code'
    assert args.kwargs['allow_redirects'] is False
    assert network.call_count == 1


def test_refresh_rotates_both_tokens_without_authorization_code(configured):
    response = Mock(status_code=200, json=lambda: tokens(access_token='TEST-new', refresh_token='new-refresh'))
    with patch.dict(configured.config, MP_CONNECT_REQUESTS_ENABLED=True), \
            patch('requests.post', return_value=response) as network:
        result = MPConnectClient().refresh('old-refresh', expected_seller_id=123)
    assert result.access_token == 'TEST-new' and result.refresh_token == 'new-refresh'
    assert network.call_args.kwargs['json']['grant_type'] == 'refresh_token'
    assert network.call_args.kwargs['json']['refresh_token'] == 'old-refresh'
    assert 'code' not in network.call_args.kwargs['json']


@pytest.mark.parametrize('identity', [
    test_user(tags=('normal',)), test_user(tags=()), test_user(user_id=999),
    Mock(status_code=401, json=dict), Mock(status_code=200, json=lambda: {'id': 123, 'tags': 'test_user'}),
])
def test_rejects_a_seller_that_is_not_the_same_test_user(configured, identity):
    response = Mock(status_code=200, json=lambda: tokens(access_token='APP_USR-real-account'))
    with patch.dict(configured.config, MP_CONNECT_REQUESTS_ENABLED=True), \
            patch('requests.post', return_value=response), \
            patch('requests.get', return_value=identity), pytest.raises(MPConnectError):
        MPConnectClient().exchange('synthetic-code', 'v' * 43)


def test_identity_timeout_rejects_the_connection(configured):
    response = Mock(status_code=200, json=lambda: tokens())
    with patch.dict(configured.config, MP_CONNECT_REQUESTS_ENABLED=True), \
            patch('requests.post', return_value=response), \
            patch('requests.get', side_effect=requests.Timeout), pytest.raises(MPConnectError):
        MPConnectClient().exchange('synthetic-code', 'v' * 43)


@pytest.mark.parametrize('changes', [
    {'user_id': True}, {'user_id': 0},
    {'scope': 'read'}, {'access_token': ''}, {'access_token': 'OTHER-token'},
    {'refresh_token': None},
    {'expires_in': -1}, {'expires_in': True}, {'expires_in': '3600'},
    {'token_type': 'unexpected'},
])
def test_rejects_live_or_incomplete_grants(configured, changes):
    response = Mock(status_code=200, json=lambda: tokens(**changes))
    with patch.dict(configured.config, MP_CONNECT_REQUESTS_ENABLED=True), \
            patch('requests.post', return_value=response), pytest.raises(MPConnectError):
        MPConnectClient().exchange('synthetic-code', 'v' * 43)


def test_accepts_real_sandbox_shape_without_live_mode(configured):
    # Mercado Pago devolvió token_type "Bearer" y omitió live_mode en sandbox.
    response = Mock(status_code=200, json=lambda: tokens(live_mode=None, token_type='Bearer'))
    with patch.dict(configured.config, MP_CONNECT_REQUESTS_ENABLED=True), \
            patch('requests.post', return_value=response), \
            patch('requests.get', return_value=test_user()):
        result = MPConnectClient().exchange('synthetic-code', 'v' * 43)
    assert result.seller_id == 123
    assert result.access_token == 'TEST-synthetic-access'


def test_test_user_production_token_may_report_live_mode(configured):
    response = Mock(status_code=200, json=lambda: tokens(access_token='APP_USR-test-user', live_mode=True))
    with patch.dict(configured.config, MP_CONNECT_REQUESTS_ENABLED=True), \
            patch('requests.post', return_value=response), \
            patch('requests.get', return_value=test_user()):
        assert MPConnectClient().exchange('synthetic-code', 'v' * 43).seller_id == 123


def test_persisted_scopes_fit_the_column_and_keep_the_required_ones():
    granted = ['read', 'write', 'offline_access'] + [f'urn:mp:scope:{i}' for i in range(80)]
    stored = persisted_scopes(granted)
    assert stored == 'offline_access read write'
    assert len(stored) <= 300


def test_refresh_cannot_change_seller_identity(configured):
    response = Mock(status_code=200, json=lambda: tokens(user_id=999))
    with patch.dict(configured.config, MP_CONNECT_REQUESTS_ENABLED=True), \
            patch('requests.post', return_value=response), pytest.raises(MPConnectError):
        MPConnectClient().refresh('old-refresh', expected_seller_id=123)


def test_timeout_is_uncertain_and_never_retries(configured):
    with patch.dict(configured.config, MP_CONNECT_REQUESTS_ENABLED=True), \
            patch('requests.post', side_effect=requests.Timeout) as network, \
            pytest.raises(MPConnectError) as caught:
        MPConnectClient().exchange('synthetic-code', 'v' * 43)
    assert caught.value.uncertain is True
    assert network.call_count == 1


@pytest.mark.parametrize('redirect', ['https://user:secret@example.test/callback',
                                    'http://remote.example.test/callback',
                                    'https://hub.example.test/callback?target=other',
                                    'https://hub.example.test/callback#fragment'])
def test_redirect_must_be_static_and_safe(configured, redirect):
    with patch.dict(configured.config, MP_CONNECT_REDIRECT_URI=redirect), pytest.raises(MPConnectError):
        MPConnectClient().authorization_url('s' * 43, 'c' * 43)


@pytest.mark.parametrize('status,uncertain', [(400, False), (401, False), (429, False), (500, True), (302, True)])
def test_http_failure_does_not_retry_or_echo_provider_body(configured, status, uncertain):
    response = Mock(status_code=status, json=lambda: {'error': 'synthetic-client-secret'})
    with patch.dict(configured.config, MP_CONNECT_REQUESTS_ENABLED=True), \
            patch('requests.post', return_value=response) as network, \
            pytest.raises(MPConnectError) as caught:
        MPConnectClient().exchange('synthetic-code', 'v' * 43)
    assert caught.value.uncertain is uncertain and network.call_count == 1
    assert 'synthetic-client-secret' not in str(caught.value)


def test_malformed_json_is_uncertain_without_revealing_payload(configured):
    response = Mock(status_code=200)
    response.json.side_effect = ValueError('synthetic-secret-in-provider-payload')
    with patch.dict(configured.config, MP_CONNECT_REQUESTS_ENABLED=True), \
            patch('requests.post', return_value=response), pytest.raises(MPConnectError) as caught:
        MPConnectClient().exchange('synthetic-code', 'v' * 43)
    assert caught.value.uncertain and caught.value.__suppress_context__
    assert 'synthetic-secret-in-provider-payload' not in str(caught.value)


@pytest.mark.parametrize('state,challenge', [('too-short', 'c' * 43), ('s' * 43, 'plain-not-S256')])
def test_malformed_state_or_challenge_cannot_start_oauth(configured, state, challenge):
    with pytest.raises(MPConnectError):
        MPConnectClient().authorization_url(state, challenge)


def test_saas_credentials_are_never_used_for_connect(configured):
    with patch.dict(configured.config, MP_CONNECT_CLIENT_SECRET='', MP_ACCESS_TOKEN='synthetic-saas-secret'), \
            patch('requests.post') as network, pytest.raises(MPConnectError):
        MPConnectClient().authorization_url('s' * 43, 'c' * 43)
    network.assert_not_called()


def test_testing_discards_inherited_connect_credentials(monkeypatch):
    from app import create_app
    from settings import Config

    monkeypatch.setattr(Config, 'MP_CONNECT_CLIENT_SECRET', 'synthetic-inherited-secret')
    monkeypatch.setattr(Config, 'MP_CONNECT_REQUESTS_ENABLED', True)
    application = create_app({'TESTING': True})
    assert application.config['MP_CONNECT_CLIENT_SECRET'] == ''
    assert application.config['MP_CONNECT_REQUESTS_ENABLED'] is False
