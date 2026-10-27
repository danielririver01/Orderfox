"""
data_service.py — Fachada de la capa de datos de Copilot VZ.

Este módulo era el monolito de datos (1067 líneas). En la Fase 3 se
dividió por dominio, SIN cambio de comportamiento:

- data_common.py      → helpers base (_today_utc, _range_summary)
- data_quick.py       → consultas rápidas Nivel 1 (deterministas, gratis)
- data_context.py     → build_context para el análisis Nivel 2
- data_insights.py    → estados vacíos, madurez, estadísticas dashboard
- data_suggestions.py → chips de bienvenida y seguimiento

data_service re-exporta TODO lo que exportaba antes para que ningún
sitio de llamada cambie. El código nuevo debe importar del módulo de
dominio directamente.
"""

from app.services.insights.data_common import _range_summary, _today_utc
from app.services.insights.data_context import (
    DEPTH_DAYS,
    build_context,
    daily_paid_series_since,
    daily_series_since,
)
from app.services.insights.data_insights import (
    EMPTY_STATES,
    build_empty_state,
    get_data_stage,
    has_sales,
    projection_uplift,
    revenue_trend_30d,
    weekly_sales_by_day,
    window_label_from_days,
)
from app.services.insights.data_quick import (
    MONEY_QUICK_INTENTS,
    avg_ticket,
    compare_months,
    handle_quick,
    is_empty_quick_result,
    new_customers,
    sales_for_date,
    sales_window,
    top_products,
)
from app.services.insights.data_suggestions import (
    followup_suggestions,
    welcome_suggestions,
)

__all__ = [
    'DEPTH_DAYS',
    'EMPTY_STATES',
    'MONEY_QUICK_INTENTS',
    '_range_summary',
    '_today_utc',
    'avg_ticket',
    'build_context',
    'build_empty_state',
    'compare_months',
    'daily_paid_series_since',
    'daily_series_since',
    'followup_suggestions',
    'get_data_stage',
    'handle_quick',
    'has_sales',
    'is_empty_quick_result',
    'new_customers',
    'projection_uplift',
    'revenue_trend_30d',
    'sales_for_date',
    'sales_window',
    'top_products',
    'weekly_sales_by_day',
    'welcome_suggestions',
    'window_label_from_days',
]
