"""Casos de ayuda de clientes del marketplace."""

from app.models import AwareDateTime, db


class SupportRequest(db.Model):
    __tablename__ = 'support_requests'
    __table_args__ = (
        db.UniqueConstraint('original_order_id', 'customer_id', 'idempotency_key',
                            name='uq_support_requests_order_customer_key'),
    )

    id = db.Column(db.Integer, primary_key=True)
    order_id = db.Column(db.Integer, db.ForeignKey('orders.id', ondelete='SET NULL'), index=True)
    original_order_id = db.Column(db.Integer, nullable=False)
    customer_id = db.Column(db.Integer, db.ForeignKey('customers.id'), nullable=False)
    idempotency_key = db.Column(db.String(64), nullable=False)
    reason = db.Column(db.String(120), nullable=False)
    description = db.Column(db.Text, nullable=False)
    status = db.Column(db.String(20), nullable=False, server_default='open')
    evidence = db.Column(db.JSON, nullable=False)
    created_at = db.Column(AwareDateTime, nullable=False, server_default=db.func.now())
