"""Hub: perfil PostGIS y aceptación/evidencia observadas desde otra conexión."""
import io
import uuid
from datetime import timezone

import pytest
from flask_jwt_extended import create_access_token
from PIL import Image
from sqlalchemy import text
from werkzeug.datastructures import FileStorage

pytestmark = pytest.mark.integration


def test_hub_profile_acceptance_and_profile_freeze_persist_independently(scenario, monkeypatch, tmp_path):
    from app.models import MarketplaceCategory, Restaurant, User, db

    agreement = tmp_path / 'agreement.md'
    agreement.write_text('Acuerdo sintético PostGIS. Sin validez comercial.', encoding='utf8')
    monkeypatch.setitem(scenario.app.config, 'MERCHANT_EVIDENCE_KEY', 'synthetic-pg-evidence-longer-than-32-chars')
    monkeypatch.setitem(scenario.app.config, 'MERCHANT_CONTRACT_FILE', str(agreement))
    monkeypatch.setitem(scenario.app.config, 'MERCHANT_CONTRACT_VERSION', 'PG-QA-1')
    suffix = uuid.uuid4().hex
    with scenario.app.app_context():
        store = Restaurant(name='Synthetic Hub PG', slug='hub-pg-' + suffix,
                           whatsapp_phone='3000000000', marketplace_enabled=False, marketplace_status='none')
        category = MarketplaceCategory(name='Synthetic Hub PG', slug='hub-cat-' + suffix)
        db.session.add_all([store, category])
        db.session.flush()
        owner = User(username='hub-pg', email=suffix + '@example.test', password='test-only', role='owner', restaurant_id=store.id)
        db.session.add(owner)
        db.session.commit()
        store_id, category_id = store.id, category.id
        headers = {'Authorization': 'Bearer ' + create_access_token(identity=str(owner.id), additional_claims={'actor': 'user'})}
    root = '/api/v1/marketplace/merchant'
    payload = {'address': 'Dirección sintética PostGIS', 'lat': 10, 'lng': 20,
               'category_ids': [category_id], 'business_hours': [{'weekday': 0, 'opens_at': '08:00', 'closes_at': '18:00'}]}
    with scenario.app.test_client() as client:
        response = client.put(root + '/onboarding', headers=headers, json=payload)
        assert response.status_code == 202, response.get_json()
        profile = client.get(root + '/profile', headers=headers)
        assert profile.status_code == 200
        assert (profile.json['data']['lat'], profile.json['data']['lng']) == (10, 20)
        with scenario.observer.connect() as connection:
            saved = connection.execute(text('SELECT address,ST_Y(location),ST_X(location),marketplace_enabled '
                                            'FROM restaurants WHERE id=:id'), {'id': store_id}).one()
            assert tuple(saved) == ('Dirección sintética PostGIS', 10, 20, False)
        image = io.BytesIO()
        Image.new('RGB', (80, 80), '#c4f45d').save(image, format='PNG')
        data = {'legal_name': 'Persona sintética PG', 'document_id': 'QA-PG-123', 'device': 'Pytest PG'}
        data.update({kind: FileStorage(stream=io.BytesIO(image.getvalue()), filename=kind + '.png') for kind in ('identity', 'selfie')})
        response = client.post(root + '/dossiers', headers=headers, data=data)
        assert response.status_code == 201, response.get_json()
        dossier = response.json['data']
        url = root + f'/dossiers/{dossier["id"]}'
        accepted = client.post(url + '/accept', headers=headers, json={
            'accepted': True, 'acceptance_method': 'authenticated_session',
            'contract_hash': dossier['evidence']['contract']['sha256'],
        })
        assert accepted.status_code == 200, accepted.get_json()
        assert accepted.json['data']['evidence']['acceptance']['method'] == 'authenticated_session'
        rejected_edit = client.put(root + '/onboarding', headers=headers, json={**payload, 'address': 'Cambio que no debe persistir'})
        assert rejected_edit.status_code == 400
        assert client.delete(url, headers=headers).status_code == 400
    with scenario.observer.connect() as connection:
        row = connection.execute(text('SELECT status,accepted_at,seal,restaurant_id FROM merchant_dossiers WHERE id=:id'), {'id': dossier['id']}).one()
        assert row.status == 'pending' and row.restaurant_id == store_id
        assert row.accepted_at.tzinfo == timezone.utc and len(row.seal) == 64
        assert connection.execute(text('SELECT address FROM restaurants WHERE id=:id'), {'id': store_id}).scalar_one() == payload['address']
        documents = connection.execute(text('SELECT kind,ciphertext FROM merchant_dossier_documents WHERE dossier_id=:id'), {'id': dossier['id']}).all()
        assert {doc.kind for doc in documents} == {'identity', 'selfie'}
        assert all(not bytes(doc.ciphertext).startswith(b'\x89PNG') for doc in documents)
