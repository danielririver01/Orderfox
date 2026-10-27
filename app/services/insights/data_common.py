"""
data_common.py — Utilidades base de la capa de datos de Copilot VZ.

Parte de data_service.py (Fase 3: monolito dividido por dominio, sin
cambio de comportamiento; data_service.py re-exporta todo). Aquí viven
los helpers que comparten los demás módulos de datos.
"""

from datetime import datetime, timezone

from sqlalchemy import func

from app import db
from app.models import Order


def _today_utc():
    return datetime.now(timezone.utc).date()


def _range_summary(restaurant_id, start, end):
    """Suma total, nº pedidos y ticket promedio en [start, end] (UTC)."""
    rows = db.session.query(
        func.coalesce(func.sum(Order.total), 0),
        func.count(Order.id),
    ).filter(
        Order.restaurant_id == restaurant_id,
        Order.status != 'cancelled',
        func.date(Order.created_at) >= start,
        func.date(Order.created_at) <= end,
    ).first()
    total = int(rows[0] or 0)
    orders = int(rows[1] or 0)
    avg = round(total / orders) if orders else 0
    return {'total': total, 'orders': orders, 'avg_ticket': avg}
