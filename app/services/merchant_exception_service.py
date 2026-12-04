"""Cola humana: solo resultados excepcionales correlacionados con evidencia aceptada.

No llama al proveedor ni interpreta pendientes como excepciones. El registro es
interno: debe invocarlo el orquestador con resultados auténticos ya correlacionados.
"""
import json
from datetime import datetime, timezone

from flask import current_app

from app.models import Restaurant, User, db
from app.models.merchant_dossier import MerchantDossier
from app.models.merchant_exception import MerchantException
from app.services import merchant_dossier_service as dossiers
from app.services.merchant_profile_service import profile

ISSUES = {
    'identity_mismatch': ('Datos no coinciden', 'Confirmar quién representa al comercio y contrastar la identidad declarada.'),
    'possible_duplicate': ('Posible cuenta duplicada', 'Aclarar si las cuentas pertenecen al mismo responsable o existe una suplantación.'),
    'repeated_inconclusive': ('Verificación inconclusa', 'Resolver la comprobación que siguió sin concluir después de agotar los reintentos válidos.'),
    'appeal': ('Revisión solicitada', 'Contrastar el resultado previo con la explicación y la evidencia aportada por el comercio.'),
}
CHECK_LABELS = {
    'identity_matches': 'Identidad y datos', 'selfie_matches': 'Selfie e identidad', 'documents_valid': 'Documentos',
}


def record_exception(dossier_id, *, issue_code, finding, checks, source, source_reference,
                     account_id, retries_exhausted=False):
    """Sin endpoint público de alta de alertas; una carga de archivos no llama aquí."""
    if issue_code not in ISSUES:
        raise ValueError('Este resultado debe resolverse automáticamente, no en la cola de excepciones')
    if source not in ('truora', 'appeal', 'synthetic') or (source == 'synthetic' and not current_app.testing):
        raise ValueError('Fuente de verificación no autorizada')
    if (issue_code == 'appeal') != (source == 'appeal') and source != 'synthetic':
        raise ValueError('Una apelación requiere su propia fuente verificada')
    if not isinstance(finding, str) or not 1 <= len(finding.strip()) <= 2000:
        raise ValueError('Se requiere el hallazgo concreto del sistema')
    if not isinstance(source_reference, str) or not 1 <= len(source_reference) <= 160:
        raise ValueError('Se requiere una referencia verificable del resultado')
    if (not isinstance(checks, dict) or set(checks) != set(dossiers.REQUIRED_CHECKS)
            or any(value not in ('passed', 'attention') for value in checks.values())):
        raise ValueError('No se envían pendientes, caídas del proveedor ni capturas por repetir al operador')
    if issue_code == 'identity_mismatch' and checks['identity_matches'] != 'attention':
        raise ValueError('La alerta debe coincidir con la comprobación pendiente')
    if issue_code == 'repeated_inconclusive' and (retries_exhausted is not True or 'attention' not in checks.values()):
        raise ValueError('Primero deben agotarse los reintentos válidos')
    row = db.session.get(MerchantDossier, dossier_id)
    if row is None:
        raise ValueError('Expediente no encontrado')
    store = Restaurant.query.filter_by(id=row.restaurant_id).with_for_update().one()
    row = MerchantDossier.query.filter_by(id=dossier_id).populate_existing().with_for_update().one()
    if account_id != f'merchant-{row.restaurant_id}-dossier-{row.id}':
        raise ValueError('El resultado no corresponde al expediente')
    dossiers.verify(row)
    existing = MerchantException.query.filter_by(source=source, source_reference=source_reference).first()
    encoded = dossiers._json(checks)
    if existing:
        if (existing.dossier_id, existing.issue_code, existing.finding, existing.checks, existing.dossier_seal) != (
                row.id, issue_code, finding.strip(), encoded, row.seal):
            raise ValueError('La referencia ya tiene otro resultado registrado')
        return existing
    if MerchantException.query.filter_by(dossier_id=row.id, status='open').first():
        raise ValueError('El expediente ya tiene una excepción abierta')
    appeal = issue_code == 'appeal' and row.status == 'observed'
    if row.status != 'pending' and not appeal:
        raise ValueError('El expediente no admite una excepción nueva')
    if appeal:
        competing = MerchantDossier.query.filter(MerchantDossier.restaurant_id == row.restaurant_id,
            MerchantDossier.id != row.id, MerchantDossier.status.in_(('draft', 'pending', 'approved'))).first()
        if competing:
            raise ValueError('El comercio ya tiene otro trámite en curso')
        row.status = 'pending'
        store.marketplace_enabled = False
        store.marketplace_status = 'pending'
    case = MerchantException(dossier_id=row.id, issue_code=issue_code, finding=finding.strip(), checks=encoded,
                             source=source, source_reference=source_reference, dossier_seal=row.seal,
                             created_at=datetime.now(timezone.utc), status='open')
    db.session.add(case)
    db.session.commit()
    return case


def summary(case, row=None):
    row = row or db.session.get(MerchantDossier, case.dossier_id)
    title, to_resolve = ISSUES[case.issue_code]
    return {
        'id': case.id, 'dossier_id': case.dossier_id, 'restaurant_id': row.restaurant_id,
        'title': title, 'issue_code': case.issue_code, 'finding': case.finding, 'to_resolve': to_resolve,
        'checks': json.loads(case.checks), 'check_labels': CHECK_LABELS,
        'source': case.source, 'source_reference': case.source_reference, 'created_at': case.created_at.isoformat(),
        'status': case.status, 'decision': case.decision, 'reason': case.reason,
        'resolved_at': case.resolved_at.isoformat() if case.resolved_at else None,
        'profile': profile(db.session.get(User, row.owner_id)),
        'dossier': {'id': row.id, 'evidence': json.loads(row.snapshot),
                    'accepted_at': row.accepted_at.isoformat(), 'status': row.status},
    }


def list_open():
    rows = db.session.query(MerchantException, MerchantDossier).join(
        MerchantDossier, MerchantDossier.id == MerchantException.dossier_id).filter(
            MerchantException.status == 'open', MerchantDossier.status == 'pending').order_by(
                MerchantException.created_at, MerchantException.id).limit(100).all()
    result = []
    for case, row in rows:
        dossiers.verify(row)
        if case.dossier_seal != row.seal:
            raise ValueError('La excepción no coincide con la evidencia aceptada')
        result.append(summary(case, row))
    return result


def resolve(operator, case_id, body):
    if operator.role != 'operator' or not operator.is_active:
        raise ValueError('Se requiere un operador activo')
    if not isinstance(body, dict) or body.get('decision') not in ('approve', 'reject'):
        raise ValueError('Selecciona Aprobar o Rechazar')
    case = db.session.get(MerchantException, case_id)
    if case is None:
        raise ValueError('Excepción no encontrada')
    row = db.session.get(MerchantDossier, case.dossier_id)
    store = Restaurant.query.filter_by(id=row.restaurant_id).populate_existing().with_for_update().one()
    row = MerchantDossier.query.filter_by(id=row.id).populate_existing().with_for_update().one()
    case = MerchantException.query.filter_by(id=case_id).populate_existing().with_for_update().one()
    if case.status != 'open' or row.status != 'pending' or case.dossier_seal != row.seal:
        raise ValueError('La excepción ya fue resuelta o cambió; consulta el estado actualizado')
    dossiers.verify(row)
    confirmations = body.get('confirmations', {})
    if (not isinstance(confirmations, dict) or not set(confirmations) <= {'exception_resolved', *dossiers.REQUIRED_CHECKS}
            or any(type(value) is not bool for value in confirmations.values())):
        raise ValueError('Confirmaciones no válidas')
    checks = json.loads(case.checks)
    required = {'exception_resolved', *(key for key, value in checks.items() if value == 'attention')}
    approved = body['decision'] == 'approve'
    if approved and any(confirmations.get(key) is not True for key in required):
        raise ValueError('Resuelve y confirma las comprobaciones pendientes antes de aprobar')
    effective = {key: value == 'passed' or confirmations.get(key) is True for key, value in checks.items()}
    dossiers.finish_review(operator, row, store, effective, body.get('reason'), approved=approved, commit=False)
    case.status = 'resolved'
    case.decision = body['decision']
    case.reason = row.reason
    case.resolved_by = operator.id
    case.resolved_at = row.reviewed_at
    case.confirmations = dossiers._json(confirmations)
    db.session.commit()
    return summary(case, row)
