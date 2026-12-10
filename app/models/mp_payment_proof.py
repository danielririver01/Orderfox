"""Prueba mínima del origen oficial de un pago; sin información del pagador."""

from app.models import db
from app.models.core import AwareDateTime


class MPPaymentPreferenceProof(db.Model):
    __tablename__ = "mp_payment_preference_proofs"
    payment_id = db.Column(db.Integer, db.ForeignKey("payments.id"), primary_key=True)
    binding_id = db.Column(
        db.String(32), db.ForeignKey("mp_payment_bindings.id"), nullable=False
    )
    attempt_id = db.Column(
        db.String(32), db.ForeignKey("mp_preference_attempts.id"), nullable=False
    )
    provider_preference_id = db.Column(db.String(100), nullable=False)
    provider_merchant_order_id = db.Column(db.String(80), nullable=False)
    request_sha256 = db.Column(db.String(64), nullable=False)
    source_sha256 = db.Column(db.String(64), nullable=False)
    created_at = db.Column(AwareDateTime(), nullable=False)
