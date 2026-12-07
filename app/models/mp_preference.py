"""Claim durable previo al POST de preferencias, sin credenciales en payload."""

from sqlalchemy import text

from app.models import db
from app.models.core import AwareDateTime


class MPPreferenceAttempt(db.Model):
    __tablename__ = "mp_preference_attempts"
    id = db.Column(db.String(32), primary_key=True)
    order_id = db.Column(db.Integer, db.ForeignKey("orders.id"), nullable=False)
    customer_id = db.Column(db.Integer, db.ForeignKey("customers.id"), nullable=False)
    binding_id = db.Column(
        db.String(32), db.ForeignKey("mp_payment_bindings.id"), nullable=False
    )
    key_hash = db.Column(db.String(64), nullable=False)
    request_payload = db.Column(db.JSON, nullable=False)
    request_sha256 = db.Column(db.String(64), nullable=False)
    status = db.Column(db.String(20), nullable=False)
    provider_preference_id = db.Column(db.String(100), unique=True)
    checkout_url = db.Column(db.String(2048))
    created_at = db.Column(AwareDateTime(), nullable=False)
    expires_at = db.Column(AwareDateTime(), nullable=False)
    finished_at = db.Column(AwareDateTime())
    __table_args__ = (
        db.UniqueConstraint(
            "customer_id", "key_hash", name="uq_mp_preference_customer_key"
        ),
        db.CheckConstraint(
            "status IN ('processing','ready','failed','uncertain','blocked')",
            name="ck_mp_preference_status",
        ),
        db.CheckConstraint(
            "(status='processing' AND finished_at IS NULL) OR "
            "(status<>'processing' AND finished_at IS NOT NULL)",
            name="ck_mp_preference_finished",
        ),
        db.CheckConstraint(
            "status<>'ready' OR (provider_preference_id IS NOT NULL AND checkout_url IS NOT NULL)",
            name="ck_mp_preference_ready",
        ),
        db.Index(
            "uq_mp_preference_active_order",
            "order_id",
            unique=True,
            postgresql_where=text(
                "status IN ('processing','ready','uncertain','blocked')"
            ),
            sqlite_where=text("status IN ('processing','ready','uncertain','blocked')"),
        ),
    )
