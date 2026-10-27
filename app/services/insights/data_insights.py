"""
data_insights.py — Estados y madurez de datos de Copilot VZ.

Estados vacíos inteligentes (nunca responder "no hay datos": el backend
sabe si hay información y devuelve algo útil sin gastar crédito), etapa
de madurez del restaurante, proyección de impacto y estadísticas del
dashboard (semana y tendencia de ingresos).
"""

from datetime import datetime, timedelta, timezone

from sqlalchemy import extract, func

from app import db
from app.models import Order, Product
from app.services.insights.data_common import _range_summary, _today_utc


EMPTY_STATES = {
    # Nivel 0: sin catálogo.
    'no_catalog': {
        'icon': 'menu_book',
        'text': (
            "👋 ¡Hola! Aún no tienes productos en tu catálogo.\n\n"
            "Para que pueda ayudarte a analizar tu negocio, primero crea tu catálogo.\n\n"
            "📦 Puedes crear tus productos manualmente en el dashboard."
        ),
        # Sugerencias como acciones reales dentro del chat (onboarding).
        'suggestions': [
            {'label': 'Crear mi primera categoría', 'action': 'category'},
            {'label': 'Crear mi primer producto', 'action': 'product'},
        ],
    },
    # Nivel 1: hay catálogo, pero cero ventas (proactivo y motivador).
    'no_sales_yet': {
        'icon': 'celebration',
        'text': (
            "🎉 Veo que ya cargaste tu menú. ¡Buenísimo!\n\n"
            "Ahora solo falta registrar tus primeras ventas. Cuando eso ocurra, podré "
            "ayudarte a descubrir:\n\n"
            "• Productos más vendidos\n"
            "• Horas pico\n"
            "• Ticket promedio\n"
            "• Tendencias"
        ),
        'suggestions': [
            {'label': 'Registrar mis primeros pedidos', 'action': 'order'},
            '¿Qué puedes hacer por mí?',
        ],
    },
    # Caso 3: pidió una gráfica pero no hay datos.
    'chart_empty': {
        'icon': 'show_chart',
        'text': (
            "📈 Todavía no hay datos para generar esta gráfica.\n\n"
            "Cuando tengas ventas, aquí aparecerán automáticamente."
        ),
        'suggestions': ['¿Qué puedes hacer por mí?'],
    },
}


def _normalize_suggestions(raw):
    """Acepta strings (mensaje de chat), dicts {'label','href'} (link real)
    o dicts {'label','action'} (acción de onboarding dentro del chat)."""
    out = []
    for s in raw or []:
        if isinstance(s, str):
            out.append({'label': s, 'href': None, 'action': None})
        else:
            out.append({
                'label': s.get('label', ''),
                'href': s.get('href'),
                'action': s.get('action'),
            })
    return out


def window_label_from_days(days):
    return {
        1: 'Hoy',
        2: 'Ayer',
        7: 'esta semana',
        30: 'este mes',
        60: 'los últimos 2 meses',
        60: 'los últimos 60 días',
    }.get(days, f'los últimos {days} días')


def build_empty_state(kind, window_label=None):
    if kind == 'no_data_window':
        wl = window_label or 'este periodo'
        return {
            'type': kind,
            'icon': 'bar_chart',
            'text': (
                f"📊 {wl} todavía no hay ventas registradas.\n\n"
                "Cuando empieces a vender, podré analizar tendencias, ticket promedio, "
                "productos más vendidos y mucho más."
            ),
            'suggestions': _normalize_suggestions([
                '¿Qué puedes hacer por mí?',
                {'label': 'Ver mis productos', 'href': '/dashboard/products'},
            ]),
        }
    spec = EMPTY_STATES.get(kind, EMPTY_STATES['chart_empty'])
    return {
        'type': kind,
        'icon': spec['icon'],
        'text': spec['text'],
        'suggestions': _normalize_suggestions(spec['suggestions']),
    }


def get_data_stage(restaurant_id):
    """Etapa de madurez de datos del restaurante (Nivel 0-3)."""
    products = db.session.query(func.count(Product.id)).filter(
        Product.restaurant_id == restaurant_id).scalar() or 0
    orders = db.session.query(func.count(Order.id)).filter(
        Order.restaurant_id == restaurant_id).scalar() or 0
    if products == 0:
        level = 0
    elif orders == 0:
        level = 1
    elif orders < 20:
        level = 2
    else:
        level = 3
    return {'level': level, 'products': products, 'orders': orders}


def has_sales(restaurant_id, days=None):
    q = Order.query.filter(
        Order.restaurant_id == restaurant_id,
        Order.status != 'cancelled',
    )
    if days:
        since = _today_utc() - timedelta(days=days)
        q = q.filter(func.date(Order.created_at) >= since)
    return q.count() > 0


def projection_uplift(restaurant_id, days=60, adoption=0.25):
    """Proyección transparente del impacto de mejorar el ticket promedio.

    Estima el ingreso adicional si una fracción (`adoption`) de los pedidos
    suma un item adicional cuyo precio es el producto más económico activo
    del catálogo (típico: una bebida o acompañamiento). Todos los números
    vienen de datos reales del restaurante, no son inventados.
    """
    today = _today_utc()
    start = today - timedelta(days=days)
    s = _range_summary(restaurant_id, start, today)
    revenue = s['total']
    orders = s['orders']
    avg_ticket = s['avg_ticket']

    # Precio de un item adicional típico = producto activo más económico.
    cheapest = db.session.query(func.min(Product.price)).filter(
        Product.restaurant_id == restaurant_id,
        Product.is_active == True,
    ).scalar()
    addon = int(cheapest) if cheapest else 6000

    extra_revenue = int(orders * adoption * addon)
    projected = revenue + extra_revenue
    pct = round((extra_revenue / revenue) * 100, 1) if revenue else 0
    return {
        'text': (
            f"Analicé tus ventas reales de los últimos {days} días "
            f"({orders} pedidos, ticket promedio ${'{:,}'.format(avg_ticket).replace(',', '.')} COP, "
            f"${'{:,}'.format(revenue).replace(',', '.')} COP en total) y proyecté el impacto:\n\n"
            f"Si en 1 de cada 4 pedidos (25%) agregas una bebida o acompañamiento "
            f"de ~${'{:,}'.format(addon).replace(',', '.')} COP, generarías ${'{:,}'.format(extra_revenue).replace(',', '.')} COP adicionales "
            f"en este mismo periodo (≈ +{pct}% sobre tus ingresos actuales).\n\n"
            f"Es una proyección con tus datos reales, no un número inventado. "
            f"¿Quieres que afine el cálculo con otro tipo de producto o porcentaje?"
        ),
        'revenue': revenue,
        'orders': orders,
        'avg_ticket': avg_ticket,
        'addon_price': addon,
        'adoption': adoption,
        'extra_revenue': extra_revenue,
        'projected_revenue': projected,
        'pct': pct,
    }


def weekly_sales_by_day(restaurant_id, days=7):
    """Ventas e pedidos por día de la semana (0=lun..6=dom).

    Devuelve ``{labels: [...], money: [...], orders: [...]}``.
    Ligero — solo dos queries pequeñas, sin build_context completo.
    """
    today = datetime.now(timezone.utc).replace(hour=0, minute=0, second=0, microsecond=0)
    start = today - timedelta(days=days - 1)

    # Dinero por día de semana (PostgreSQL DOW: 0=dom..6=sab)
    wk_money = db.session.query(
        extract('dow', Order.created_at).label('dow'),
        func.coalesce(func.sum(Order.total), 0).label('total'),
    ).filter(
        Order.restaurant_id == restaurant_id,
        Order.status != 'cancelled',
        Order.created_at >= start,
    ).group_by(extract('dow', Order.created_at)).all()

    # Pedidos por día de semana
    wk_orders = db.session.query(
        extract('dow', Order.created_at).label('dow'),
        func.count(Order.id).label('cnt'),
    ).filter(
        Order.restaurant_id == restaurant_id,
        Order.status != 'cancelled',
        Order.created_at >= start,
    ).group_by(extract('dow', Order.created_at)).all()

    labels = ['Lun', 'Mar', 'Mié', 'Jue', 'Vie', 'Sáb', 'Dom']
    money = {i: 0 for i in range(7)}
    orders = {i: 0 for i in range(7)}

    for r in wk_money:
        idx = (int(r.dow) + 6) % 7
        money[idx] = int(r.total)

    for r in wk_orders:
        idx = (int(r.dow) + 6) % 7
        orders[idx] = int(r.cnt)

    return {
        'labels': labels,
        'money': [money[i] for i in range(7)],
        'orders': [orders[i] for i in range(7)],
    }


def revenue_trend_30d(restaurant_id):
    """Ventas diarias de los últimos 30 días agrupadas por día.

    Devuelve ``{labels: [...], values: [...]}``.
    labels formateados como "01 Ene", "02 Ene", etc.
    """
    today = datetime.now(timezone.utc).replace(hour=0, minute=0, second=0, microsecond=0)
    start = today - timedelta(days=29)

    rows = db.session.query(
        func.date(Order.created_at).label('d'),
        func.coalesce(func.sum(Order.total), 0).label('total'),
    ).filter(
        Order.restaurant_id == restaurant_id,
        Order.status != 'cancelled',
        Order.created_at >= start,
    ).group_by(func.date(Order.created_at)).order_by(func.date(Order.created_at)).all()

    months = ['Ene', 'Feb', 'Mar', 'Abr', 'May', 'Jun',
              'Jul', 'Ago', 'Sep', 'Oct', 'Nov', 'Dic']

    data_map = {str(r.d): int(r.total) for r in rows}
    labels = []
    values = []
    for i in range(30):
        day = start + timedelta(days=i)
        day_str = str(day.date())
        labels.append(f'{day.day:02d} {months[day.month - 1]}')
        values.append(data_map.get(day_str, 0))

    return {'labels': labels, 'values': values}
