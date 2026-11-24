"""VLZ-80: evidencia privada, OTP y activaciÃ³n tras comprobaciÃ³n humana."""
import io
import json
import re
from datetime import datetime, timedelta, timezone
from unittest.mock import patch

import pytest
from flask_jwt_extended import create_access_token
from PIL import Image
from werkzeug.datastructures import FileStorage

from app.models import (
    BusinessHour,
    MarketplaceCategory,
    Restaurant,
    RestaurantMarketplaceCategory,
    User,
    db,
)
from app.models.merchant_dossier import MerchantDossier
from app.services import merchant_dossier_service as service


@pytest.fixture
def setup(app, db, sample_user, tmp_path):
    contract = tmp_path / 'agreement.md'
    contract.write_text('Acuerdo de pruebas v1.0. Solo entorno de pruebas.', encoding='utf-8')
    with patch.dict(app.config, MERCHANT_EVIDENCE_KEY='test-evidence-key-longer-than-32-chars',
                    MERCHANT_CONTRACT_FILE=str(contract), MERCHANT_CONTRACT_VERSION='test-v1'):
        category = MarketplaceCategory(name='Pruebas', slug='pruebas')
        operator = User(username='operator', email='review@test.com', password='hash', role='operator')
        db.session.add_all([category, operator])
        db.session.flush()
        _prepare_store(sample_user.restaurant, category.id)
        db.session.commit()
        yield sample_user, operator, category


def _prepare_store(store, category_id):
    from datetime import time
    store.address = 'DirecciÃ³n de prueba'
    store.location = 'POINT(-75 5)'
    store.marketplace_enabled = False
    store.marketplace_status = 'pending'
    db.session.add(BusinessHour(restaurant_id=store.id, weekday=0, opens_at=time(8), closes_at=time(18)))
    db.session.add(RestaurantMarketplaceCategory(restaurant_id=store.id, category_id=category_id))


def _files():
    image = io.BytesIO()
    Image.new('RGB', (80, 80), 'white').save(image, format='PNG')
    return {k: FileStorage(stream=io.BytesIO(image.getvalue()), filename=k+'.png')
            for k in service.KINDS}


def _create(owner):
    return service.create(owner, {'legal_name': 'Persona Prueba', 'document_id': '12345',
                                   'device': 'Dispositivo de prueba'}, _files())


def _code(owner, row):
    with patch.object(service, 'send_email', return_value=True) as mail:
        service.send_code(owner, row.id)
    return re.search(r'\b\d{6}\b', mail.call_args.args[3]).group()


def _accept(owner, row):
    code = _code(owner, row)
    return service.accept(owner, row.id, code, json.loads(row.snapshot)['contract']['sha256'])


def _checks(value=True):
    return dict.fromkeys(service.CHECKS, value)


def test_evidence_and_manual_review(setup):
    owner, operator, _ = setup
    row = _accept(owner, _create(owner))
    service.verify(row)
    assert row.status == 'pending'
    assert not owner.restaurant.marketplace_enabled
    assert all(b'PNG' not in doc.ciphertext[:20] for doc in row.documents)
    service.review(operator, row.id, _checks(), 'Documentos y selfie contrastados manualmente')
    assert row.status == 'approved'
    assert owner.restaurant.marketplace_enabled
    assert row.reviewed_by == operator.id
    assert row.accepted_at and row.reviewed_at and row.seal


@pytest.mark.parametrize('check', service.CHECKS)
def test_mismatch_never_activates(setup, check):
    owner, operator, _ = setup
    row = _accept(owner, _create(owner))
    checks = _checks()
    checks[check] = False
    service.review(operator, row.id, checks, 'No coincide: '+check)
    assert row.status == 'observed'
    assert not owner.restaurant.marketplace_enabled
    replacement = _create(owner)
    assert replacement.id != row.id
    assert row.seal


def test_wrong_otp_exhaustion_and_resend(setup):
    owner, _, _ = setup
    row = _create(owner)
    code = _code(owner, row)
    bad = '000000' if code != '000000' else '111111'
    for _ in range(5):
        with pytest.raises(ValueError, match='incorrecto'):
            service.accept(owner, row.id, bad, json.loads(row.snapshot)['contract']['sha256'])
    with pytest.raises(ValueError, match='Solicita'):
        service.accept(owner, row.id, code, json.loads(row.snapshot)['contract']['sha256'])
    assert row.status == 'draft'
    assert row.otp_attempts == 5
    with pytest.raises(ValueError, match='minuto'):
        service.send_code(owner, row.id)


def test_expiry_hash_mismatch_and_mail_failure(setup):
    owner, _, _ = setup
    row = _create(owner)
    with patch.object(service, 'send_email', return_value=False), pytest.raises(ValueError, match='enviar'):
        service.send_code(owner, row.id)
    assert row.otp_hash is None
    code = _code(owner, row)
    with pytest.raises(ValueError, match='texto exacto'):
        service.accept(owner, row.id, code, 'wrong-hash')
    row.otp_expires_at = datetime.now(timezone.utc)-timedelta(seconds=1)
    db.session.commit()
    with pytest.raises(ValueError, match='Solicita'):
        service.accept(owner, row.id, code, json.loads(row.snapshot)['contract']['sha256'])


def test_tampering_and_missing_checks_never_activate(setup):
    owner, operator, _ = setup
    row = _accept(owner, _create(owner))
    with pytest.raises(ValueError, match='resultado'):
        service.review(operator, row.id, {}, 'Test')
    snapshot = row.snapshot
    row.snapshot += ' '
    db.session.commit()
    with pytest.raises(ValueError, match='integridad'):
        service.review(operator, row.id, _checks(), 'Test')
    row.snapshot = snapshot
    row.documents[0].sha256 = '0'*64
    db.session.commit()
    with pytest.raises(ValueError, match='integridad'):
        service.review(operator, row.id, _checks(), 'Test')
    assert not owner.restaurant.marketplace_enabled


def test_unpublished_contract_and_duplicate_draft_fail_closed(setup, app, tmp_path):
    owner, _, _ = setup
    path = tmp_path/'incomplete.md'
    path.write_text('Contrato [NIT pendiente]', encoding='utf-8')
    with patch.dict(app.config, MERCHANT_CONTRACT_FILE=str(path)), pytest.raises(ValueError, match='pendientes'):
        _create(owner)
    assert MerchantDossier.query.count() == 0
    _create(owner)
    with pytest.raises(ValueError, match='expediente'):
        _create(owner)


def test_private_routes_and_legacy_review_cannot_bypass(setup, client, app):
    owner, operator, _ = setup
    row = _accept(owner, _create(owner))
    with app.test_request_context():
        owner_token = create_access_token(identity=str(owner.id), additional_claims={'actor': 'user'})
        operator_token = create_access_token(identity=str(operator.id), additional_claims={'actor': 'user'})
    header = lambda token: {'Authorization': 'Bearer '+token}
    doc = f'/api/v1/marketplace/operator/dossiers/{row.id}/documents/selfie'
    assert client.get(doc).status_code == 401
    assert client.get(doc, headers=header(owner_token)).status_code == 403
    response = client.get(doc, headers=header(operator_token))
    assert response.status_code == 200
    assert 'no-store' in response.headers['Cache-Control']
    assert response.mimetype == 'image/png'
    receipt = client.get(f'/api/v1/marketplace/merchant/dossiers/{row.id}/receipt',
                         headers=header(owner_token))
    assert receipt.status_code == 200
    assert receipt.mimetype == 'application/pdf'
    assert receipt.data.startswith(b'%PDF-')
    old = f'/api/v1/marketplace/operator/stores/{owner.restaurant_id}/review'
    assert client.post(old, headers=header(operator_token), json={
        'decision': 'approved', 'reason': 'Bypass',
    }).status_code == 400
    assert not owner.restaurant.marketplace_enabled


def test_replay_and_other_owner_cannot_accept(setup):
    owner, operator, _ = setup
    row = _create(owner)
    code = _code(owner, row)
    digest = json.loads(row.snapshot)['contract']['sha256']
    with pytest.raises(ValueError, match='encontrado'):
        service.accept(operator, row.id, code, digest)
    service.accept(owner, row.id, code, digest)
    with pytest.raises(ValueError, match='encontrado'):
        service.accept(owner, row.id, code, digest)
    assert row.status == 'pending'


def test_300_synthetic_remote_manual_dossiers(setup):
    _, operator, category = setup
    for index in range(300):
        store = Restaurant(name=f'Prueba {index}', slug=f'bulk-{index}', whatsapp_phone='3001234567')
        db.session.add(store)
        db.session.flush()
        owner = User(restaurant_id=store.id, username=f'bulk-{index}',
                     email=f'bulk-{index}@example.test', password='not-a-real-login', role='owner')
        db.session.add(owner)
        _prepare_store(store, category.id)
        db.session.commit()
        row = _accept(owner, _create(owner))
        service.review(operator, row.id, _checks(), 'RevisiÃ³n sintÃ©tica favorable')
        service.verify(row)
        assert store.marketplace_enabled
    rows = MerchantDossier.query.all()
    assert len(rows) == 300
    assert all(row.status == 'approved' and len(row.documents) == 4
               and row.reviewed_by and row.checks and row.accepted_at for row in rows)
