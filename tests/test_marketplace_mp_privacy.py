"""Ni credenciales, códigos ni cookies OAuth deben ir a la telemetría."""
import json
from unittest.mock import patch

import pytest

from app.services import marketplace_mp_common as common
from app.services.marketplace_mp_client import MPConnectError
from app.services.marketplace_mp_privacy import scrub_event


def test_oauth_telemetry_scrubs_query_body_cookies_locals_and_breadcrumbs():
    event = {'event_id': 'safe-event-id', 'request': {
        'url': 'https://hub.example.test/callback?code=PRIVATE_CODE', 'query_string': 'state=PRIVATE_STATE',
        'data': 'PRIVATE_BODY', 'headers': {'Cookie': 'PRIVATE_COOKIE'}, 'method': 'GET'},
        'exception': {'values': [{'type': 'DatabaseError', 'value': 'PRIVATE_MESSAGE',
                                 'stacktrace': {'frames': [{'function': 'finish', 'vars': {'token': 'PRIVATE_TOKEN'}}]}}]},
        'breadcrumbs': {'values': [{'message': 'PRIVATE_BREADCRUMB'}]},
        'extra': {'code': 'PRIVATE_CODE'}, 'user': {'email': 'PRIVATE_EMAIL'},
        'message': 'PRIVATE_MESSAGE', 'logentry': {'message': 'PRIVATE_LOG'},
        'spans': [{'description': 'PRIVATE_SPAN'}],
        'contexts': {'trace': {'trace_id': 'safe-trace-id', 'data': 'PRIVATE_CONTEXT'}}}
    result = scrub_event(event, {})
    assert 'PRIVATE_' not in json.dumps(result)
    assert result['event_id'] == 'safe-event-id'
    assert result['exception']['values'][0]['type'] == 'DatabaseError'
    assert result['exception']['values'][0]['stacktrace']['frames'][0]['function'] == 'finish'
    assert result['contexts']['trace']['trace_id'] == 'safe-trace-id'


def test_credential_ciphertext_cannot_be_swapped_between_store_or_purpose(app):
    with patch.dict(app.config, MP_CONNECT_ENCRYPTION_KEY='synthetic-private-key-at-least-32-characters'):  # gitleaks:allow -- synthetic fixture
        context = common.context(1, 'synthetic-id', 'access')
        encrypted = common.seal('synthetic-secret', context)
        assert common.unseal(encrypted, context) == 'synthetic-secret'
        for other in (common.context(2, 'synthetic-id', 'access'),
                      common.context(1, 'synthetic-id', 'refresh')):
            with pytest.raises(MPConnectError):
                common.unseal(encrypted, other)
        with pytest.raises(MPConnectError):
            common.unseal(encrypted[:-1]+b'x', context)


def test_privacy_processor_is_scoped_to_connect_requests(app, client, db):
    with patch.dict(app.config, SENTRY_DSN='synthetic-no-network'), \
            patch('sentry_sdk.get_isolation_scope') as scope:
        client.get('/api/v1/marketplace/merchant/mp/callback')
        scope.return_value.add_event_processor.assert_called_once_with(scrub_event)
        client.get('/api/v1/marketplace/categories')
        scope.return_value.add_event_processor.assert_called_once()
