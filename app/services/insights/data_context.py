"""
data_context.py — Contexto enriquecido para el análisis (Nivel 2).

Arma el dict de datos YA procesados que recibe el LLM (build_context):
serie diaria, totales, productos top, catálogo, benchmarks anónimos y el
bloque cash_today con la verdad de caja del día (base paid_at). Nunca se
envían filas crudas: se agrega todo en SQL.
"""

from datetime import timedelta

from sqlalchemy import extract, func

from app import db
from app.models import Order, OrderItem, Product
from app.services.insights.data_common import _range_summary, _today_utc
from app.services.insights.data_quick import top_products


DEPTH_DAYS = {'fast': 7, 'normal': 60, 'detailed': 90}


def _weekday_sales(restaurant_id, start):
    """
    Suma de ventas por día de la semana (0=lunes..6=domingo) desde `start`.
    PostgreSQL DOW: 0=dom..6=sab → mapeamos a 0=lun..6=dom con (dow+6)%7.
    """
    wk = db.session.query(
        extract('dow', Order.created_at).label('dow'),
        func.coalesce(func.sum(Order.total), 0).label('total'),
    ).filter(
        Order.restaurant_id == restaurant_id,
        Order.status != 'cancelled',
        func.date(Order.created_at) >= start,
    ).group_by(extract('dow', Order.created_at)).all()
    # PostgreSQL DOW: 0=dom..6=sab → 0=lun..6=dom
    weekday = {i: 0 for i in range(7)}
    for r in wk:
        idx = (int(r.dow) + 6) % 7
        weekday[idx] += int(r.total)
    return weekday


def build_context(restaurant_id, days=60, include_catalog=False, depth='normal'):
    """
    Devuelve un dict de datos YA procesados para enviar como contexto al LLM.
    Nunca enviamos filas crudas: PostgreSQL agrega, Flask organiza.

    Args:
        restaurant_id: ID del restaurante.
        days: ventana de días (default 60). Sobreescrita por depth si se provee.
        include_catalog: si True, incluye detalle de productos.
        depth: modo de análisis ('fast' | 'normal' | 'detailed').
            Ajusta la ventana de contexto automáticamente.
    """
    days = DEPTH_DAYS.get(depth, days)
    today = _today_utc()
    start = today - timedelta(days=days)

    # Serie diaria agregada (máx ~90 registros → pocos tokens).
    series = db.session.query(
        func.date(Order.created_at).label('d'),
        func.coalesce(func.sum(Order.total), 0).label('total'),
        func.count(Order.id).label('orders'),
    ).filter(
        Order.restaurant_id == restaurant_id,
        Order.status != 'cancelled',
        func.date(Order.created_at) >= start,
    ).group_by(func.date(Order.created_at)).order_by(func.date(Order.created_at)).all()

    daily = [{'date': str(r.d), 'total': int(r.total), 'orders': int(r.orders)} for r in series]

    overall = _range_summary(restaurant_id, start, today)

    # Productos top por ingresos y por cantidad.
    top_rev = top_products(restaurant_id, days, 8)['items']
    top_qty_rows = db.session.query(
        OrderItem.product_name,
        func.sum(OrderItem.quantity).label('qty'),
    ).join(Order, Order.id == OrderItem.order_id).filter(
        OrderItem.restaurant_id == restaurant_id,
        Order.status != 'cancelled',
        func.date(Order.created_at) >= start,
    ).group_by(OrderItem.product_name).order_by(func.sum(OrderItem.quantity).desc()).limit(8).all()
    top_qty = [{'name': r.product_name, 'qty': int(r.qty)} for r in top_qty_rows]

    # Detalles completos del catálogo (solo cuando include_catalog=True).
    # Esto permite al LLM responder preguntas sobre productos, precios,
    # ingredientes, categorías, etc. sin necesidad de ventas.
    catalog_details = []
    if include_catalog:
        products = db.session.query(Product).filter(
            Product.restaurant_id == restaurant_id,
        ).order_by(Product.name).all()
        for p in products:
            item = {
                'id': p.id,
                'name': p.name,
                'price': float(p.price) if p.price else 0,
                'category': p.category.name if p.category else None,
                'is_active': bool(p.is_active),
                'created_at': str(p.created_at.date()) if p.created_at else None,
            }
            if p.description:
                item['description'] = p.description[:100]
            catalog_details.append(item)

    # Ventas por día de la semana (0=lunes..6=domingo).
    # DAYOFWEEK(): 1=domingo..7=sábado (MySQL y MariaDB compatibles).
    weekday = _weekday_sales(restaurant_id, start)

    catalog = db.session.query(
        func.count(Product.id),
        func.sum(func.cast(Product.is_active == True, db.Integer)),
    ).filter(Product.restaurant_id == restaurant_id).first()
    n_products = int(catalog[0] or 0)
    n_active = int(catalog[1] or 0)

    context = {
        'period_days': days,
        # Fechas concretas del período analizado: permiten al LLM decir
        # "del 27 de mayo al 25 de agosto" en lugar de "últimos 90 días",
        # que suena a datos viejos aunque sean recientes.
        'period_start': str(start),
        'period_end': str(today),
        'currency': 'COP',
        'overall': overall,
        'active_days': len(daily),
        'daily_series': daily,
        'top_products_by_revenue': top_rev,
        'top_products_by_quantity': top_qty,
        'sales_by_weekday': weekday,  # 0=lunes..6=domingo
        'catalog': {'total': n_products, 'active': n_active},
    }

    # Detalles del catálogo cuando se piden (preguntas de menú/productos).
    if catalog_details:
        context['catalog_items'] = catalog_details

    # Benchmarks anónimos de la plataforma (Fase 1). Opcional: si no hay
    # snapshot publicado (k-anonymity insuficiente) o el usuario optó por no
    # participar, simplemente no se envía.
    try:
        from app.models import Restaurant as _Restaurant
        from app.services.insights.benchmark_service import benchmarks_for_context
        restaurant = _Restaurant.query.get(restaurant_id)
        if restaurant and restaurant.allow_benchmark:
            bench = benchmarks_for_context(restaurant)
            if bench:
                context['benchmarks'] = bench
    except Exception:  # pragma: no cover - el análisis nunca falla por benchmarks
        pass

    # Caja de hoy: misma fuente que la pantalla del Centro de Caja
    # (CashRegisterService, base paid_at). Copilot VZ responde las
    # preguntas de plata de hoy con la cifra cobrada real — no con la
    # serie de pedidos creados, que incluye lo aún no cobrado. Si la
    # caja falla, el análisis sigue sin este bloque (nunca rompe).
    try:
        from app.services.cash_register_service import CashRegisterService
        c_start, c_end = CashRegisterService.resolve_range('today')
        cash_summary = CashRegisterService.get_summary(
            restaurant_id, c_start, c_end)
        cash_pending = CashRegisterService.get_pending(restaurant_id)
        context['cash_today'] = {
            'period': 'Hoy',
            'summary': cash_summary,
            'pending_unpaid': cash_pending[:10],
            'pending_unpaid_count': len(cash_pending),
        }
    except Exception:  # pragma: no cover - el análisis nunca falla por caja
        pass

    return context


def daily_series_since(restaurant_id, start):
    """Retorna [(date, total), ...] para cada día desde start hasta hoy."""
    rows = db.session.query(
        func.date(Order.created_at).label('d'),
        func.coalesce(func.sum(Order.total), 0).label('total'),
    ).filter(
        Order.restaurant_id == restaurant_id,
        Order.status != 'cancelled',
        func.date(Order.created_at) >= start,
    ).group_by(func.date(Order.created_at)).order_by(func.date(Order.created_at)).all()
    return [(r.d, int(r.total)) for r in rows]


def daily_paid_series_since(restaurant_id, start):
    """Retorna [(date, total cobrado), ...] por día desde start (paid_at).

    Espejo de daily_series_since pero con la verdad de caja: las gráficas
    que acompañan respuestas de dinero suman lo cobrado, no lo creado.
    """
    rows = db.session.query(
        func.date(Order.paid_at).label('d'),
        func.coalesce(func.sum(Order.total), 0).label('total'),
    ).filter(
        Order.restaurant_id == restaurant_id,
        Order.status != 'cancelled',
        Order.payment_method.isnot(None),
        Order.paid_at.isnot(None),
        func.date(Order.paid_at) >= start,
    ).group_by(func.date(Order.paid_at)).order_by(func.date(Order.paid_at)).all()
    return [(r.d, int(r.total)) for r in rows]
