"""
data_suggestions.py — Sugerencias contextuales de Copilot VZ.

Chips de bienvenida según la madurez del restaurante y chips de
seguimiento tras cada respuesta, enriquecidos con datos reales cuando
hay historial (ej. "Producto estrella" → "Hamburguesa · 45 vend (32%)").
"""

import random
from datetime import datetime, timedelta, timezone

from sqlalchemy import func

from app import db
from app.models import Order, OrderItem


_LEVEL_0_POOL = [
    {'label': 'Crear mi primer producto', 'prompt': 'Quiero crear mi primer producto'},
    {'label': '¿Qué puede hacer Copilot?', 'prompt': '¿Qué puedes hacer por mí?'},
    {'label': 'Configurar mi restaurante', 'prompt': 'Ayúdame a configurar mi restaurante'},
    {'label': 'Organizar mi menú', 'prompt': 'Ayúdame a organizar mi menú'},
]


_LEVEL_1_POOL = [
    {'label': 'Registrar una venta', 'prompt': 'Quiero registrar una venta de prueba'},
    {'label': '¿Cómo empezar a vender?', 'prompt': '¿Cómo puedo empezar a vender más?'},
    {'label': '¿Qué analiza Copilot?', 'prompt': '¿Qué puedes analizar de mi negocio?'},
    {'label': 'Tips para empezar', 'prompt': 'Dame consejos para empezar a vender'},
]


_LEVEL_2_POOL = [
    {'label': 'Analiza mis ventas', 'prompt': 'Analiza mis ventas del último mes'},
    {'label': 'Producto estrella', 'prompt': '¿Cuál es mi producto más vendido?'},
    {'label': 'Ticket promedio', 'prompt': '¿Cuál es mi ticket promedio?'},
    {'label': '¿Qué puedo mejorar?', 'prompt': '¿Qué puedo mejorar en mi negocio?'},
]


_LEVEL_3_POOL = [
    {'label': 'Analiza mis ventas', 'prompt': 'Analiza mis ventas'},
    {'label': 'Producto estrella', 'prompt': '¿Cuál es mi producto más vendido?'},
    {'label': '¿Qué puedo mejorar?', 'prompt': '¿Qué puedo mejorar esta semana?'},
    {'label': 'Comparar meses', 'prompt': 'Compara mis ventas de este mes con el anterior'},
    {'label': 'Proyectar ventas', 'prompt': 'Proyecta mis ventas para el próximo mes'},
    {'label': 'Ticket promedio', 'prompt': '¿Cuál es mi ticket promedio?'},
    {'label': 'Ventas por día', 'prompt': '¿Cómo se comportan mis ventas por día de la semana?'},
    {'label': 'Ideas de promoción', 'prompt': 'Recomiéndame promociones para aumentar ventas'},
]


def welcome_suggestions(restaurant_id, stage):
    """Sugerencias para la pantalla de bienvenida según madurez de datos."""
    level = stage['level']
    if level == 0:
        pool = _LEVEL_0_POOL
    elif level == 1:
        pool = _LEVEL_1_POOL
    elif level == 2:
        pool = _LEVEL_2_POOL
    else:
        pool = _LEVEL_3_POOL
    n = min(4, len(pool))
    return random.sample(pool, n)


def _top_product(restaurant_id):
    """Producto más vendido por cantidad."""
    return (
        db.session.query(
            OrderItem.product_name,
            func.sum(OrderItem.quantity).label('qty'),
            func.sum(OrderItem.subtotal).label('revenue'),
        )
        .join(Order, OrderItem.order_id == Order.id)
        .filter(
            Order.restaurant_id == restaurant_id,
            Order.status != 'cancelled',
        )
        .group_by(OrderItem.product_name)
        .order_by(func.sum(OrderItem.quantity).desc())
        .first()
    )


def _month_sales(restaurant_id):
    """Ventas agregadas del mes actual y anterior."""
    now = datetime.now(timezone.utc)
    month_start = now.replace(day=1, hour=0, minute=0, second=0, microsecond=0)
    prev_month_start = (month_start - timedelta(days=1)).replace(day=1)
    next_month_start = (prev_month_start + timedelta(days=32)).replace(day=1)

    this = (
        db.session.query(
            func.count(Order.id).label('orders'),
            func.sum(Order.total).label('revenue'),
            func.avg(Order.total).label('avg_ticket'),
        )
        .filter(
            Order.restaurant_id == restaurant_id,
            Order.status != 'cancelled',
            Order.created_at >= month_start,
            Order.created_at < next_month_start,
        )
        .first()
    )
    prev = (
        db.session.query(
            func.count(Order.id).label('orders'),
            func.sum(Order.total).label('revenue'),
            func.avg(Order.total).label('avg_ticket'),
        )
        .filter(
            Order.restaurant_id == restaurant_id,
            Order.status != 'cancelled',
            Order.created_at >= prev_month_start,
            Order.created_at < month_start,
        )
        .first()
    )
    return this, prev


def _total_quantity(restaurant_id):
    """Cantidad total de ítems vendidos (no cancelados)."""
    return (
        db.session.query(func.sum(OrderItem.quantity))
        .join(Order, OrderItem.order_id == Order.id)
        .filter(
            Order.restaurant_id == restaurant_id,
            Order.status != 'cancelled',
        )
        .scalar() or 1
    )


def _ico(label):
    """Icono Material Symbols para un label de sugerencia."""
    m = {
        'producto': 'star',
        'ticket': 'receipt',
        'tendencia': 'trending_up',
        'recomend': 'tips_and_updates',
        'proyecci': 'trending_up',
        'comparar': 'compare_arrows',
        'impacto': 'pulse',
        'grafic': 'bar_chart',
    }
    lower = label.lower()
    for kw, icon in m.items():
        if kw in lower:
            return icon
    return 'chat'


def _enrich_followup(generic_label, restaurant_id):
    """Convierte un label genérico en un objeto con datos reales del restaurante."""
    lower = generic_label.lower()

    if 'ticket' in lower:
        this, prev = _month_sales(restaurant_id)
        if this and this.avg_ticket and this.orders:
            avg = int(this.avg_ticket)
            avg_fmt = f'${avg:,}'.replace(',', '.')
            trend = ''
            if prev and prev.avg_ticket and prev.orders and prev.avg_ticket > 0:
                diff = round((this.avg_ticket - prev.avg_ticket) / prev.avg_ticket * 100)
                if diff > 0:
                    trend = f' · +{diff}%'
                elif diff < 0:
                    trend = f' · {diff}%'
            return {
                'label': f'Ticket promedio: {avg_fmt} COP{trend}',
                'prompt': '¿Cuál es mi ticket promedio?',
                'icon': 'receipt',
            }
        return {'label': generic_label, 'prompt': generic_label, 'icon': 'receipt'}

    if 'producto' in lower and ('estrella' in lower or 'vendido' in lower):
        top = _top_product(restaurant_id)
        total_qty = _total_quantity(restaurant_id)
        if top and top.qty:
            pct = round(top.qty / total_qty * 100)
            return {
                'label': f'{top.product_name} · {int(top.qty)} vend ({pct}%)',
                'prompt': '¿Cuál es mi producto más vendido?',
                'icon': 'star',
            }
        return {'label': generic_label, 'prompt': generic_label, 'icon': 'star'}

    if 'tendencia' in lower or ('profundizar' in lower and 'tendencia' in lower):
        this, prev = _month_sales(restaurant_id)
        if this and prev and prev.revenue and prev.revenue > 0 and this.revenue:
            diff = round((this.revenue - prev.revenue) / prev.revenue * 100)
            sign = '+' if diff > 0 else ''
            return {
                'label': f'Tendencia: {sign}{diff}% vs mes anterior',
                'prompt': 'Analiza la tendencia de mis ventas',
                'icon': 'trending_up',
            }
        return {'label': generic_label, 'prompt': generic_label, 'icon': 'trending_up'}

    if 'vs ' in lower or ('mes' in lower and 'anterior' in lower):
        this, prev = _month_sales(restaurant_id)
        if this and prev and prev.revenue and prev.revenue > 0 and this.revenue:
            diff_pct = round((this.revenue - prev.revenue) / prev.revenue * 100)
            diff_rev = int(this.revenue - prev.revenue)
            diff_fmt = f'${abs(diff_rev):,}'.replace(',', '.')
            sign = '+' if diff_pct > 0 else ''
            return {
                'label': f'{sign}{diff_pct}% · {diff_fmt} COP',
                'prompt': 'Compara mis ventas de este mes con el anterior',
                'icon': 'compare_arrows',
            }
        return {'label': generic_label, 'prompt': generic_label, 'icon': 'compare_arrows'}

    return {'label': generic_label, 'prompt': generic_label, 'icon': _ico(generic_label)}


_FOLLOWUP_POOLS = {
    'sales_today': [
        'Comparar con la semana pasada',
        'Ticket promedio',
        'Producto más vendido',
        'Tendencia de ventas',
    ],
    'sales_yesterday': [
        'Comparar con la semana pasada',
        'Ticket promedio',
        'Producto más vendido',
        'Tendencia de ventas',
    ],
    'week_sales': [
        'Desglose por día',
        'Producto estrella',
        'Comparar con mes anterior',
        'Ticket promedio',
    ],
    'month_sales': [
        'Comparar por semana',
        'Producto más vendido',
        'vs mes anterior',
        'Proyectar próximo mes',
    ],
    'top_product': [
        'Rentabilidad del producto',
        'Proyectar más ventas',
        'Promoción para este producto',
        'Comparar con otros productos',
    ],
    'avg_ticket': [
        'Impacto de subir el ticket',
        'Ventas semanales',
        'Comparar meses',
        'Producto estrella',
    ],
    'compare_months': [
        'Tendencia general',
        'Recomendaciones',
        'Proyección próximo mes',
        'Ticket promedio',
    ],
    'new_customers': [
        'Ventas totales',
        'Producto más vendido',
        'Ticket promedio',
        'Fidelizar clientes',
    ],
    'sales_analysis': [
        'Profundizar tendencia',
        'Producto estrella',
        'Recomendaciones',
        'Proyección',
    ],
    'profitability_analysis': [
        'Desglose por producto',
        '¿Dónde perder dinero?',
        'Proyección de ganancias',
        'Reducir costos',
    ],
    'recommendations': [
        'Calcular impacto',
        'Producto estrella',
        'Comparar semanas',
        'Ticket promedio',
    ],
    'trend_analysis': [
        'Ver tendencia completa',
        'Predecir próximo mes',
        'Recomendaciones',
        'Impacto de cambios',
    ],
    'executive_report': [
        'Ver gráfica completa',
        'Producto estrella',
        'Ticket promedio',
        'Proyectar',
    ],
    'calc_impact': [
        'Aplicar mejora real',
        'Comparar meses',
        'Producto estrella',
        'Ticket promedio',
    ],
    'general_analysis': [
        'Hazme una gráfica de ventas',
        'Calcula el impacto de mejorar mi ticket promedio',
        '¿Cuál es mi producto más vendido?',
        'Compara mis ventas por día',
    ],
}


_FOLLOWUP_LEVEL_1_2 = [
    'Analiza mis ventas',
    '¿Cuál es mi producto más vendido?',
    '¿Cuál es mi ticket promedio?',
    '¿Qué puedo mejorar?',
]


_INTENT_KEYWORDS = {
    'ventas': ('sales_today', 'sales_yesterday', 'week_sales', 'month_sales'),
    'producto': ('top_product',),
    'ticket': ('avg_ticket',),
    'comparar': ('compare_months',),
    'clientes': ('new_customers',),
    'tendencia': ('trend_analysis', 'sales_analysis'),
    'recomend': ('recommendations',),
    'proyect': ('trend_analysis',),
    'promoci': ('recommendations',),
}


def _label_matches_intents(label, seen_intents):
    """True si la etiqueta de sugerencia ya fue cubierta por algún intent visto."""
    lower = label.lower()
    for keyword, intents in _INTENT_KEYWORDS.items():
        if keyword in lower:
            return any(i in seen_intents for i in intents)
    return False


def followup_suggestions(cls=None, last_intent=None, stage=None, seen_intents=None, restaurant_id=None):
    """Sugerencias contextuales según el último intent y el historial de la conversación.

    Si se proporciona restaurant_id, enriquece los labels genéricos con datos reales
    (ej. 'Producto estrella' → '🍔 Hamburguesa · 45 vend').
    """
    intent = last_intent or (cls.get('intent') if cls else None)
    level = stage['level'] if stage else 3

    if level < 2:
        pool = _FOLLOWUP_LEVEL_1_2
    else:
        pool = _FOLLOWUP_POOLS.get(intent, _FOLLOWUP_POOLS['general_analysis'])

    if seen_intents and pool:
        filtered = [s for s in pool if not _label_matches_intents(s, seen_intents)]
        if filtered:
            pool = filtered

    suggestions = pool[:3]

    if restaurant_id and level >= 2:
        suggestions = [_enrich_followup(s, restaurant_id) for s in suggestions]

    return suggestions
