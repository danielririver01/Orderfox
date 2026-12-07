"""Resultados correlacionados y consultas faciales, sin proveedor real ni activación."""
from unittest.mock import Mock, patch

import pytest
import requests

from app.services.truora_client import TruoraClient, TruoraUnavailable

ACCOUNT = 'merchant-1-dossier-2'
VALIDATION = 'VLDsynthetic123'


def payload(kind='document-validation', **changes):
    return {'validation_id': VALIDATION, 'account_id': ACCOUNT, 'type': kind,
            'validation_status': 'success', **changes}


@pytest.mark.parametrize('identifier', ['', 'bad', None, 14, 'VLD../wrong'])
def test_document_creation_rejects_malformed_provider_id(app, identifier):
    response = Mock(status_code=200, json=lambda: payload(validation_id=identifier))
    with patch.dict(app.config, TRUORA_REQUESTS_ENABLED=True, TRUORA_API_KEY='synthetic'), \
            patch('requests.request', return_value=response), pytest.raises(TruoraUnavailable):
        TruoraClient().create_document(ACCOUNT, user_authorized=True)


def test_reads_face_result_only_for_expected_identity_id_and_kind(app):
    response = Mock(status_code=200, json=lambda: payload('face-recognition'))
    with patch.dict(app.config, TRUORA_REQUESTS_ENABLED=True, TRUORA_API_KEY='synthetic'), \
            patch('requests.request', return_value=response) as network:
        result = TruoraClient().read_face_validation(VALIDATION, ACCOUNT)
        assert result.kind == 'face-recognition' and result.account_id == ACCOUNT
        assert result.status == 'success'
        assert network.call_args.args[0] == 'GET'
        with pytest.raises(TruoraUnavailable):
            TruoraClient().read_face_validation(VALIDATION, 'merchant-8-dossier-9')
        with pytest.raises(TruoraUnavailable):
            TruoraClient().read_face_validation('VLDdifferent123', ACCOUNT)
        with pytest.raises(TruoraUnavailable):
            TruoraClient().read_validation(VALIDATION, ACCOUNT)


def test_face_read_disabled_even_with_key(app):
    with patch.dict(app.config, TRUORA_REQUESTS_ENABLED=False, TRUORA_API_KEY='synthetic'), \
            patch('requests.request') as network, pytest.raises(TruoraUnavailable):
        TruoraClient().read_face_validation(VALIDATION, ACCOUNT)
    network.assert_not_called()


def test_uncertain_document_post_is_never_retried(app):
    with patch.dict(app.config, TRUORA_REQUESTS_ENABLED=True, TRUORA_API_KEY='synthetic'), \
            patch('requests.request', side_effect=requests.Timeout) as network, \
            pytest.raises(TruoraUnavailable):
        TruoraClient().create_document(ACCOUNT, user_authorized=True)
    assert network.call_count == 1


def test_failure_preserves_structured_reason_without_free_text_or_private_details(app):
    body = payload('face-recognition', validation_status='failure', failure_status='declined',
                   declined_reason='liveness_verification_not_passed', remaining_retries=2,
                   message='PRIVATE PROVIDER MESSAGE', details={'private_face_url': 'synthetic'})
    response = Mock(status_code=200, json=lambda: body)
    with patch.dict(app.config, TRUORA_REQUESTS_ENABLED=True, TRUORA_API_KEY='synthetic'), \
            patch('requests.request', return_value=response):
        result = TruoraClient().read_face_validation(VALIDATION, ACCOUNT)
    assert result.status == 'failure'
    assert result.failure_status == 'declined'
    assert result.reason == 'liveness_verification_not_passed'
    assert result.remaining_retries == 2
    assert 'PRIVATE' not in repr(result) and 'private_face_url' not in repr(result)


@pytest.mark.parametrize('changes', [
    {'remaining_retries': True}, {'remaining_retries': -1}, {'remaining_retries': '2'},
    {'failure_status': 'PRIVATE arbitrary message'},
    {'failure_status': 'declined', 'declined_reason': {'private': 'data'}},
    {'validation_status': 'success', 'failure_status': 'declined'},
    {'validation_status': 'unknown'},
])
def test_malformed_or_contradictory_provider_results_are_not_accepted(app, changes):
    body = payload('face-recognition', validation_status='failure') | changes
    response = Mock(status_code=200, json=lambda: body)
    with patch.dict(app.config, TRUORA_REQUESTS_ENABLED=True, TRUORA_API_KEY='synthetic'), \
            patch('requests.request', return_value=response), pytest.raises(TruoraUnavailable):
        TruoraClient().read_face_validation(VALIDATION, ACCOUNT)
