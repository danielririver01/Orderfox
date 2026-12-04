"""Decisión 04-dic: aceptar explícitamente desde la sesión, sin segundo OTP."""
# ruff: noqa: F811
import hashlib
import json

from flask_jwt_extended import create_access_token

from tests.test_marketplace_merchant_dossiers import _create, setup  # noqa: F401

ROOT = '/api/v1/marketplace/merchant/dossiers'


def test_authenticated_acceptance_records_evidence_and_is_idempotent(setup, app, client, db):
    owner, _, _ = setup
    row = _create(owner)
    original = json.loads(row.snapshot)
    with app.test_request_context():
        token = create_access_token(identity=str(owner.id), additional_claims={'actor': 'user'})
    headers = {'Authorization': 'Bearer ' + token, 'User-Agent': 'Hub QA synthetic device'}
    url = f'{ROOT}/{row.id}/accept'
    body = {'accepted': True, 'acceptance_method': 'authenticated_session',
            'contract_hash': original['contract']['sha256']}
    assert client.post(url, json=body).status_code == 401
    refused = client.post(url, headers=headers, json={**body, 'accepted': False})
    assert refused.status_code == 400
    wrong_text = client.post(url, headers=headers, json={**body, 'contract_hash': '0' * 64})
    assert wrong_text.status_code == 400
    assert row.accepted_at is None
    response = client.post(url, headers=headers, json=body)
    assert response.status_code == 200, response.get_json()
    evidence = response.json['data']['evidence']
    acceptance = evidence['acceptance']
    assert acceptance['method'] == 'authenticated_session'
    assert acceptance['actor_user_id'] == owner.id
    assert acceptance['device'] == 'Hub QA synthetic device'
    assert acceptance['accepted_at'] == response.json['data']['accepted_at']
    assert len(acceptance['session_fingerprint']) == 64
    assert token not in row.snapshot
    assert hashlib.sha256(evidence['contract']['text'].encode()).hexdigest() == body['contract_hash']
    assert evidence['documents'] == original['documents']
    before = row.snapshot, row.seal, row.accepted_at
    repeated = client.post(url, headers=headers, json=body)
    assert repeated.status_code == 200
    assert (row.snapshot, row.seal, row.accepted_at) == before
    assert not owner.restaurant.marketplace_enabled
    from app.services.merchant_dossier_service import verify
    verify(row)


def test_old_acceptance_contract_still_requires_its_otp(setup, app, client):
    owner, _, _ = setup
    row = _create(owner)
    with app.test_request_context():
        token = create_access_token(identity=str(owner.id))
    response = client.post(f'{ROOT}/{row.id}/accept', headers={'Authorization': 'Bearer ' + token}, json={
        'accepted': True, 'contract_hash': json.loads(row.snapshot)['contract']['sha256'],
    })
    assert response.status_code == 400
    assert row.accepted_at is None


def test_authenticated_acceptance_rejects_other_owner_operator_and_inactive_owner(setup, app, client, db):
    from app.models import User

    owner, operator, _ = setup
    row = _create(owner)
    other = User(username='other-owner', email='other-owner@example.test', password='test-only',
                 role='owner', restaurant_id=owner.restaurant_id)
    db.session.add(other)
    db.session.commit()
    url = f'{ROOT}/{row.id}/accept'
    body = {'accepted': True, 'acceptance_method': 'authenticated_session',
            'contract_hash': json.loads(row.snapshot)['contract']['sha256']}
    for actor, expected in ((other, 400), (operator, 403)):
        with app.test_request_context():
            token = create_access_token(identity=str(actor.id))
        assert client.post(url, headers={'Authorization': 'Bearer ' + token}, json=body).status_code == expected
        assert row.accepted_at is None and row.seal is None
    owner.is_active = False
    db.session.commit()
    with app.test_request_context():
        token = create_access_token(identity=str(owner.id))
    assert client.post(url, headers={'Authorization': 'Bearer ' + token}, json=body).status_code == 400
    assert row.accepted_at is None and not owner.restaurant.marketplace_enabled
