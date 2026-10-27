"""
Propiedades derivadas de un pedido para el panel de detalle (estilo "properties").

Todo lo que devuelve `build_order_properties` sale de datos que YA existen en
la base de datos; nada se inventa ni se guarda:

- `channel`: mesa + `ip_address` (los pedidos del menú público guardan la IP;
  los que crea el equipo en caja, no).
- `priority`: SOLO una etiqueta derivada del tiempo de espera real de un
  pedido activo. No es un campo asignable: si un día se quiere prioridad
  manual, eso es otra feature con su propia columna.
- `responsable`: la última persona DEL EQUIPO que tocó el pedido, según la
  traza de `OrderEvent`. No es un asignado: es "quién lo movió por última vez".
- `tags`: los modificadores reales de los productos (ej. "Sin cebolla").

Los umbrales de prioridad son criterio de producto y viven aquí, en un solo
sitio, para poder ajustarlos sin tocar plantillas.
"""

import json
from datetime import datetime, timezone

# Minutos de espera a partir de los cuales un pedido activo sube de nivel.
PRIORITY_THRESHOLDS = {
    'pending': {'alta': 10, 'urgente': 20},    # por confirmar: aprieta rápido
    'confirmed': {'alta': 15, 'urgente': 30},  # en preparación: más aire
}

# Roles que NO cuentan como "responsable" del equipo en la traza.
_NON_TEAM_ROLE_LABELS = {'Cliente', 'Sistema'}


def _initials(name, role_label):
    """Iniciales para el avatar: 'Daniel R' -> 'DR', 'mesero' -> 'ME'."""
    source = (name or role_label or '').strip()
    if not source:
        return '—'
    words = source.split()
    if len(words) >= 2:
        return (words[0][0] + words[1][0]).upper()
    return source[:2].upper()


def _wait_label(minutes):
    """Etiqueta corta de espera: 'recién', 'hace 12 min', 'hace 1 h 05 min'."""
    if minutes < 1:
        return 'recién'
    if minutes < 60:
        return f'hace {minutes} min'
    hours, rest = divmod(minutes, 60)
    if rest == 0:
        return f'hace {hours} h'
    return f'hace {hours} h {rest:02d} min'


def _parse_tags(items):
    """Nombres únicos de modificadores, en orden de aparición.

    `modifiers_snapshot` se guarda como JSON en texto (ver OrderService);
    también se acepta la lista ya parseada por si el origen cambia.
    """
    tags = []
    seen = set()
    for item in items or []:
        snapshot = getattr(item, 'modifiers_snapshot', None)
        if not snapshot:
            continue
        data = snapshot
        if isinstance(snapshot, str):
            try:
                data = json.loads(snapshot)
            except (ValueError, TypeError):
                continue
        if not isinstance(data, list):
            continue
        for mod in data:
            if isinstance(mod, dict):
                name = mod.get('name')
                if name and name not in seen:
                    seen.add(name)
                    tags.append(name)
    return tags


def _last_team_actor(events):
    """Último actor del equipo en la traza (del más reciente al más viejo)."""
    for event in reversed(events or []):
        actor = event.get('actor') if isinstance(event, dict) else None
        if not actor:
            continue
        name = actor.get('name')
        role_label = actor.get('role_label')
        if not name and role_label in _NON_TEAM_ROLE_LABELS:
            continue  # cliente que pidió o sistema que expiró: no es responsable
        return {
            'name': name,
            'role_label': role_label,
            'initials': _initials(name, role_label),
        }
    return None


def _channel_label(order):
    """Canal de origen derivado: QR de mesa, menú web o mostrador."""
    table = getattr(order, 'table', None)
    table_name = getattr(table, 'name', None) if table else None
    has_ip = bool(getattr(order, 'ip_address', None))
    if table_name and has_ip:
        return f'QR · {table_name}'
    if table_name:
        return table_name
    if has_ip:
        return 'Menú web'
    return 'Mostrador'


def build_order_properties(order, events):
    """Arma el dict `props` que consumen el panel lateral y el detalle.

    `events` es la lista serializada ascendente (`serialize_event`);
    `order` es el `Order` ORM. Función pura sobre esos datos (sin queries),
    para poder testearla sin base de datos.
    """
    created = getattr(order, 'created_at', None)
    wait_minutes = None
    if created is not None:
        if created.tzinfo is None:  # SQLite a veces devuelve naive: es UTC
            created = created.replace(tzinfo=timezone.utc)
        wait_minutes = max(0, int((datetime.now(timezone.utc) - created).total_seconds() // 60))

    priority = None
    thresholds = PRIORITY_THRESHOLDS.get(getattr(order, 'status', None))
    if thresholds is not None and wait_minutes is not None:
        if wait_minutes >= thresholds['urgente']:
            level, label = 'urgente', 'Urgente'
        elif wait_minutes >= thresholds['alta']:
            level, label = 'alta', 'Alta'
        else:
            level, label = 'normal', 'Normal'
        priority = {
            'level': level,
            'label': label,
            'wait_label': _wait_label(wait_minutes),
        }

    return {
        'channel': _channel_label(order),
        'priority': priority,
        'responsable': _last_team_actor(events),
        'tags': _parse_tags(getattr(order, 'items', None)),
    }
