"""
classifier.py — Router híbrido de Copilot VZ.

Decide si una pregunta del usuario es:
  - Nivel 1 (quick): consulta que PostgreSQL/Flask resuelven directo.
    Respuesta inmediata, GRATIS, sin llamar al LLM.
  - Nivel 2 (analysis): requiere razonamiento del LLM.
    Consume 1 crédito IA la primera vez por conversación.

Implementado con patrones fijos (regex) en v1: 100% determinista,
cero latencia, cero falsos positivos en los casos comunes. Si no
matchea ningún patrón N1, cae a N2 (análisis). El set de patrones
puede crecer sin tocar el resto del sistema.
"""

import re

# ── Guard de alcance: consultas a restaurantes ajenos ─────────────────────────
# Detecta, SIN IA y de forma determinista, cuándo el usuario pide DATOS o
# análisis de un negocio que NO es el suyo. En ese caso Copilot VZ debe
# responder directo ("solo analizo tu restaurante") sin llamar al LLM ni
# consumir crédito. No se activa para conocimiento general
# (p.ej. "qué estrategias usa Starbucks"), solo ante intención de obtener
# cifras de un tercero.
FOREIGN_BRANDS = (
    "mcdonald's", "mcdonalds", "mc donald", "mcdo", "starbucks", "kfc",
    "burger king", "burgerking", "domino's", "dominos", "pizza hut",
    "pizza huts", "subway", "taco bell", "wendy's", "wendys", "popeyes",
    "chipotle", "little caesars", "papa john's", "papa johns",
    "crepes & waffles", "crepes and waffles", "el corral", "juan valdez",
    "coster", "kokoriko", "frisby", "tennin", "mcdia",
)

# Palabras que indican que el usuario quiere DATOS/análisis (no charla general).
_DATA_KEYWORDS = (
    "venta", "vendio", "vendió", "vendi", "ingreso", "ingresó", "factur",
    "recaud", "pedido", "pedidos", "orden", "ordenes", "ticket", "anal",
    "compar", "rentabil", "gananc", "margen", "costo", "utilidad", "reporte",
    "informe", "predic", "tenden", "cuanto", "cuánto", "facturac",
)

# Preguntas de asistencia/capacidades que NO requieren datos del restaurante:
# "qué puedes hacer", "dame consejos", "cómo empiezo", "configúrame X", etc.
# En estos casos el LLM responde sin contexto de ventas (regla 11 del prompt),
# así que NO deben ser bloqueadas por el guard de madurez de datos.
_GENERAL_HELP_RE = re.compile(
    r'(qué puedes hacer|que puedes hacer|qué puede hacer|que puede hacer|'
    r'para qué sirves|para que sirves|qué hace copilot|que hace copilot|'
    r'cuáles son tus funciones|cuales son tus funciones|qué funciones|'
    r'que funciones|qué puedes analizar|que puedes analizar|qué analiza|'
    r'que analiza|ayúdame|ayudame|dame consejos|dame tips|qué me recomiendas|'
    r'que me recomiendas|qué consejos|que consejos|qué sugieres|que sugieres|'
    r'qué puedo hacer|que puedo hacer|cómo puedo empezar|cómo empezar|'
    r'como puedo empezar|como empezar|cómo empezar a vender|como empezar a '
    r'vender|para empezar a vender|configurar mi restaurante|organizar mi '
    r'menú|organizar mi menu|cómo funciona|cómo funciono|como funciona|'
    r'cómo me ayudas|como me ayudas|qué es copilot|que es copilot|'
    r'para qué sirve copilot|para que sirve copilot|qué más sabes hacer|'
    r'que mas sabes hacer|qué sabes hacer|que sabes hacer|'
    r'qué puedes hacer por mi|que puedes hacer por mi)',
    re.IGNORECASE,
)

# ── Guard de catálogo: preguntas que SOLO necesitan la tabla Product ────────
# Estas preguntas se pueden responder sin pedidos/ventas. Si el restaurante
# tiene catálogo (level >= 1), deben pasar al LLM aunque no haya ventas.
_CATALOG_QUERY_RE = re.compile(
    r'(?:'
    r'men[uú]|plato|producto|platillo|comida|bebida|postre|entrante|'
    r'ingrediente|categor[ií]a|cat[aá]logo| carta|lista.*(?:producto|plato|comida)|'
    r'(?:cu[aá]les?|que|cuantos?)\s+(?:tengo|hay|tienen|contiene|incluye)|'
    r'(?:cu[aá]l|cual)\s+es\s+(?:el?\s+)?(?:m[aá]s|menor|mejor|peor|nuevo|reciente|'
    r'primero|[uú]ltimo|caro|barato|popular|estrella|destacado|favorito)|'
    r'(?:cu[aá]ndo|cuando)\s+(?:se\s+)?(?:cre[oó]|agreg[oó]|a[ñn]ad[ió]|registr[oó])|'
    r'(?:precio|costo|valor)\s+(?:de|del|d[eé]l?)\s+'
    r')',
    re.IGNORECASE,
)


def is_general_assistance(text):
    """True si el mensaje pide ayuda/capacidades y NO requiere datos del
    restaurante. Estas preguntas el LLM las responde sin contexto de ventas,
    así que deben saltarse los guards de madurez de datos (nivel 0/1) y de
    ventas (has_sales)."""
    if not text:
        return False
    return bool(_GENERAL_HELP_RE.search(text.lower()))


def is_catalog_query(text):
    """True si el mensaje pregunta sobre el catálogo/productos del restaurante.

    Estas preguntas solo necesitan la tabla Product (no pedidos/ventas),
    así que deben saltarse el guard de madurez nivel 1 (catálogo sin ventas).
    """
    if not text:
        return False
    return bool(_CATALOG_QUERY_RE.search(text))

# ── Guard de alcance: SOLO marcas conocidas ──────────────────────────────────
# Antes el guard adivinaba nombres de restaurantes con patrones genéricos
# ("de <Palabra>", "restaurante <Palabra>", "<Nombre> vendió") y bloqueaba
# preguntas legítimas en bucle: "analiza mis ventas del último mes" se
# rechazaba porque "último" parecía un restaurante; antes pasó con "de
# nequi" y con "de reportes". Esos patrones se eliminaron de raíz.
#
# La protección real nunca fue el regex: (1) el contexto que recibe el LLM
# solo contiene datos del restaurante del usuario — es imposible filtrar
# datos ajenos que nunca llegan al modelo — y (2) la regla de alcance del
# SYSTEM_PROMPT ordena declinar análisis de otros negocios conversando.
# Este guard es solo un atajo sin costo para el caso inequívoco: pedir
# DATOS de una marca-restaurante conocida que no es la del usuario.
_FOREIGN_BRAND_RE = re.compile(
    r'\b(?:' + '|'.join(re.escape(b) for b in FOREIGN_BRANDS) + r')\b',
    re.IGNORECASE,
)


def is_foreign_restaurant_query(text, restaurant_name=None, restaurant_slug=None):
    """True SOLO si piden datos de una marca-restaurante ajena conocida.

    Exige marca de la lista + intención de datos; si la marca es el propio
    restaurante del usuario (p.ej. una franquicia "El Corral"), se permite.
    Todo lo demás lo resuelve el LLM con la regla de alcance del prompt,
    sin bloquear jamás una pregunta legítima por adivinar nombres.
    """
    if not text:
        return False
    lowered = text.lower()
    if not any(kw in lowered for kw in _DATA_KEYWORDS):
        return False
    m = _FOREIGN_BRAND_RE.search(lowered)
    if not m:
        return False
    brand = m.group(0)
    own_ids = set()
    for ident in (restaurant_name, restaurant_slug):
        if ident and ident.strip():
            own = ident.strip().lower()
            own_ids.add(own)
            own_ids.update(
                w.strip("'-") for w in own.replace('-', ' ').split())
    return not any(
        brand in ident or ident in brand for ident in own_ids if ident)


# Cada entrada: (intent, regex sobre texto normalizado en minúsculas)
# Orden importa: los más específicos primero.
QUICK_PATTERNS = [
    ('sales_today',       r'(venta|vend|ingreso|factur|recaud).{0,12}(hoy|el dia de hoy|dia de hoy)'),
    ('sales_yesterday',   r'(venta|vend|ingreso|factur|recaud).{0,12}(ayer)'),
    ('sales_today',       r'\b(hoy|dia de hoy)\b.{0,20}(vend|venta|ingreso)'),
    ('orders_today',      r'(pedido|orden|ordenes|pedidos).{0,12}(hoy|ayer|dia)'),
    ('orders_today',      r'\b(hoy|ayer)\b.{0,15}(pedido|orden)'),
    ('top_product',       r'(producto|plato).{0,15}(mas vendido|m.s vendid|top|mejor)'),
    ('top_product',       r'(mas vendido|m.s vendid|top venta|producto estrella)'),
    ('avg_ticket',        r'(ticket promedio|valor promedio|promedio.{0,6}pedido|cuanto promedia)'),
    ('new_customers',     r'(cliente nuev|clientes nuev|nuevos clientes|cliente.{0,8}nuevo)'),
    ('compare_months',    r'(compar|contrast|vs|frente a|mes pasado|mes anterior|este mes.{0,6}anterior)'),
    ('week_sales',        r'(venta|vend|ingreso).{0,12}(semana|esta semana|7 dias|7 d.ias)'),
    ('month_sales',       r'(venta|vend|ingreso).{0,12}(mes|este mes|30 dias|30 d.ias|mensual)'),
]


# ── Ventanas de tiempo dinámicas ─────────────────────────────────────────────
# "analiza mis ventas de los últimos 15 días" → ventana = 15.
# Aplica al análisis (Nivel 2): las consultas rápidas conservan sus ventanas
# fijas (hoy/ayer/semana/mes) definidas en QUICK_PATTERNS.
MAX_WINDOW_DAYS = 365
CUSTOM_WINDOW_RE = re.compile(
    r'(?:últimos?|ultimos?|últimas?|ultimas?|pasados?|pasadas?|hace|hasta|en los|en las)\s+'
    r'(\d{1,3})\s+(?:días?|dias?)',
    re.IGNORECASE,
)


def extract_custom_window(text):
    """Extrae una ventana explícita de tipo 'últimos X días'.

    Retorna int entre 1 y MAX_WINDOW_DAYS, o None si no hay un número
    explícito de días (la ventana por defecto la decide classify()).
    Ejemplos: 'últimos 15 días' → 15 · 'hace 45 dias' → 45 · 'último mes' → None.
    """
    if not text:
        return None
    m = CUSTOM_WINDOW_RE.search(text)
    if not m:
        return None
    n = int(m.group(1))
    return max(1, min(MAX_WINDOW_DAYS, n))


# Preguntas que buscan CONSEJO/Acción, no un dato puntual. Estas SIEMPRE van
# a análisis (Nivel 2 con LLM), aunque contengan palabras de consulta rápida:
# "mis ventas bajaron este mes, ¿qué hago?" merece una estrategia, no solo el
# número del mes. Se evalúa ANTES de QUICK_PATTERNS.
ADVICE_SEEKING_RE = re.compile(
    r'('
    r'qu[eé]\s+(hago|hacer|puedo\s+hacer|me\s+(recomienda|sugiere))'   # qué hago / qué me recomienda
    r'|c[oó]mo\s+(puedo|hago|le\s+hago|mejoro|mejorar|aumento|subo|subir)'  # cómo puedo/hago/mejoro...
    r'|consejos?'                                                       # consejos
    r'|dame\s+(ideas?|estrategias?|tips|recomendaci[oó]nes?|sugerencias?)'  # dame idea/estrategia/tip(s)
    r'|puedes\s+darme\s+(una?\s+)?(estrategias?|ideas?|tips|recomendaci[oó]nes?|consejos?|sugerencias?)'
    r'|quiero\s+(una?\s+)?(estrategias?|ideas?|plan|planes?|recomendaci[oó]nes?)'
    r'|necesito\s+(una?\s+)?(estrategias?|ideas?|plan|planes?|recomendaci[oó]nes?)'
    r'|cu[aá]l\s+(es|ser[iá])\s+la\s+(mejor|óptima|ideal)\s+estrategia'
    r'|cu[aá]les\s+(son|ser[iá]an)\s+las?\s+(mejores?|ideales?)\s+estrategias?'
    r'|marketing'
    r'|publicidad'
    r'|branding'
    r'|posicionamiento'
    r'|fidelizaci[oó]n'
    r'|promoci[oó]n(?:es)?'
    r'|campa[nñ]a(?:s)?'
    r'|embudo'
    r'|conversi[oó]n'
    r'|engagement'
    r'|refer(?:ir|ido|idos)'
    r')',
    re.IGNORECASE,
)


def classify(text):
    """
    Retorna dict:
      {
        'level':  'quick' | 'analysis',
        'intent': 'sales_today' | 'sales_analysis' | ...
        'window': int  (días de contexto sugeridos para data_service)
      }
    """
    if not text:
        return {'level': 'analysis', 'intent': 'general_analysis', 'window': 90}

    norm = text.lower()

    # Consejo buscado → siempre Nivel 2 (el quick solo responde datos secos).
    if not ADVICE_SEEKING_RE.search(norm):
        for intent, pattern in QUICK_PATTERNS:
            if re.search(pattern, norm):
                return {'level': 'quick', 'intent': intent, 'window': _window_for_intent(intent)}

    return {
        'level': 'analysis',
        'intent': _analysis_intent(norm),
        'window': extract_custom_window(norm) or 90,
    }


def _window_for_intent(intent):
    return {
        'sales_today': 1,
        'sales_yesterday': 2,
        'orders_today': 1,
        'top_product': 30,
        'avg_ticket': 30,
        'new_customers': 1,
        'compare_months': 60,
        'week_sales': 7,
        'month_sales': 30,
    }.get(intent, 30)


def _analysis_intent(norm):
    """Clasifica la intención de análisis para enriquecer el contexto/metadata."""
    if re.search(r'(por que|baj|ca.?|cay|sub|crec|tendencia|razón|razon)', norm):
        return 'sales_analysis'
    if re.search(r'(rentabil|gananci|margen|costo|food\s*cost|utilidad|profit)', norm):
        return 'profitability_analysis'
    if re.search(r'(recomend|sugerenc|promocion|mejor|optimiz|deberia|deber.a)', norm):
        return 'recommendations'
    if re.search(r'(informe|reporte|resumen ejecutiv|ejecutiv)', norm):
        return 'executive_report'
    if re.search(r'(tenden|predic|futur|proyect)', norm):
        return 'trend_analysis'
    return 'general_analysis'
