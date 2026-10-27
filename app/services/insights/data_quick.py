"""
data_quick.py — Consultas rápidas (Nivel 1) de Copilot VZ.

Respuestas deterministas y gratis, sin LLM: PostgreSQL/Flask calculan y
responden directo. Desde la fusión Copilot, las preguntas de DINERO se
responden con las MISMAS cifras de la pantalla de Caja
(CashRegisterService, base paid_at), no con pedidos creados: lo creado
pero no cobrado aún no es venta (se reporta como pendiente por cobrar).
"""

from datetime import datetime, timedelta, timezone

from sqlalchemy import func

from app import db
from app.models import Order, OrderItem
from app.services.insights.data_common import _today_utc


def _cash_summary(restaurant_id, range_key, methods=None):
    """Resumen cobrado {total, orders, avg_ticket} de un rango de Caja."""
    from app.services.cash_register_service import CashRegisterService
    start, end = CashRegisterService.resolve_range(range_key)
    s = CashRegisterService.get_summary(
        restaurant_id, start, end, method=methods)
    return {
        'total': s['total_sales'],
        'orders': s['total_orders'],
        'avg_ticket': s['avg_ticket'],
    }


def _pending_snapshot(restaurant_id):
    """(cantidad, total) de pedidos activos sin cobrar (radar de caja)."""
    from app.services.cash_register_service import CashRegisterService
    pending = CashRegisterService.get_pending(restaurant_id)
    return len(pending), sum(int(p.get('total') or 0) for p in pending)


def _methods_label(methods):
    """'Nequi' · 'Nequi y Efectivo' · 'Nequi, Efectivo y Tarjeta'."""
    from app.services.cash_register_service import METHOD_LABELS
    labels = [METHOD_LABELS.get(m, m) for m in methods]
    if len(labels) <= 1:
        return labels[0] if labels else ''
    if len(labels) == 2:
        return f'{labels[0]} y {labels[1]}'
    return f"{', '.join(labels[:-1])} y {labels[-1]}"


def _fmt_cop(value):
    return f"${'{:,}'.format(value).replace(',', '.')}"


def sales_for_date(restaurant_id, days_ago=0, methods=None):
    range_key = {0: 'today', 1: 'yesterday'}.get(days_ago)
    if range_key is None:  # genérico: mismo día N días atrás (Bogotá)
        from app.services.cash_register_service import CashRegisterService
        day = (datetime.now(timezone(timedelta(hours=-5))).date()
               - timedelta(days=days_ago)).isoformat()
        c_start, c_end = CashRegisterService.resolve_range(
            'custom', from_date=day, to_date=day)
        raw = CashRegisterService.get_summary(
            restaurant_id, c_start, c_end, method=methods)
        s = {'total': raw['total_sales'], 'orders': raw['total_orders'],
             'avg_ticket': raw['avg_ticket']}
    else:
        s = _cash_summary(restaurant_id, range_key, methods=methods)
    label = 'hoy' if days_ago == 0 else ('ayer' if days_ago == 1 else f'hace {days_ago} días')
    avg_txt = f". Ticket promedio: {_fmt_cop(s['avg_ticket'])}" if s['orders'] else ''
    result = {
        'text': (
            f"{'Hoy' if days_ago == 0 else 'Ayer'} vendiste "
            f"{_fmt_cop(s['total'])} COP en {s['orders']} pedidos{avg_txt}."
        ),
        'summary': s,
        'label': label,
    }
    if days_ago == 0:
        # Lo creado pero no cobrado no suma como venta: se reporta aparte.
        count, pending_total = _pending_snapshot(restaurant_id)
        result['pending_count'] = count
        result['pending_total'] = pending_total
        if count:
            result['text'] += (
                f" Además tienes {count} pedido(s) por cobrar "
                f"por {_fmt_cop(pending_total)}."
            )
    return result


def top_products(restaurant_id, days=30, limit=5):
    since = _today_utc() - timedelta(days=days)
    rows = db.session.query(
        OrderItem.product_name,
        func.sum(OrderItem.quantity).label('qty'),
        func.sum(OrderItem.subtotal).label('rev'),
    ).join(Order, Order.id == OrderItem.order_id).filter(
        OrderItem.restaurant_id == restaurant_id,
        Order.status != 'cancelled',
        func.date(Order.created_at) >= since,
    ).group_by(OrderItem.product_name).order_by(func.sum(OrderItem.subtotal).desc()).limit(limit).all()
    items = [{'name': r.product_name, 'qty': int(r.qty), 'revenue': int(r.rev)} for r in rows]
    if not items:
        return {'text': 'Aún no tienes ventas registradas en este período.', 'items': []}
    top = items[0]
    text = 'Productos más vendidos (por ingresos):\n' + '\n'.join(
        f"{i+1}. {it['name']} — ${it['revenue']:,} COP ({it['qty']} ud.)" for i, it in enumerate(items)
    )
    return {'text': text, 'items': items}


def avg_ticket(restaurant_id, days=30, methods=None):
    s = _cash_summary(restaurant_id, 'last_30', methods=methods)
    return {
        'text': (
            f"Tu ticket promedio es ${s['avg_ticket']:,} COP "
            f"({s['orders']} pedidos en los últimos {days} días)."
        ),
        'summary': s,
    }


def new_customers(restaurant_id, days_ago=0):
    base = _today_utc() - timedelta(days=days_ago)
    count = db.session.query(func.count(func.distinct(Order.customer_phone))).filter(
        Order.restaurant_id == restaurant_id,
        func.date(Order.created_at) == base,
        Order.customer_phone.isnot(None),
    ).scalar() or 0
    label = 'hoy' if days_ago == 0 else ('ayer' if days_ago == 1 else f'hace {days_ago} días')
    return {'text': f"Tuviste {count} cliente(s) nuevo(s) {label}.", 'count': count}


def compare_months(restaurant_id, methods=None):
    from app.services.cash_register_service import CashRegisterService
    # Mes actual (desde el día 1, Bogotá) vs mes anterior completo.
    today_bog = datetime.now(timezone(timedelta(hours=-5))).date()
    first_this = today_bog.replace(day=1)
    c_start, c_end = CashRegisterService.resolve_range(
        'custom', from_date=first_this.isoformat(),
        to_date=today_bog.isoformat())
    p_start, p_end = CashRegisterService.resolve_range('last_month')
    cur_raw = CashRegisterService.get_summary(
        restaurant_id, c_start, c_end, method=methods)
    prev_raw = CashRegisterService.get_summary(
        restaurant_id, p_start, p_end, method=methods)
    cur = {'total': cur_raw['total_sales'], 'orders': cur_raw['total_orders'],
           'avg_ticket': cur_raw['avg_ticket']}
    prev = {'total': prev_raw['total_sales'],
            'orders': prev_raw['total_orders'],
            'avg_ticket': prev_raw['avg_ticket']}
    if prev['total'] > 0:
        pct = round(((cur['total'] - prev['total']) / prev['total']) * 100, 1)
        trend = f"{pct:+}%" 
        trend_txt = f" ({trend} vs mes anterior)"
    else:
        trend_txt = ' (mes anterior sin ventas)'
    text = (
        f"Este mes llevas ${cur['total']:,} COP en {cur['orders']} pedidos.\n"
        f"Mes anterior: ${prev['total']:,} COP en {prev['orders']} pedidos{trend_txt}."
    )
    return {'text': text, 'current': cur, 'previous': prev}


def sales_window(restaurant_id, days=7, methods=None):
    s = _cash_summary(
        restaurant_id, 'last_7' if days <= 7 else 'last_30', methods=methods)
    label = 'esta semana' if days <= 7 else f'los últimos {days} días'
    return {
        'text': f"Ventas de {label}: ${s['total']:,} COP en {s['orders']} pedidos.",
        'summary': s,
    }


MONEY_QUICK_INTENTS = {
    'sales_today', 'sales_yesterday', 'orders_today', 'avg_ticket',
    'compare_months', 'week_sales', 'month_sales',
}


def handle_quick(restaurant_id, intent, methods=None):
    # `methods`: filtro por método de pago detectado en el mensaje
    # ("solo nequi") — segmenta también la respuesta rápida, sin costo.
    if intent == 'sales_today':
        result = sales_for_date(restaurant_id, 0, methods=methods)
    elif intent == 'sales_yesterday':
        result = sales_for_date(restaurant_id, 1, methods=methods)
    elif intent == 'orders_today':
        s = _cash_summary(restaurant_id, 'today', methods=methods)
        count, pending_total = _pending_snapshot(restaurant_id)
        text = f"Tuviste {s['orders']} pedidos hoy."
        if count:
            text = (f"Hoy cobraste {s['orders']} pedidos y tienes "
                    f"{count} por cobrar.")
        result = {'text': text, 'summary': s,
                  'pending_count': count, 'pending_total': pending_total}
    elif intent == 'top_product':
        result = top_products(restaurant_id, 30, 5)
    elif intent == 'avg_ticket':
        result = avg_ticket(restaurant_id, 30, methods=methods)
    elif intent == 'new_customers':
        result = new_customers(restaurant_id, 0)
    elif intent == 'compare_months':
        result = compare_months(restaurant_id, methods=methods)
    elif intent == 'week_sales':
        result = sales_window(restaurant_id, 7, methods=methods)
    elif intent == 'month_sales':
        result = sales_window(restaurant_id, 30, methods=methods)
    else:
        # Fallback: resumen de hoy.
        result = sales_for_date(restaurant_id, 0, methods=methods)
    if methods and intent in MONEY_QUICK_INTENTS:
        result['filter'] = {
            'methods': list(methods), 'label': _methods_label(methods)}
    return result


def is_empty_quick_result(res):
    """Detecta si el resultado de una consulta rápida no tiene datos reales."""
    if not res:
        return False
    if res.get('pending_count'):
        # Hay pedidos por cobrar: no es un vacío, es plata en la puerta.
        return False
    if 'summary' in res:
        return res['summary'].get('orders', 0) == 0
    if 'items' in res:  # top_products
        return not res['items']
    return False
