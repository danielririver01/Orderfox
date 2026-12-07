"""Referencia de checkout que fija pedido y credencial antes de salir a MP."""

from app.models import db
from app.models.core import AwareDateTime


class MPPaymentBinding(db.Model):
    __tablename__ = "mp_payment_bindings"
    id = db.Column(db.String(32), primary_key=True)
    order_id = db.Column(db.Integer, db.ForeignKey("orders.id"), nullable=False)
    restaurant_id = db.Column(
        db.Integer, db.ForeignKey("restaurants.id"), nullable=False
    )
    customer_id = db.Column(db.Integer, db.ForeignKey("customers.id"), nullable=False)
    credential_id = db.Column(
        db.String(32), db.ForeignKey("mp_credentials.id"), nullable=False
    )
    created_at = db.Column(AwareDateTime(), nullable=False)
    __table_args__ = (
        db.UniqueConstraint(
            "order_id", "credential_id", name="uq_mp_binding_order_credential"
        ),
    )
