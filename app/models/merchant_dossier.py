"""Expedientes digitales privados de comercios (VLZ-80, piloto manual)."""
from app.models import db
from app.models.core import AwareDateTime


class MerchantDossier(db.Model):
    __tablename__ = 'merchant_dossiers'
    id = db.Column(db.Integer, primary_key=True)
    owner_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    restaurant_id = db.Column(db.Integer, db.ForeignKey('restaurants.id'), nullable=False, index=True)
    status = db.Column(db.String(20), nullable=False, default='draft')
    # Inmutable tras aceptación: datos declarados, contrato, dispositivo y hashes.
    snapshot = db.Column(db.Text, nullable=False)
    seal = db.Column(db.String(64), nullable=True)
    created_at = db.Column(AwareDateTime(), nullable=False)
    accepted_at = db.Column(AwareDateTime(), nullable=True)
    otp_hash = db.Column(db.String(64), nullable=True)
    otp_expires_at = db.Column(AwareDateTime(), nullable=True)
    otp_attempts = db.Column(db.Integer, nullable=False, default=0)
    reviewed_by = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=True)
    reviewed_at = db.Column(AwareDateTime(), nullable=True)
    checks = db.Column(db.Text, nullable=True)
    reason = db.Column(db.Text, nullable=True)
    documents = db.relationship('MerchantDossierDocument', lazy='select', cascade='all, delete-orphan')
    __table_args__ = (
        db.CheckConstraint("status IN ('draft','pending','approved','observed')",
                           name='ck_merchant_dossier_status'),
    )


class MerchantDossierDocument(db.Model):
    __tablename__ = 'merchant_dossier_documents'
    id = db.Column(db.Integer, primary_key=True)
    dossier_id = db.Column(db.Integer, db.ForeignKey('merchant_dossiers.id'), nullable=False, index=True)
    kind = db.Column(db.String(20), nullable=False)
    mime = db.Column(db.String(30), nullable=False)
    sha256 = db.Column(db.String(64), nullable=False)
    ciphertext = db.Column(db.LargeBinary, nullable=False)
    __table_args__ = (
        db.UniqueConstraint('dossier_id', 'kind', name='uq_dossier_document_kind'),
    )
