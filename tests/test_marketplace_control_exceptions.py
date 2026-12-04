"""Control recibe excepciones verificables, no todas las solicitudes pendientes."""
# ruff: noqa: F811
import json

import pytest
from flask_jwt_extended import create_access_token

from tests.test_marketplace_merchant_dossiers import (  # noqa: F401
    _accept,
    _create,
    setup,
)

ROOT = '/api/v1/marketplace/operator/exceptions'


def headers(app, actor):
    with app.test_request_context():
        return {'Authorization': 'Bearer ' + create_access_token(identity=str(actor.id))}


def record(owner, row, **changes):
    from app.services.merchant_exception_service import record_exception
    payload = {'issue_code': 'identity_mismatch', 'finding': 'El nombre leído no coincide con el declarado.',
               'checks': {'identity_matches': 'attention', 'selfie_matches': 'passed', 'documents_valid': 'passed'},
               'source': 'synthetic', 'source_reference': 'qa-result-1',
               'account_id': f'merchant-{owner.restaurant_id}-dossier-{row.id}'}
    return record_exception(row.id, **{**payload, **changes})


def test_pending_is_not_an_exception_and_queue_is_private(setup, app, client):
    owner, operator, _ = setup
    _accept(owner, _create(owner))
    assert client.get(ROOT).status_code == 401
    assert client.get(ROOT, headers=headers(app, owner)).status_code == 403
    response = client.get(ROOT, headers=headers(app, operator))
    assert response.status_code == 200
    assert response.json['data'] == []
    assert 'no-store' in response.headers['Cache-Control']


def test_inactive_operator_cannot_open_control_or_read_cases(setup, app, client, db):
    owner, operator, _ = setup
    row = _accept(owner, _create(owner))
    record(owner, row)
    operator.is_active = False
    db.session.commit()
    with client.session_transaction() as session:
        session['user_id'] = operator.id
    assert client.get('/api/v1/marketplace/operator/control').status_code == 403
    response = client.get(ROOT, headers=headers(app, operator))
    assert response.status_code == 403
    assert 'evidence' not in response.get_data(as_text=True)


@pytest.mark.parametrize('changes', [
    {'issue_code': 'blurry_photo'},
    {'checks': {'identity_matches': 'unavailable', 'selfie_matches': 'passed', 'documents_valid': 'passed'}},
    {'account_id': 'merchant-999-dossier-999'},
    {'issue_code': 'repeated_inconclusive'},
])
def test_retry_outage_unbound_and_unexhausted_results_never_enter_queue(setup, changes):
    owner, _, _ = setup
    row = _accept(owner, _create(owner))
    with pytest.raises(ValueError):
        record(owner, row, **changes)
    from app.models.merchant_exception import MerchantException
    assert MerchantException.query.count() == 0
    assert not owner.restaurant.marketplace_enabled


def test_case_explains_finding_and_resolution_without_rewriting_evidence(setup, app, client):
    owner, operator, _ = setup
    row = _accept(owner, _create(owner))
    original = row.snapshot, row.seal
    case = record(owner, row)
    assert record(owner, row).id == case.id
    response = client.get(ROOT, headers=headers(app, operator)).json['data']
    assert len(response) == 1
    assert response[0]['finding'] == 'El nombre leído no coincide con el declarado.'
    assert response[0]['to_resolve']
    assert response[0]['checks']['selfie_matches'] == 'passed'
    assert response[0]['dossier']['id'] == row.id
    assert response[0]['profile']['name'] == owner.restaurant.name
    assert (row.snapshot, row.seal) == original


def test_approve_requires_resolution_and_audits_single_atomic_decision(setup, app, client):
    owner, operator, _ = setup
    row = _accept(owner, _create(owner))
    original = row.snapshot, row.seal
    case = record(owner, row)
    url = f'{ROOT}/{case.id}/resolve'
    body = {'decision': 'approve', 'reason': 'Representación e identidad contrastadas.', 'confirmations': {}}
    assert client.post(url, headers=headers(app, owner), json=body).status_code == 403
    assert client.post(url, headers=headers(app, operator), json=body).status_code == 400
    assert not owner.restaurant.marketplace_enabled
    body['confirmations'] = {'exception_resolved': True, 'identity_matches': True}
    response = client.post(url, headers=headers(app, operator), json=body)
    assert response.status_code == 200, response.json
    assert row.status == 'approved' and owner.restaurant.marketplace_enabled
    assert case.status == 'resolved' and case.decision == 'approve'
    assert case.resolved_by == operator.id and case.resolved_at
    assert case.reason == body['reason']
    assert json.loads(case.confirmations) == body['confirmations']
    assert (row.snapshot, row.seal) == original
    assert client.get(ROOT, headers=headers(app, operator)).json['data'] == []
    assert client.post(url, headers=headers(app, operator), json=body).status_code == 400


def test_reject_requires_reason_and_does_not_publish_even_if_checks_passed(setup, app, client):
    owner, operator, _ = setup
    row = _accept(owner, _create(owner))
    case = record(owner, row, issue_code='possible_duplicate', checks=dict.fromkeys(
        ('identity_matches', 'selfie_matches', 'documents_valid'), 'passed'))
    url = f'{ROOT}/{case.id}/resolve'
    body = {'decision': 'reject', 'reason': ' ', 'confirmations': {}}
    assert client.post(url, headers=headers(app, operator), json=body).status_code == 400
    body['reason'] = 'No se pudo acreditar la representación de esta cuenta.'
    response = client.post(url, headers=headers(app, operator), json=body)
    assert response.status_code == 200, response.json
    assert row.status == 'observed'  # Compatible con Hub y el contrato histórico.
    assert not owner.restaurant.marketplace_enabled
    assert case.decision == 'reject' and case.reason == body['reason']
    assert row.reason == body['reason']


def test_legacy_review_cannot_bypass_an_open_exception(setup):
    owner, operator, _ = setup
    row = _accept(owner, _create(owner))
    record(owner, row)
    from app.services.merchant_dossier_service import review
    with pytest.raises(ValueError, match='excepciones'):
        review(operator, row.id, dict.fromkeys(('identity_matches', 'selfie_matches', 'documents_valid'), True), 'Intento directo')
    assert not owner.restaurant.marketplace_enabled
