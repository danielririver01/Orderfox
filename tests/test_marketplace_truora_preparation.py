"""Preparación de Truora: jamás usa la red sin habilitación explícita."""
from unittest.mock import Mock, patch

import pytest


def test_truora_is_disabled_even_if_an_api_key_exists(app):
    from app.services.truora_client import TruoraClient, TruoraUnavailable
    with patch.dict(app.config, TRUORA_API_KEY='synthetic-secret', TRUORA_REQUESTS_ENABLED=False), \
            patch('requests.request') as network, pytest.raises(TruoraUnavailable):
        TruoraClient().read_validation('VLDtest123', 'merchant-1-dossier-2')
    network.assert_not_called()


def test_truora_read_checks_the_account_binding_and_does_not_activate_anything(app):
    from app.services.truora_client import TruoraClient, TruoraUnavailable
    response = Mock(status_code=200, json=lambda: {'validation_id': 'VLDtest123',
                    'account_id': 'merchant-1-dossier-2', 'validation_status': 'success',
                    'type': 'document-validation'})
    with patch.dict(app.config, TRUORA_API_KEY='synthetic-secret', TRUORA_REQUESTS_ENABLED=True), \
            patch('requests.request', return_value=response) as network:
        result = TruoraClient().read_validation('VLDtest123', 'merchant-1-dossier-2')
        assert result.status == 'success'
        assert result.account_id == 'merchant-1-dossier-2'
        assert network.call_args.args[0] == 'GET'
        with pytest.raises(TruoraUnavailable):
            TruoraClient().read_validation('VLDtest123', 'merchant-9-dossier-9')


def test_truora_does_not_create_checks_without_explicit_consent(app):
    from app.services.truora_client import TruoraClient
    with patch.dict(app.config, TRUORA_API_KEY='synthetic-secret', TRUORA_REQUESTS_ENABLED=True), \
            patch('requests.request') as network, pytest.raises(ValueError):
        TruoraClient().create_document('merchant-1-dossier-2', user_authorized=False)
    network.assert_not_called()
