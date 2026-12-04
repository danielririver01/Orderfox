"""Decisiones humanas: persistencia, concurrencia y rollback reales en PostgreSQL."""
import io
import json
import threading
import uuid
from concurrent.futures import ThreadPoolExecutor
from datetime import time, timezone

import pytest
from flask_jwt_extended import create_access_token
from PIL import Image
from sqlalchemy import text
from werkzeug.datastructures import FileStorage

pytestmark = pytest.mark.integration
ROOT = '/api/v1/marketplace/operator/exceptions'


def seed(scenario, monkeypatch, tmp_path):
    from app.models import (
        BusinessHour,
        MarketplaceCategory,
        Restaurant,
        RestaurantMarketplaceCategory,
        User,
        db,
    )
    from app.services import merchant_dossier_service as dossiers
    from app.services.merchant_exception_service import record_exception

    agreement = tmp_path / 'control-agreement.md'
    agreement.write_text('Acuerdo sintético para pruebas PostgreSQL. Sin validez comercial.', encoding='utf8')
    monkeypatch.setitem(scenario.app.config, 'MERCHANT_EVIDENCE_KEY', 'synthetic-pg-exceptions-key-longer-than-32-chars')
    monkeypatch.setitem(scenario.app.config, 'MERCHANT_CONTRACT_FILE', str(agreement))
    monkeypatch.setitem(scenario.app.config, 'MERCHANT_CONTRACT_VERSION', 'PG-EXCEPTION-QA-1')
    suffix = uuid.uuid4().hex
    with scenario.app.app_context():
        store = db.session.get(Restaurant, scenario.store_id)
        store.marketplace_enabled = False
        store.address = 'Dirección sintética de prueba Control'
        category = MarketplaceCategory(name='Synthetic exception', slug='exception-' + suffix)
        owner = User(username='owner-' + suffix, email='owner-' + suffix + '@example.test', password='test-only',
                     role='owner', restaurant_id=store.id)
        operator = User(username='operator-' + suffix, email='operator-' + suffix + '@example.test',
                        password='test-only', role='operator')
        db.session.add_all([category, owner, operator])
        db.session.flush()
        db.session.add_all([RestaurantMarketplaceCategory(restaurant_id=store.id, category_id=category.id),
                            BusinessHour(restaurant_id=store.id, weekday=0, opens_at=time(8), closes_at=time(18))])
        db.session.commit()
        image = io.BytesIO()
        Image.new('RGB', (80, 80), '#c4f45d').save(image, format='PNG')
        uploads = {kind: FileStorage(stream=io.BytesIO(image.getvalue()), filename=kind + '.png') for kind in ('identity', 'selfie')}
        row = dossiers.create(owner, {'legal_name': 'Persona sintética', 'document_id': 'QA-EXCEPTION', 'device': 'PG QA'}, uploads)
        dossiers.accept_authenticated(owner, row.id, json.loads(row.snapshot)['contract']['sha256'], session_id='pg-synthetic-session', device='PG QA')
        case = record_exception(row.id, issue_code='possible_duplicate', finding='Cuenta duplicada sintética para probar resolución.',
            checks=dict.fromkeys(dossiers.REQUIRED_CHECKS, 'passed'), source='synthetic', source_reference='pg-' + suffix,
            account_id=f'merchant-{store.id}-dossier-{row.id}')
        headers = {'Authorization': 'Bearer ' + create_access_token(identity=str(operator.id))}
        return case.id, row.id, operator.id, headers, row.snapshot, row.seal


def observe(scenario, case_id, dossier_id):
    with scenario.observer.connect() as connection:
        case = connection.execute(text('SELECT status,decision,reason,resolved_by,resolved_at FROM merchant_exceptions WHERE id=:id'), {'id': case_id}).one()
        dossier = connection.execute(text('SELECT status,snapshot,seal FROM merchant_dossiers WHERE id=:id'), {'id': dossier_id}).one()
        published = connection.execute(text('SELECT marketplace_enabled FROM restaurants WHERE id=:id'), {'id': scenario.store_id}).scalar_one()
        return case, dossier, published


@pytest.mark.parametrize('decision', ['approve', 'reject'])
def test_resolution_commits_evidence_and_audit_atomically(scenario, monkeypatch, tmp_path, decision):
    case_id, dossier_id, operator_id, headers, snapshot, seal = seed(scenario, monkeypatch, tmp_path)
    body = {'decision': decision, 'reason': 'Resolución sintética comprobada.', 'confirmations': {'exception_resolved': True}}
    with scenario.app.test_client() as client:
        response = client.post(f'{ROOT}/{case_id}/resolve', headers=headers, json=body)
        assert response.status_code == 200, response.json
        assert client.post(f'{ROOT}/{case_id}/resolve', headers=headers, json=body).status_code == 400
    case, dossier, published = observe(scenario, case_id, dossier_id)
    assert case.status == 'resolved' and case.decision == decision
    assert case.resolved_by == operator_id and case.reason == body['reason']
    assert case.resolved_at.tzinfo == timezone.utc
    assert (dossier.snapshot, dossier.seal) == (snapshot, seal)
    assert dossier.status == ('approved' if decision == 'approve' else 'observed')
    assert published == (decision == 'approve')


def test_competing_decisions_only_resolve_once(scenario, monkeypatch, tmp_path):
    case_id, dossier_id, _, headers, snapshot, seal = seed(scenario, monkeypatch, tmp_path)
    start = threading.Barrier(2)

    def resolve(decision):
        start.wait(timeout=10)
        with scenario.app.test_client() as client:
            response = client.post(f'{ROOT}/{case_id}/resolve', headers=headers, json={
                'decision': decision, 'reason': 'Decisión concurrente ' + decision, 'confirmations': {'exception_resolved': True}})
            return decision, response.status_code

    with ThreadPoolExecutor(max_workers=2) as pool:
        futures = [pool.submit(resolve, value) for value in ('approve', 'reject')]
        results = [future.result(timeout=30) for future in futures]
    assert sorted(code for _, code in results) == [200, 400]
    winner = next(decision for decision, code in results if code == 200)
    case, dossier, published = observe(scenario, case_id, dossier_id)
    assert case.decision == winner and case.reason == 'Decisión concurrente ' + winner
    assert (dossier.snapshot, dossier.seal) == (snapshot, seal)
    assert published == (winner == 'approve')


def test_failure_after_sql_writes_rolls_back_publication_and_audit(scenario, monkeypatch, tmp_path):
    from app.models import db

    case_id, dossier_id, _, headers, snapshot, seal = seed(scenario, monkeypatch, tmp_path)

    def fail_commit():
        db.session.flush()
        raise RuntimeError('synthetic failure after SQL writes')

    with monkeypatch.context() as patch:
        patch.setattr(db.session, 'commit', fail_commit)
        with scenario.app.test_client() as client, pytest.raises(RuntimeError, match='synthetic failure'):
            client.post(f'{ROOT}/{case_id}/resolve', headers=headers, json={
                'decision': 'approve', 'reason': 'No debe persistir', 'confirmations': {'exception_resolved': True}})
    case, dossier, published = observe(scenario, case_id, dossier_id)
    assert case.status == 'open' and case.decision is None and case.resolved_by is None
    assert dossier.status == 'pending' and published is False
    assert (dossier.snapshot, dossier.seal) == (snapshot, seal)
