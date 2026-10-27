"""
cash_register_copilot.py — Contexto de caja del Copilot unificado.

Desde la fusión (fase 2) ya NO existe un motor de chat separado para el
Centro de Caja: el drawer de la pantalla de Caja conversa con el mismo
cerebro de Copilot VZ (insights/message_handler.py). Este módulo conserva
solo lo específico de caja que ese motor necesita:

  - build_cash_context(): el bloque `cash_period` con las MISMAS cifras
    de la pantalla (CashRegisterService, base `paid_at`) para el periodo
    que el usuario está mirando.
  - resolve_cash_period(): valida y resuelve el rango activo de la
    pantalla a (start, end, etiqueta).
  - extract_payment_methods(): filtro determinista por método de pago
    ("solo nequi") que segmenta el contexto del turno.

La persistencia, los créditos y el LLM viven en el motor único
(conversation_service, TokenService, llm_service vía message_handler).
"""

import re

from app.services import cash_register_service


RANGE_LABELS = {
    'today': 'Hoy',
    'yesterday': 'Ayer',
    'last_7': 'Últimos 7 días',
    'last_30': 'Últimos 30 días',
    'last_month': 'Mes pasado',
    'this_year': 'Este año',
    'custom': 'Personalizado',
}


def _period_label(period):
    """Etiqueta legible del periodo para el prompt del LLM."""
    rng = (period or {}).get('range', 'today')
    label = RANGE_LABELS.get(rng, 'Personalizado')
    if rng == 'custom':
        frm = period.get('from') or ''
        to = period.get('to') or ''
        if frm and to:
            label = f'{frm} al {to}'
        elif frm:
            label = f'desde {frm}'
    return label


# ── Filtro por método de pago ───────────────────────────────────────────────
# "solo nequi", "en efectivo", "ventas de tarjeta" → restringe el contexto del
# LLM a ese método. Determinista (regex), sin costo de LLM ni de tokens.
_METHOD_TRIGGERS = [
    ('nequi',       re.compile(r'\bnequi\b', re.IGNORECASE)),
    ('cash',        re.compile(r'\befectiv[oa]?\b|\bcash\b|\bcontado\b', re.IGNORECASE)),
    ('bancolombia', re.compile(r'\bbancolombia\b', re.IGNORECASE)),
    ('card',        re.compile(r'\btarjetas?\b|\bcard\b|\bcr[eé]dito\b|\bd[eé]bito\b', re.IGNORECASE)),
]


def extract_payment_methods(text):
    """Detecta TODOS los métodos de pago mencionados en el mensaje.

    Retorna lista de claves internas ('cash' | 'nequi' | 'bancolombia' |
    'card') en orden fijo de triggers y sin duplicados, o [] si no menciona
    ninguno. Ej: 'solo nequi y efectivo' → ['nequi', 'cash'].
    """
    if not text:
        return []
    found = []
    for method, pattern in _METHOD_TRIGGERS:
        if pattern.search(text) and method not in found:
            found.append(method)
    return found


def extract_payment_method(text):
    """Backward-compat: primer método detectado o None."""
    methods = extract_payment_methods(text)
    return methods[0] if methods else None


def _join_labels(labels):
    """Une etiquetas en español: 1 → 'Nequi', 2 → 'Nequi y Efectivo',
    3+ → 'Nequi, Efectivo y Tarjeta'."""
    if len(labels) == 0:
        return ''
    if len(labels) == 1:
        return labels[0]
    if len(labels) == 2:
        return f'{labels[0]} y {labels[1]}'
    return f"{', '.join(labels[:-1])} y {labels[-1]}"


def _methods_filter(methods):
    """Dict {methods, label} para el contexto/meta, o None si no hay filtro."""
    if not methods:
        return None
    labels = [cash_register_service.METHOD_LABELS.get(m, m) for m in methods]
    return {
        'methods': methods,
        'label': _join_labels(labels),
    }


def build_cash_context(restaurant_id, start, end, period_label, methods=None):
    """Arma el contexto JSON que recibe el LLM (misma fuente que la pantalla).

    Contiene:
      - period: etiqueta del rango activo (para que el LLM sepa qué mira).
      - summary: totales + desglose por método (paid_at).
      - paid_orders: últimos pedidos pagados en el rango (detalle).
      - pending: pedidos activos sin cobrar (dinero que aún no entra a caja).
      - filter: método(s) de pago activos, si el usuario pidió segmentar
        ("solo nequi" → summary y paid_orders llegan filtrados a esos métodos).
    """
    summary = cash_register_service.CashRegisterService.get_summary(
        restaurant_id, start, end, method=methods,
    )
    paid_orders = cash_register_service.CashRegisterService.get_paid_orders(
        restaurant_id, start, end, method=methods,
    )
    pending = cash_register_service.CashRegisterService.get_pending(
        restaurant_id,
    )

    context = {
        'period': {'label': period_label},
        'summary': summary,
        'paid_orders': paid_orders[:50],
        'pending': pending[:30],
    }
    filter_info = _methods_filter(methods)
    if filter_info:
        context['filter'] = filter_info
    return context


def resolve_cash_period(period):
    """(start, end, etiqueta) del periodo activo de la pantalla de Caja.

    Lanza ValueError si el rango es inválido (p.ej. custom sin fechas):
    la ruta lo valida ANTES de guardar mensajes o cobrar créditos, así un
    rango malo nunca deja mensajes huérfanos ni consume tokens.
    """
    period = period or {}
    start, end = cash_register_service.CashRegisterService.resolve_range(
        period.get('range', 'today'),
        from_date=period.get('from'),
        to_date=period.get('to'),
    )
    return start, end, _period_label(period)
