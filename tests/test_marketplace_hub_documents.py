"""Decisión 04-dic: Hub verifica identidad/RUT/selfie; el cobro usa MP Connect."""
# ruff: noqa: F811
import json

from app.models.merchant_dossier import MerchantDossier
from app.services import merchant_dossier_service as service
from tests.test_marketplace_merchant_dossiers import (  # noqa: F401
    _accept,
    _files,
    setup,
)


def test_new_hub_dossier_does_not_require_a_bank_certificate(setup):
    owner, operator, _ = setup
    uploads = _files()
    uploads.pop('bank_account')
    row = service.create(owner, {'legal_name': 'Persona sintética', 'document_id': 'TEST-123',
                                 'device': 'Prueba aislada Hub'}, uploads)
    assert {doc.kind for doc in row.documents} == {'identity', 'rut', 'selfie'}
    row = _accept(owner, row)
    service.verify(row)
    service.review(operator, row.id, {
        'identity_matches': True, 'selfie_matches': True, 'documents_valid': True,
    }, 'Excepción sintética revisada favorablemente')
    assert row.status == 'approved'
    assert owner.restaurant.marketplace_enabled
    assert 'bank_account_matches' not in json.loads(row.checks)
    assert len(MerchantDossier.query.get(row.id).documents) == 3


def test_old_accepted_evidence_is_preserved_and_remains_verifiable(setup):
    owner, _, _ = setup
    row = service.create(owner, {'legal_name': 'Legado sintético', 'document_id': 'TEST-LEGACY',
                                 'device': 'Prueba anterior'}, _files())
    row = _accept(owner, row)
    before = row.snapshot
    service.verify(row)
    assert row.snapshot == before
    assert {doc.kind for doc in row.documents} == {'identity', 'rut', 'bank_account', 'selfie'}


def test_mvp_hub_does_not_require_rut_copy(setup):
    owner, operator, _ = setup
    uploads = _files()
    uploads.pop('bank_account')
    uploads.pop('rut')
    row = service.create(owner, {'legal_name': 'MVP sintético', 'document_id': 'TEST-MVP',
                                 'device': 'Prueba mínima'}, uploads)
    assert {doc.kind for doc in row.documents} == {'identity', 'selfie'}
    row = _accept(owner, row)
    service.verify(row)
    service.review(operator, row.id, dict.fromkeys(service.REQUIRED_CHECKS, True),
                   'Excepción sintética favorable sin exigir RUT')
    assert row.status == 'approved'
    assert owner.restaurant.marketplace_enabled
