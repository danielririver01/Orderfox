"""Verifica el resultado del E2E: orden, preferencia, pago y notificaciones.

Uso: .\\.venv\\Scripts\\python.exe scripts/marketplace/verify_mp_e2e_state.py [order_id]
"""
import json
import sys

from app import create_app
from app.models import db
from app.models.marketplace_payment import LedgerEntry, MarketplacePayment, PaymentEvent

ORDER_ID = int(sys.argv[1]) if len(sys.argv) > 1 else 24


def main():
    app = create_app()
    with app.app_context():
        order = db.session.execute(
            db.text("SELECT id, status, total, restaurant_id FROM orders WHERE id = :id"),
            {"id": ORDER_ID},
        ).mappings().first()
        print("order", dict(order) if order else None)

        attempts = db.session.execute(
            db.text(
                "SELECT id, status, preference_id, checkout_url, created_at "
                "FROM mp_preference_attempts WHERE order_id = :id ORDER BY id DESC"
            ),
            {"id": ORDER_ID},
        ).mappings().all()
        for row in attempts:
            print("attempt", dict(row))

        payments = MarketplacePayment.query.filter_by(order_id=ORDER_ID).all()
        for payment in payments:
            print(
                "payment",
                {
                    "id": payment.id,
                    "provider_payment_id": payment.provider_payment_id,
                    "status": payment.status,
                    "amount": payment.amount,
                    "approved_at": payment.approved_at,
                },
            )

        events = PaymentEvent.query.filter_by(order_id=ORDER_ID).order_by(PaymentEvent.id).all()
        for event in events:
            print(
                "event",
                {
                    "id": event.id,
                    "provider_event_id": event.provider_event_id,
                    "outcome": event.outcome,
                },
            )

        ledgers = LedgerEntry.query.filter_by(order_id=ORDER_ID).all()
        for entry in ledgers:
            print("ledger", {"id": entry.id, "actor": entry.actor, "kind": entry.kind, "amount": entry.amount})

        print(
            "summary",
            json.dumps(
                {
                    "order_status": order["status"] if order else None,
                    "payments": len(payments),
                    "events": len(events),
                    "ledger_entries": len(ledgers),
                }
            ),
        )


if __name__ == "__main__":
    main()
