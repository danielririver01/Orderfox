"""
memory_service.py — Memoria persistente del Copilot (por usuario).

Primera pieza de la memoria entre conversaciones: hechos del negocio y
preferencias que el usuario le enseña al Copilot («Recuerda que
cerramos los lunes») y que luego se inyectan como bloque `user_memory`
en el contexto del análisis. La memoria es POR USUARIO a propósito
(decisión de producto): cada quien cura la suya.

La creación automática con confirmación (source='auto', que nace en
status='pending' hasta que el usuario confirma) llega en la fase 3;
aquí ya quedan modelo y estados para soportarla sin otra migración.

Sin LLM: detectar el comando y gestionar la lista es determinista y
gratis, como la vía rápida de datos.
"""

import re

from app.models import CopilotMemory, db
from app.utils.subscription import (
    AI_MEMORY_LIMITS,
    PLAN_LIMITS,
    is_subscription_active,
)

MAX_ACTIVE_MEMORIES = 50
MAX_CONTENT_CHARS = 300
# Topes del bloque que viaja en el contexto del análisis: la memoria
# orienta, nunca debe desplazar a los datos del negocio en tokens.
BLOCK_MAX_ITEMS = 20
BLOCK_MAX_CHARS = 1200

_COMMAND_PATTERNS = [
    r'^(?:por favor[,\s]+)?recuerda(?:te)?\s+que\s+(.+)$',
    r'^(?:por favor[,\s]+)?recuerda\s*[:\-]\s*(.+)$',
    r'^(?:por favor[,\s]+)?ten(?:me)?\s+en\s+cuenta\s+que\s+(.+)$',
    r'^(?:por favor[,\s]+)?no\s+(?:te\s+)?olvides\s+(?:de\s+|que\s+)?(.+)$',
    r'^(?:por favor[,\s]+)?guarda(?:r)?\s+en\s+tu\s+memoria\s+(?:que\s+)?(.+)$',
    r'^quiero\s+que\s+recuerdes\s+(?:que\s+)?(.+)$',
    r'^anota\s+que\s+(.+)$',
    r'^apunta\s+que\s+(.+)$',
]

_PREFERENCE_RE = re.compile(
    r'\bprefiero\b|\bme gusta\b|\bno me gusta\b|\bme encanta que\b',
    re.IGNORECASE)


def _normalize(content):
    return ' '.join((content or '').split()).strip()


def _dup_key(content):
    return _normalize(content).lower().rstrip('.')


def detect_memory_command(content):
    """Detecta «Recuerda que…» y devuelve el hecho limpio, o None.

    Deliberadamente conservador: las preguntas sobre el pasado
    («¿Recuerdas cuánto vendí ayer?») NO son comandos de memoria.
    """
    if not content:
        return None
    text = _normalize(content)
    if text.startswith('¿'):
        return None
    for pattern in _COMMAND_PATTERNS:
        m = re.match(pattern, text, re.IGNORECASE)
        if not m:
            continue
        fact = _normalize(m.group(1)).strip('"').strip("'").strip()
        if fact.endswith('?') or len(fact) < 4:
            return None
        fact = fact[0].upper() + fact[1:]
        return fact[:MAX_CONTENT_CHARS]
    return None


def limits_for(user):
    """Límites de memoria del usuario según su plan.

    Sin suscripción activa (o vencida más allá de la gracia) mandan
    las reglas de la Prueba Premium: en Orderfox no hay plan «Free»;
    quien no paga está en la prueba. Sus recuerdos solo se inyectan
    cuando el análisis está disponible (con suscripción activa).
    Bajar de plan NUNCA borra recuerdos: solo bloquea crear más y
    recorta el bloque que viaja en el contexto.
    """
    restaurant = getattr(user, 'restaurant', None)
    if restaurant is not None and is_subscription_active(
            restaurant, include_grace_period=True):
        tier = restaurant.plan_type or 'emprendedor'
    else:
        tier = 'trial'
    limits = dict(AI_MEMORY_LIMITS.get(tier, AI_MEMORY_LIMITS['emprendedor']))
    limits['tier'] = tier
    if tier == 'trial':
        limits['plan_name'] = 'Prueba Premium'
    else:
        limits['plan_name'] = PLAN_LIMITS.get(tier, {}).get('name', tier)
    return limits


def memory_enabled(user):
    """Interruptor general de la memoria (Ajustes del Copilot)."""
    return bool(getattr(user, 'copilot_memory_enabled', True))


def _cap_error(limits):
    max_active = (limits or {}).get('max_memories', MAX_ACTIVE_MEMORIES)
    plan_name = (limits or {}).get('plan_name')
    if plan_name:
        return ValueError(
            f'Llegaste al límite de {max_active} recuerdos de tu plan '
            f'{plan_name}. Borra alguno o sube de plan para guardar más.')
    return ValueError(
        f'Ya tienes {max_active} cosas en tu memoria, el máximo. '
        'Borra alguna y vuelve a intentarlo.')


def detect_kind(content):
    """'preference' si suena a gusto («prefiero…»); si no, 'fact'."""
    return 'preference' if _PREFERENCE_RE.search(content or '') else 'fact'


def list_memories(user_id, status='active'):
    return (
        CopilotMemory.query
        .filter_by(user_id=user_id, status=status)
        .order_by(CopilotMemory.created_at.asc(), CopilotMemory.id.asc())
        .all()
    )


def count_active(user_id):
    return CopilotMemory.query.filter_by(
        user_id=user_id, status='active').count()


def get_memory(memory_id, user_id):
    """Memoria propia por id; la de otro usuario es invisible (None)."""
    return CopilotMemory.query.filter_by(id=memory_id, user_id=user_id).first()


def create_memory(user_id, restaurant_id, content, kind='fact',
                  source='explicit', status='active', limits=None,
                  enabled=True):
    """Crea una memoria del usuario. Devuelve (memoria, created).

    Si ya existe una activa con el mismo texto, la devuelve con
    created=False (sin duplicar). Lanza ValueError con un mensaje
    listo para mostrar si el contenido es inválido o se alcanzó el
    tope de memorias activas.
    """
    content = _normalize(content)
    if len(content) < 4:
        raise ValueError(
            'Eso es muy corto para recordarlo: dame un hecho completo.')
    if len(content) > MAX_CONTENT_CHARS:
        raise ValueError(
            f'Ese recuerdo es muy largo ({len(content)} caracteres); '
            f'resúmelo a menos de {MAX_CONTENT_CHARS}.')
    if kind not in ('fact', 'preference'):
        kind = 'fact'
    if status == 'active' and not enabled:
        raise ValueError(
            'Tu memoria está desactivada. Actívala en los Ajustes '
            'del Copilot para que vuelva a guardar recuerdos.')
    if status == 'active':
        key = _dup_key(content)
        for existing in list_memories(user_id):
            if _dup_key(existing.content) == key:
                return existing, False
        max_active = (limits or {}).get(
            'max_memories', MAX_ACTIVE_MEMORIES)
        if count_active(user_id) >= max_active:
            raise _cap_error(limits)
    memory = CopilotMemory(
        user_id=user_id, restaurant_id=restaurant_id, content=content,
        kind=kind, source=source, status=status)
    db.session.add(memory)
    db.session.commit()
    return memory, True


def update_memory(memory_id, user_id, content=None, kind=None):
    memory = get_memory(memory_id, user_id)
    if memory is None:
        return None
    if content is not None:
        content = _normalize(content)
        if len(content) < 4 or len(content) > MAX_CONTENT_CHARS:
            raise ValueError(
                f'El recuerdo debe tener entre 4 y {MAX_CONTENT_CHARS} '
                'caracteres.')
        memory.content = content
    if kind in ('fact', 'preference'):
        memory.kind = kind
    db.session.commit()
    return memory


def delete_memory(memory_id, user_id):
    memory = get_memory(memory_id, user_id)
    if memory is None:
        return False
    db.session.delete(memory)
    db.session.commit()
    return True


def confirm_memory(memory_id, user_id, limits=None):
    """Confirma una propuesta automática (pending → active)."""
    memory = get_memory(memory_id, user_id)
    if memory is None or memory.status != 'pending':
        return None
    max_active = (limits or {}).get('max_memories', MAX_ACTIVE_MEMORIES)
    if count_active(user_id) >= max_active:
        raise _cap_error(limits)
    memory.status = 'active'
    db.session.commit()
    return memory


def dismiss_memory(memory_id, user_id):
    """Descarta una propuesta automática (pending → dismissed)."""
    memory = get_memory(memory_id, user_id)
    if memory is None or memory.status != 'pending':
        return None
    memory.status = 'dismissed'
    db.session.commit()
    return memory


def memory_context_block(user_id, limits=None, enabled=True):
    """Recuerdos activos listos para el contexto del análisis.

    Devuelve una lista de textos (puede ir vacía). Los topes de ítems
    y caracteres protegen el presupuesto de tokens del análisis.
    """
    if not enabled:
        return []
    max_items = (limits or {}).get('context_items', BLOCK_MAX_ITEMS)
    max_chars = (limits or {}).get('context_chars', BLOCK_MAX_CHARS)
    block = []
    total = 0
    for memory in list_memories(user_id):
        if (len(block) >= max_items
                or total + len(memory.content) > max_chars):
            break
        block.append(memory.content)
        total += len(memory.content)
    return block


def serialize(memory):
    return {
        'id': memory.id,
        'content': memory.content,
        'kind': memory.kind,
        'source': memory.source,
        'status': memory.status,
        'created_at': (
            memory.created_at.isoformat() if memory.created_at else None),
        'updated_at': (
            memory.updated_at.isoformat() if memory.updated_at else None),
    }
