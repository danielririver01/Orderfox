"""Expediente privado, aceptación autenticada y compatibilidad con el piloto."""
import base64
import hashlib
import hmac
import io
import json
import re
import secrets
from datetime import datetime, timedelta, timezone
from pathlib import Path

from cryptography.fernet import Fernet
from flask import current_app
from PIL import Image, UnidentifiedImageError

from app.models import Restaurant, db
from app.models.merchant_dossier import MerchantDossier, MerchantDossierDocument
from app.services.mail_service import send_email

KINDS = ('identity', 'rut', 'bank_account', 'selfie')
CHECKS = ('identity_matches', 'selfie_matches', 'documents_valid', 'bank_account_matches')
REQUIRED_KINDS = ('identity', 'selfie')
REQUIRED_CHECKS = ('identity_matches', 'selfie_matches', 'documents_valid')


def _key():
    secret = current_app.config.get('MERCHANT_EVIDENCE_KEY')
    if not secret or len(str(secret)) < 32:
        raise ValueError('El almacenamiento privado de expedientes no está configurado')
    return str(secret).encode()


def _mac(value):
    return hmac.new(_key(), value.encode(), hashlib.sha256).hexdigest()


def _cipher():
    return Fernet(base64.urlsafe_b64encode(hashlib.sha256(_key()).digest()))


def _json(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(',', ':'))


def contract():
    path = current_app.config.get('MERCHANT_CONTRACT_FILE')
    version = current_app.config.get('MERCHANT_CONTRACT_VERSION')
    if not path or not version:
        raise ValueError('El contrato definitivo todavía no está publicado')
    text = Path(path).read_text(encoding='utf-8')
    if not text.strip() or len(text) > 100000 or re.search(r'\[[^\]]*\]', text):
        raise ValueError('El contrato contiene campos pendientes de diligenciar')
    return {'version': version, 'text': text,
            'sha256': hashlib.sha256(text.encode()).hexdigest()}


def _document(upload, kind):
    raw = upload.read(3 * 1024 * 1024 + 1)
    if not raw or len(raw) > 3 * 1024 * 1024:
        raise ValueError('Cada documento debe tener entre 1 byte y 3 MB')
    if kind != 'selfie' and raw.startswith(b'%PDF-'):
        mime = 'application/pdf'
    else:
        try:
            with Image.open(io.BytesIO(raw)) as image:
                if image.format not in ('JPEG', 'PNG') or image.width * image.height > 20000000:
                    raise ValueError('Imagen no admitida')
                mime = Image.MIME[image.format]
                image.verify()
        except (UnidentifiedImageError, OSError, Image.DecompressionBombError) as exc:
            raise ValueError('Usa PDF, JPEG o PNG; la selfie debe ser una imagen') from exc
    return {'kind': kind, 'mime': mime, 'sha256': hashlib.sha256(raw).hexdigest(),
            'ciphertext': _cipher().encrypt(raw)}


def create(owner, fields, uploads):
    if owner.role != 'owner' or owner.restaurant is None:
        raise ValueError('Se requiere una cuenta propietaria de comercio')
    if not set(REQUIRED_KINDS) <= set(uploads) <= set(KINDS):
        raise ValueError('Adjunta identidad y selfie')
    name = str(fields.get('legal_name', '')).strip()
    document_id = str(fields.get('document_id', '')).strip()
    device = str(fields.get('device', '')).strip()
    if not (2 <= len(name) <= 120 and 3 <= len(document_id) <= 40 and 1 <= len(device) <= 500):
        raise ValueError('Nombre legal, identificación y dispositivo son obligatorios')
    store = db.session.query(Restaurant).filter_by(id=owner.restaurant_id).populate_existing().with_for_update().one()
    if store.marketplace_enabled or MerchantDossier.query.filter(
        MerchantDossier.restaurant_id == store.id,
        MerchantDossier.status.in_(('draft', 'pending')),
    ).first():
        raise ValueError('El comercio ya está activo o tiene un expediente en trámite')
    documents = [_document(uploads[kind], kind) for kind in KINDS if kind in uploads]
    agreement = contract()
    now = datetime.now(timezone.utc)
    row = MerchantDossier(owner_id=owner.id, restaurant_id=owner.restaurant.id,
                          created_at=now, status='draft',
                          snapshot=_json({'legal_name': name, 'document_id': document_id,
                                          'email': owner.email, 'device': device,
                                          'contract': agreement, 'created_at': now.isoformat(),
                                          'documents': [{k: d[k] for k in ('kind', 'mime', 'sha256')}
                                                        for d in documents]}))
    row.documents = [MerchantDossierDocument(**d) for d in documents]
    db.session.add(row)
    db.session.commit()
    return row


def owner_dossier(owner, dossier_id, lock=False):
    query = MerchantDossier.query.filter_by(id=dossier_id, owner_id=owner.id,
                                           restaurant_id=owner.restaurant_id)
    return query.with_for_update().first() if lock else query.first()


def send_code(owner, dossier_id):
    row = owner_dossier(owner, dossier_id, lock=True)
    if row is None or row.status != 'draft':
        raise ValueError('Expediente borrador no encontrado')
    now = datetime.now(timezone.utc)
    if row.otp_expires_at and row.otp_expires_at > now + timedelta(minutes=9):
        raise ValueError('Espera un minuto antes de solicitar otro código')
    code = f'{secrets.randbelow(1000000):06d}'
    snapshot = json.loads(row.snapshot)
    row.otp_hash = _mac(f'{row.id}:{snapshot["email"]}:{code}')
    row.otp_expires_at = now + timedelta(minutes=10)
    row.otp_attempts = 0
    if not send_email(snapshot['email'], 'Aceptación de tu acuerdo Velzia',
                      f'<p>Tu código es <strong>{code}</strong>. Vence en 10 minutos.</p>',
                      f'Tu código de aceptación es {code}. Vence en 10 minutos.'):
        db.session.rollback()
        raise ValueError('No pudimos enviar el código de aceptación')
    db.session.commit()


def accept(owner, dossier_id, code, contract_hash):
    db.session.query(Restaurant).filter_by(id=owner.restaurant_id).populate_existing().with_for_update().first()
    row = owner_dossier(owner, dossier_id, lock=True)
    now = datetime.now(timezone.utc)
    if row is None or row.status != 'draft':
        raise ValueError('Expediente borrador no encontrado')
    snapshot = json.loads(row.snapshot)
    if contract_hash != snapshot['contract']['sha256']:
        raise ValueError('Debes aceptar el texto exacto de tu expediente')
    if not row.otp_hash or not row.otp_expires_at or row.otp_expires_at <= now or row.otp_attempts >= 5:
        raise ValueError('Solicita un código de aceptación válido')
    row.otp_attempts += 1
    if not hmac.compare_digest(row.otp_hash, _mac(f'{row.id}:{snapshot["email"]}:{code}')):
        db.session.commit()
        raise ValueError('Código incorrecto')
    store = db.session.query(Restaurant).filter_by(id=row.restaurant_id).populate_existing().with_for_update().one()
    return _finish_acceptance(row, store, now)


def accept_authenticated(owner, dossier_id, contract_hash, *, session_id, device):
    store = db.session.query(Restaurant).filter_by(id=owner.restaurant_id).populate_existing().with_for_update().first()
    row = owner_dossier(owner, dossier_id, lock=True)
    if row is None or owner.role != 'owner' or not owner.is_active:
        raise ValueError('Expediente propio no encontrado')
    snapshot = json.loads(row.snapshot)
    if contract_hash != snapshot['contract']['sha256']:
        raise ValueError('Debes aceptar el texto exacto de tu expediente')
    if row.accepted_at:
        if snapshot.get('acceptance', {}).get('method') != 'authenticated_session':
            raise ValueError('Este expediente ya fue aceptado mediante otro procedimiento')
        verify(row)
        return row
    if row.status != 'draft' or not isinstance(session_id, str) or not session_id:
        raise ValueError('Se requiere un borrador y una sesión autenticada')
    now = datetime.now(timezone.utc)
    snapshot['acceptance'] = {
        'method': 'authenticated_session', 'actor_user_id': owner.id,
        'accepted_at': now.isoformat(), 'device': str(device or snapshot['device'])[:500],
        'session_fingerprint': hashlib.sha256(session_id.encode()).hexdigest(),
    }
    return _finish_acceptance(row, store, now, snapshot)


def _finish_acceptance(row, store, now, snapshot=None):
    existing = MerchantDossier.query.filter(
        MerchantDossier.restaurant_id == row.restaurant_id,
        MerchantDossier.status.in_(('pending', 'approved')),
    ).first()
    if existing:
        raise ValueError('Ya existe un expediente aceptado para este comercio')
    if snapshot is not None:
        row.snapshot = _json(snapshot)
    row.accepted_at = now
    row.seal = _mac(row.snapshot + now.isoformat())
    row.status = 'pending'
    row.otp_hash = None
    store.marketplace_enabled = False
    store.marketplace_status = 'pending'
    db.session.commit()
    return row


def verify(row):
    if not row.accepted_at or not row.seal:
        raise ValueError('El expediente no tiene aceptación registrada')
    expected = _mac(row.snapshot + row.accepted_at.isoformat())
    if not hmac.compare_digest(expected, row.seal):
        raise ValueError('La integridad del expediente no coincide')
    manifest = {d['kind']: d for d in json.loads(row.snapshot)['documents']}
    if not set(REQUIRED_KINDS) <= set(manifest) <= set(KINDS) or len(row.documents) != len(manifest):
        raise ValueError('El expediente no tiene todos los documentos')
    for doc in row.documents:
        raw = _cipher().decrypt(doc.ciphertext)
        digest = hashlib.sha256(raw).hexdigest()
        if digest != doc.sha256 or digest != manifest[doc.kind]['sha256']:
            raise ValueError('La integridad del documento no coincide')


def review(operator, dossier_id, checks, reason):
    if operator.role != 'operator':
        raise ValueError('Se requiere rol operador')
    row = db.session.query(MerchantDossier).filter_by(id=dossier_id).first()
    if row is None:
        raise ValueError('Expediente no encontrado')
    store = db.session.query(Restaurant).filter_by(id=row.restaurant_id).with_for_update().one()
    row = db.session.query(MerchantDossier).filter_by(id=dossier_id).populate_existing().with_for_update().one()
    if row.status != 'pending':
        raise ValueError('El expediente no está pendiente')
    from app.models.merchant_exception import MerchantException
    if MerchantException.query.filter_by(dossier_id=row.id, status='open').first():
        raise ValueError('Resuelve este caso desde la cola de excepciones')
    verify(row)
    if not isinstance(checks, dict) or set(checks) not in (set(REQUIRED_CHECKS), set(CHECKS)) or any(type(v) is not bool for v in checks.values()):
        raise ValueError('Registra el resultado de cada comprobación manual')
    return finish_review(operator, row, store, checks, reason, approved=all(checks.values()))


def finish_review(operator, row, store, checks, reason, *, approved, commit=True):
    """Persistencia común; el llamador valida y bloquea el expediente antes."""
    from app.models import BusinessHour, RestaurantMarketplaceCategory
    if approved and (
        not store.address or store.location is None
        or not BusinessHour.query.filter_by(restaurant_id=store.id).first()
        or not RestaurantMarketplaceCategory.query.filter_by(restaurant_id=store.id).first()
    ):
        raise ValueError('Completa dirección, ubicación, categorías y horarios antes de activar')
    if not isinstance(reason, str) or not reason.strip() or len(reason) > 2000:
        raise ValueError('Registra un motivo de hasta 2000 caracteres')
    row.checks = _json(checks)
    row.reason = reason.strip()
    row.reviewed_by = operator.id
    row.reviewed_at = datetime.now(timezone.utc)
    row.status = 'approved' if approved else 'observed'
    store.marketplace_enabled = row.status == 'approved'
    store.marketplace_status = 'approved' if store.marketplace_enabled else 'rejected'
    store.marketplace_status_reason = row.reason
    if commit:
        db.session.commit()
    return row


def document_bytes(row, kind):
    doc = next((d for d in row.documents if d.kind == kind), None)
    if doc is None:
        raise ValueError('Documento no encontrado')
    return _cipher().decrypt(doc.ciphertext), doc.mime
