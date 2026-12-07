"""OAuth simulado, persistencia real: aislamiento, consumo único y desconexión."""
import uuid
from concurrent.futures import ThreadPoolExecutor
from unittest.mock import patch
from urllib.parse import parse_qs, urlsplit

import pytest
from sqlalchemy import text

from app.services.marketplace_mp_client import (
    MPConnectClient,
    MPConnectError,
    OAuthTokens,
)

pytestmark = pytest.mark.integration


@pytest.fixture
def merchant(pg_app, monkeypatch):
    from app.models import Restaurant, User, db

    suffix = uuid.uuid4().hex
    with pg_app.app_context():
        store = Restaurant(name='Synthetic MP merchant', slug='mp-' + suffix,
                           whatsapp_phone='3000000000', marketplace_enabled=True,
                           marketplace_status='approved')
        db.session.add(store)
        db.session.flush()
        actor = User(username='Synthetic owner', email=suffix+'@example.invalid',
                     password='unusable-test-only', role='owner', restaurant_id=store.id)
        db.session.add(actor)
        db.session.commit()
        ids = actor.id, store.id
    for name, value in {
        'MP_CONNECT_CLIENT_ID': '123456', 'MP_CONNECT_CLIENT_SECRET': 'synthetic-secret',
        'MP_CONNECT_REDIRECT_URI': 'https://hub.example.test/api/v1/marketplace/merchant/mp/callback',
        'MP_CONNECT_ENCRYPTION_KEY': 'synthetic-encryption-key-at-least-32-characters',  # gitleaks:allow -- synthetic fixture
        'MP_CONNECT_REQUESTS_ENABLED': True,
    }.items():
        monkeypatch.setitem(pg_app.config, name, value)
    return ids


def grant():
    return OAuthTokens('TEST-synthetic-access', 'synthetic-refresh', 123, 3600,
                       frozenset({'read', 'write', 'offline_access'}))


def launch(app, actor):
    from app.services import marketplace_mp_flow as flow

    with app.app_context():
        started = flow.begin(actor)
        ticket = parse_qs(urlsplit(started['browser_url']).query)['ticket'][0]
        url, cookie_name, nonce = flow.bind_browser(ticket)
        state = parse_qs(urlsplit(url).query)['state'][0]
        return state, {cookie_name: nonce}, started


def test_callback_is_browser_bound_single_use_and_tokens_are_encrypted(pg_app, merchant):
    from app.services import marketplace_mp_flow as flow

    actor, store = merchant
    state, cookies, _ = launch(pg_app, actor)
    with patch.object(MPConnectClient, 'exchange', return_value=grant()) as provider:
        with pg_app.app_context(), pytest.raises(ValueError):
            flow.finish(state, {}, code='synthetic-code')
        provider.assert_not_called()
        with pg_app.app_context():
            result = flow.finish(state, cookies, code='synthetic-code')
            assert result['status'] == 'connected' and 'token' not in str(result)
        with pg_app.app_context(), pytest.raises(ValueError):
            flow.finish(state, cookies, code='synthetic-code')
        assert provider.call_count == 1
    from app.models import db
    with pg_app.app_context(), db.engine.connect() as observer:
        saved = observer.execute(text('SELECT access_ciphertext,refresh_ciphertext FROM mp_credentials '
                                      'WHERE restaurant_id=:id'), {'id': store}).one()
        assert b'TEST-synthetic-access' not in bytes(saved[0])
        assert b'synthetic-refresh' not in bytes(saved[1])
        assert observer.execute(text('SELECT status FROM mp_oauth_attempts WHERE restaurant_id=:id'),
                                {'id': store}).scalar_one() == 'connected'
        from sqlalchemy.exc import DBAPIError
        with pytest.raises(DBAPIError), observer.begin_nested():
            observer.execute(text("UPDATE mp_connection_events SET kind='tampered' WHERE restaurant_id=:id"),
                             {'id': store})


def test_concurrent_callback_exchanges_code_only_once(pg_app, merchant):
    from app.services import marketplace_mp_flow as flow

    state, cookies, _ = launch(pg_app, merchant[0])
    def complete():
        with pg_app.app_context():
            try:
                return flow.finish(state, cookies, code='synthetic-code')['status']
            except ValueError:
                return 'rejected'
    with patch.object(MPConnectClient, 'exchange', return_value=grant()) as provider, ThreadPoolExecutor(2) as pool:
        results = list(pool.map(lambda _: complete(), range(2)))
    assert sorted(results) == ['connected', 'rejected']
    assert provider.call_count == 1


def test_uncertain_exchange_cannot_be_replayed(pg_app, merchant):
    from app.services import marketplace_mp_flow as flow

    state, cookies, _ = launch(pg_app, merchant[0])
    with patch.object(MPConnectClient, 'exchange', side_effect=MPConnectError('uncertain', uncertain=True)) as provider:
        with pg_app.app_context():
            assert flow.finish(state, cookies, code='synthetic-code')['status'] == 'uncertain'
        with pg_app.app_context(), pytest.raises(ValueError):
            flow.finish(state, cookies, code='synthetic-code')
        assert provider.call_count == 1


def test_disconnect_during_provider_call_cannot_reconnect(pg_app, merchant):
    from app.services import marketplace_mp_flow as flow
    from app.services.marketplace_mp_credentials import disconnect, public_status

    actor, store = merchant
    state, cookies, _ = launch(pg_app, actor)
    def exchanged(*args):
        with pg_app.app_context():
            disconnect(actor)
        return grant()
    with patch.object(MPConnectClient, 'exchange', side_effect=exchanged), pg_app.app_context():
        assert flow.finish(state, cookies, code='synthetic-code')['status'] == 'cancelled'
        assert public_status(store)['status'] == 'disconnected'


def test_http_handoff_callback_and_status_never_return_tokens(pg_app, merchant):
    from flask_jwt_extended import create_access_token

    with pg_app.app_context():
        jwt = create_access_token(identity=str(merchant[0]))
    headers = {'Authorization': 'Bearer '+jwt}
    base = 'https://hub.example.test'
    with pg_app.test_client() as browser:
        start = browser.post('/api/v1/marketplace/merchant/mp/authorizations', headers=headers, base_url=base)
        assert start.status_code == 201, start.json
        handoff = browser.get(start.json['data']['browser_url'])
        assert handoff.status_code == 303
        cookie = handoff.headers['Set-Cookie']
        assert 'HttpOnly' in cookie and 'Secure' in cookie and 'SameSite=Lax' in cookie
        assert 'Path=/api/v1/marketplace/merchant/mp/callback' in cookie
        assert handoff.headers['Referrer-Policy'] == 'no-referrer'
        state = parse_qs(urlsplit(handoff.location).query)['state'][0]
        with patch.object(MPConnectClient, 'exchange', return_value=grant()) as provider:
            response = browser.get('/api/v1/marketplace/merchant/mp/callback',
                                   query_string={'state': state, 'code': 'synthetic-code'}, base_url=base)
            assert response.status_code == 200 and response.json['data']['status'] == 'connected'
            assert provider.call_count == 1
            assert b'TEST-synthetic-access' not in response.data and b'synthetic-refresh' not in response.data
        status = browser.get('/api/v1/marketplace/merchant/mp', headers=headers, base_url=base)
        assert status.json['data']['ready_for_sandbox_payments'] is True
        assert status.headers['Cache-Control'] == 'no-store'


def test_disconnect_preserves_old_credential_but_blocks_new_payments(pg_app, merchant):
    from app.models import db
    from app.models.mp_connect import MPConnection, MPCredential
    from app.services import marketplace_mp_credentials as credentials
    from app.services import marketplace_mp_flow as flow

    state, cookies, _ = launch(pg_app, merchant[0])
    with patch.object(MPConnectClient, 'exchange', return_value=grant()), pg_app.app_context():
        flow.finish(state, cookies, code='synthetic-code')
        credential_id = db.session.get(MPConnection, merchant[1]).credential_id
        assert credentials.for_new_payment(merchant[1]).seller_id == 123
        db.session.rollback()
        credentials.disconnect(merchant[0])
        with pytest.raises(MPConnectError):
            credentials.for_new_payment(merchant[1])
        db.session.rollback()
        assert credentials.for_existing_payment(credential_id, merchant[1]).access_token == grant().access_token
        assert db.session.get(MPCredential, credential_id) is not None


def test_refresh_rotates_encrypted_pair_and_does_not_reactivate_disconnect(pg_app, merchant):
    from app.models import db
    from app.models.mp_connect import MPConnection
    from app.services import marketplace_mp_credentials as credentials
    from app.services import marketplace_mp_flow as flow

    state, cookies, _ = launch(pg_app, merchant[0])
    with patch.object(MPConnectClient, 'exchange', return_value=grant()), pg_app.app_context():
        flow.finish(state, cookies, code='synthetic-code')
        credential_id = db.session.get(MPConnection, merchant[1]).credential_id
    def rotated(*args, **kwargs):
        with pg_app.app_context():
            credentials.disconnect(merchant[0])
        return OAuthTokens('TEST-rotated-access', 'rotated-refresh', 123, 7200, grant().scopes)
    with patch.object(MPConnectClient, 'refresh', side_effect=rotated) as provider, pg_app.app_context():
        result = credentials.refresh(merchant[0])
        assert result['status'] == 'disconnected'
        old = credentials.for_existing_payment(credential_id, merchant[1])
        assert old.access_token == 'TEST-rotated-access' and old.refresh_token == 'rotated-refresh'
        assert provider.call_count == 1


def test_denied_expired_and_superseded_intents_never_exchange(pg_app, merchant):
    from datetime import timedelta

    from app.models import db
    from app.models.mp_connect import MPOAuthAttempt
    from app.services import marketplace_mp_common as common
    from app.services import marketplace_mp_flow as flow

    state, cookies, _ = launch(pg_app, merchant[0])
    with patch.object(MPConnectClient, 'exchange') as provider, pg_app.app_context():
        assert flow.finish(state, cookies, error='access_denied')['status'] == 'denied'
        provider.assert_not_called()
    state, cookies, _ = launch(pg_app, merchant[0])
    with pg_app.app_context():
        attempt = MPOAuthAttempt.query.filter_by(state_hash=common.digest(state)).one()
        attempt.expires_at = common.now()-timedelta(seconds=1)
        db.session.commit()
    with patch.object(MPConnectClient, 'exchange') as provider, pg_app.app_context(), pytest.raises(ValueError):
        flow.finish(state, cookies, code='synthetic-code')
    provider.assert_not_called()
    old_state, old_cookies, _ = launch(pg_app, merchant[0])
    launch(pg_app, merchant[0])
    with patch.object(MPConnectClient, 'exchange') as provider, pg_app.app_context(), pytest.raises(ValueError):
        flow.finish(old_state, old_cookies, code='synthetic-code')
    provider.assert_not_called()


def test_pending_merchant_and_inactive_owner_cannot_start(pg_app, merchant):
    from app.models import Restaurant, User, db
    from app.services import marketplace_mp_flow as flow

    with pg_app.app_context(), patch.object(MPConnectClient, 'exchange') as provider:
        store = db.session.get(Restaurant, merchant[1])
        store.marketplace_status = 'pending'
        db.session.commit()
        with pytest.raises(ValueError):
            flow.begin(merchant[0])
        store = db.session.get(Restaurant, merchant[1])
        store.marketplace_status = 'approved'
        actor = db.session.get(User, merchant[0])
        actor.is_active = False
        db.session.commit()
        with pytest.raises(ValueError):
            flow.begin(merchant[0])
        provider.assert_not_called()


def test_finalization_sql_failure_rolls_back_tokens_but_never_reopens_code(pg_app, merchant, monkeypatch):
    from app.models import db
    from app.models.mp_connect import MPConnection, MPCredential, MPOAuthAttempt
    from app.services import marketplace_mp_common as common
    from app.services import marketplace_mp_flow as flow

    state, cookies, _ = launch(pg_app, merchant[0])
    audit = common.audit
    def fail_after_sql(store, actor, kind, attempt=None):
        audit(store, actor, kind, attempt)
        if kind == 'connected':
            db.session.flush()
            raise RuntimeError('Synthetic failure after SQL')
    monkeypatch.setattr(common, 'audit', fail_after_sql)
    with patch.object(MPConnectClient, 'exchange', return_value=grant()) as provider:
        with pg_app.app_context(), pytest.raises(RuntimeError):
            flow.finish(state, cookies, code='synthetic-code')
        with pg_app.app_context():
            assert MPCredential.query.filter_by(restaurant_id=merchant[1]).count() == 0
            assert db.session.get(MPConnection, merchant[1]).status == 'disconnected'
            attempt = MPOAuthAttempt.query.filter_by(state_hash=common.digest(state)).one()
            assert attempt.status == 'processing' and attempt.consumed_at is not None
        with pg_app.app_context(), pytest.raises(ValueError):
            flow.finish(state, cookies, code='synthetic-code')
        assert provider.call_count == 1


def test_two_refresh_workers_only_send_one_grant(pg_app, merchant):
    import threading

    from app.services import marketplace_mp_credentials as credentials
    from app.services import marketplace_mp_flow as flow

    state, cookies, _ = launch(pg_app, merchant[0])
    with patch.object(MPConnectClient, 'exchange', return_value=grant()), pg_app.app_context():
        flow.finish(state, cookies, code='synthetic-code')
    entered, release = threading.Event(), threading.Event()
    def slow_refresh(*args, **kwargs):
        entered.set()
        assert release.wait(10)
        return grant()
    def first():
        with pg_app.app_context():
            return credentials.refresh(merchant[0])
    with patch.object(MPConnectClient, 'refresh', side_effect=slow_refresh) as provider, ThreadPoolExecutor(1) as pool:
        future = pool.submit(first)
        try:
            assert entered.wait(10)
            with pg_app.app_context(), pytest.raises(MPConnectError):
                credentials.refresh(merchant[0])
        finally:
            release.set()
        assert future.result()['status'] == 'connected'
        assert provider.call_count == 1


def test_refresh_uncertainty_blocks_new_payments_and_never_retries(pg_app, merchant):
    from app.services import marketplace_mp_credentials as credentials
    from app.services import marketplace_mp_flow as flow

    state, cookies, _ = launch(pg_app, merchant[0])
    with patch.object(MPConnectClient, 'exchange', return_value=grant()), pg_app.app_context():
        flow.finish(state, cookies, code='synthetic-code')
    with patch.object(MPConnectClient, 'refresh', side_effect=MPConnectError('uncertain', uncertain=True)) as provider:
        with pg_app.app_context():
            result = credentials.refresh(merchant[0])
            assert result['status'] == 'reconnect_required'
            assert not result['ready_for_sandbox_payments']
        with pg_app.app_context(), pytest.raises(MPConnectError):
            credentials.refresh(merchant[0])
        with pg_app.app_context(), pytest.raises(MPConnectError):
            credentials.for_new_payment(merchant[1])
        assert provider.call_count == 1


def test_expired_credentials_of_previous_payment_can_renew_while_disconnected(pg_app, merchant):
    from datetime import timedelta

    from app.models import db
    from app.models.mp_connect import MPConnection, MPCredential
    from app.services import marketplace_mp_common as common
    from app.services import marketplace_mp_credentials as credentials
    from app.services import marketplace_mp_flow as flow

    state, cookies, _ = launch(pg_app, merchant[0])
    with patch.object(MPConnectClient, 'exchange', return_value=grant()), pg_app.app_context():
        flow.finish(state, cookies, code='synthetic-code')
        identifier = db.session.get(MPConnection, merchant[1]).credential_id
        credential = db.session.get(MPCredential, identifier)
        credential.expires_at = common.now()-timedelta(seconds=1)
        db.session.commit()
        credentials.disconnect(merchant[0])
    with patch.object(MPConnectClient, 'refresh', return_value=grant()) as provider, pg_app.app_context():
        result = credentials.refresh_existing_payment(identifier, merchant[1], actor_id=merchant[0])
        assert result['status'] == 'disconnected'
        assert credentials.for_existing_payment(identifier, merchant[1]).seller_id == 123
        with pytest.raises(MPConnectError):
            credentials.for_new_payment(merchant[1])
        assert provider.call_count == 1
