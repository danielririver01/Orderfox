"""Dinero informativo de Mercado Pago: sin custodia, tarjetas ni saldos internos."""

from sqlalchemy import text

from app.models import db
from app.models.core import AwareDateTime


class MarketplacePayment(db.Model):
    __tablename__ = "payments"
    id = db.Column(db.Integer, primary_key=True)
    order_id = db.Column(
        db.Integer, db.ForeignKey("orders.id"), nullable=False, index=True
    )
    restaurant_id = db.Column(
        db.Integer, db.ForeignKey("restaurants.id"), nullable=False
    )
    credential_id = db.Column(
        db.String(32), db.ForeignKey("mp_credentials.id"), nullable=False
    )
    provider = db.Column(db.String(20), nullable=False, default="mercadopago")
    provider_payment_id = db.Column(db.String(80), nullable=False)
    provider_preference_id = db.Column(db.String(100))
    status = db.Column(db.String(30), nullable=False)
    currency = db.Column(db.String(3), nullable=False, default="COP")
    amount = db.Column(db.Integer, nullable=False)
    marketplace_fee = db.Column(db.Integer, nullable=False)
    commission_amount = db.Column(db.Integer, nullable=False)
    delivery_amount = db.Column(db.Integer, nullable=False)
    provider_updated_at = db.Column(AwareDateTime(), nullable=False)
    created_at = db.Column(AwareDateTime(), nullable=False)
    approved_at = db.Column(AwareDateTime())
    __table_args__ = (
        db.UniqueConstraint(
            "provider", "provider_payment_id", name="uq_payment_provider_id"
        ),
        db.CheckConstraint(
            "provider='mercadopago' AND currency='COP' AND amount>0 AND "
            "commission_amount>0 AND delivery_amount>=0 AND "
            "marketplace_fee=commission_amount+delivery_amount AND marketplace_fee<amount",
            name="ck_payment_amounts",
        ),
        db.CheckConstraint(
            "status IN ('pending','in_process','authorized','approved','rejected',"
            "'cancelled','refunded','charged_back','in_mediation')",
            name="ck_payment_status",
        ),
        # Una aprobación conserva su lugar aunque después se reembolse.
        db.Index(
            "uq_payment_order_approval",
            "order_id",
            unique=True,
            postgresql_where=text("approved_at IS NOT NULL"),
            sqlite_where=text("approved_at IS NOT NULL"),
        ),
    )


class PaymentEvent(db.Model):
    __tablename__ = "payment_events"
    id = db.Column(db.Integer, primary_key=True)
    order_id = db.Column(
        db.Integer, db.ForeignKey("orders.id"), nullable=False, index=True
    )
    payment_id = db.Column(db.Integer, db.ForeignKey("payments.id"), nullable=False)
    provider = db.Column(db.String(20), nullable=False)
    provider_event_id = db.Column(db.String(100), nullable=False)
    payload = db.Column(db.JSON, nullable=False)
    payload_sha256 = db.Column(db.String(64), nullable=False)
    outcome = db.Column(db.String(20), nullable=False)
    created_at = db.Column(AwareDateTime(), nullable=False)
    __table_args__ = (
        db.UniqueConstraint(
            "provider", "provider_event_id", name="uq_payment_event_provider"
        ),
    )


class LedgerEntry(db.Model):
    __tablename__ = "ledger_entries"
    id = db.Column(db.Integer, primary_key=True)
    order_id = db.Column(
        db.Integer, db.ForeignKey("orders.id"), nullable=False, index=True
    )
    payment_id = db.Column(db.Integer, db.ForeignKey("payments.id"), nullable=False)
    event_id = db.Column(db.Integer, db.ForeignKey("payment_events.id"), nullable=False)
    actor = db.Column(db.String(20), nullable=False)
    actor_id = db.Column(db.Integer)
    kind = db.Column(db.String(30), nullable=False)
    amount = db.Column(db.Integer, nullable=False)
    reversal_of = db.Column(db.Integer, db.ForeignKey("ledger_entries.id"), unique=True)
    note = db.Column(db.String(250), nullable=False)
    created_at = db.Column(AwareDateTime(), nullable=False)
    __table_args__ = (
        db.CheckConstraint(
            "actor IN ('merchant','platform','courier') AND amount<>0",
            name="ck_ledger_actor_amount",
        ),
        db.UniqueConstraint(
            "payment_id", "kind", "reversal_of", name="uq_ledger_payment_kind_reversal"
        ),
        db.Index(
            "uq_ledger_original_kind",
            "payment_id",
            "kind",
            unique=True,
            postgresql_where=text("reversal_of IS NULL"),
            sqlite_where=text("reversal_of IS NULL"),
        ),
    )
