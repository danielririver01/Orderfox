"""Excepciones de verificación y resolución auditada, separadas de la evidencia."""
from sqlalchemy import text

from app.models import db
from app.models.core import AwareDateTime


class MerchantException(db.Model):
    __tablename__ = 'merchant_exceptions'
    id = db.Column(db.Integer, primary_key=True)
    dossier_id = db.Column(db.Integer, db.ForeignKey('merchant_dossiers.id'), nullable=False, index=True)
    issue_code = db.Column(db.String(40), nullable=False)
    finding = db.Column(db.Text, nullable=False)
    checks = db.Column(db.Text, nullable=False)
    source = db.Column(db.String(20), nullable=False)
    source_reference = db.Column(db.String(160), nullable=False)
    dossier_seal = db.Column(db.String(64), nullable=False)
    created_at = db.Column(AwareDateTime(), nullable=False)
    status = db.Column(db.String(20), nullable=False, default='open')
    decision = db.Column(db.String(20))
    reason = db.Column(db.Text)
    resolved_by = db.Column(db.Integer, db.ForeignKey('users.id'))
    resolved_at = db.Column(AwareDateTime())
    confirmations = db.Column(db.Text)
    __table_args__ = (
        db.UniqueConstraint('source', 'source_reference', name='uq_merchant_exception_source'),
        db.Index('uq_merchant_exception_open', 'dossier_id', unique=True,
                 postgresql_where=text("status = 'open'"), sqlite_where=text("status = 'open'")),
        db.CheckConstraint("status IN ('open','resolved')", name='ck_merchant_exception_status'),
        db.CheckConstraint("(status = 'open' AND decision IS NULL AND resolved_by IS NULL AND resolved_at IS NULL) OR "
                           "(status = 'resolved' AND decision IN ('approve','reject') AND resolved_by IS NOT NULL "
                           "AND resolved_at IS NOT NULL AND reason IS NOT NULL)", name='ck_merchant_exception_resolution'),
    )
