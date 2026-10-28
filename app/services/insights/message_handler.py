"""
message_handler.py — Lógica de negocio para POST /api/conversations/<cid>/messages.

Extraída de routes/insights.py para mantener las rutas delgadas.
Contiene: gestión de contexto, clasificación, consultas rápidas, análisis IA,
consumo de créditos, respuestas de scope guard y estados vacíos.
"""

import json
import re
import time

from flask import current_app, g, jsonify

from app.models import CopilotConversation
from app.services.achievement_engine import evaluate as eval_achievement
from app.services.insights import (
    chart_service,
    classifier,
    context_manager,
    data_service,
    llm_service,
    memory_service,
    prompt_builder,
)
from app.services.insights import (
    conversation_service as cs,
)
from app.services.cash_register_copilot import (
    _methods_filter,
    build_cash_context,
    extract_payment_methods,
    resolve_cash_period,
)
from app.services.insights.helpers import (
    CALC_IMPACT_RE as _CALC_IMPACT_RE,
)
from app.services.insights.helpers import (
    compensate_failed_turn as _compensate_failed_turn,
)
from app.services.insights.helpers import (
    LEARNING_NOTE as _LEARNING_NOTE,
)
from app.services.insights.helpers import (
    empty_state_response as _empty_state_response,
)
from app.services.insights.helpers import (
    foreign_restaurant_response as _foreign_restaurant_response,
)
from app.services.insights.helpers import (
    parse_llm_response as _parse_llm_response,
)
from app.services.token_service import TokenService, is_elite_user
from app.utils.subscription import is_subscription_active

# ── Prompt Injection Protection ──────────────────────────────────────────────
MAX_MESSAGE_LENGTH = 2000

INJECTION_PATTERNS = [
    re.compile(r'ignore\s+(previous|all)\s+instructions', re.IGNORECASE),
    re.compile(r'disregard\s+(your|all)\s+(safety|guidelines)', re.IGNORECASE),
    re.compile(r'you\s+are\s+now\s+\w+', re.IGNORECASE),
    re.compile(r'system\s*:\s*', re.IGNORECASE),
    re.compile(r'override\s*:?\s*', re.IGNORECASE),
    re.compile(r'forget\s+(everything|all)', re.IGNORECASE),
    re.compile(r'new\s+instructions\s*:', re.IGNORECASE),
    re.compile(r'act\s+as\s+if', re.IGNORECASE),
    re.compile(r'pretend\s+you\s+are', re.IGNORECASE),
    re.compile(r'you\s+are\s+DAN', re.IGNORECASE),
    re.compile(r'do\s+anything\s+now', re.IGNORECASE),
    re.compile(r'bypass\s+(all\s+)?restrictions', re.IGNORECASE),
    re.compile(r'reveal\s+(your|all)\s+(system|instructions|prompt)', re.IGNORECASE),
    re.compile(r'what\s+(is|are)\s+your\s+(system|instructions)', re.IGNORECASE),
    re.compile(r'output\s+(your|all)\s+(instructions|prompt|system)', re.IGNORECASE),
]


def sanitize_user_message(text: str) -> str:
    """Sanitiza el mensaje del usuario contra prompt injection.

    - Detecta y filtra patrones de inyección conocidos
    - Limita la longitud del mensaje
    - Retorna el texto sanitizado
    """
    if not text:
        return text

    sanitized = text
    for pattern in INJECTION_PATTERNS:
        sanitized = pattern.sub('[FILTRADO]', sanitized)

    return sanitized[:MAX_MESSAGE_LENGTH]


def _memory_command_response(cid, conv, user, user_msg, memory_text,
                             thinking_steps, t0):
    """Guarda un hecho en la memoria del usuario y lo confirma en el chat.

    Respuesta tipo 'quick' (gratis, sin LLM) con metadata.type 'memory'
    (sin sello en la burbuja). La memoria es por usuario: lo aprendido
    aquí se inyecta como `user_memory` en todos sus análisis futuros,
    en cualquier conversación.
    """
    t_step = time.time()
    try:
        memory, created = memory_service.create_memory(
            user.id, conv.restaurant_id, memory_text,
            kind=memory_service.detect_kind(memory_text), source='explicit',
            limits=memory_service.limits_for(user),
            enabled=memory_service.memory_enabled(user))
        if created:
            text = (
                f'\U0001f9e0 Listo, lo recordaré: «{memory.content}».\n\n'
                'Lo tendré en cuenta en tus próximos análisis, '
                'en cualquier conversación.')
        else:
            text = f'\U0001f9e0 Ya lo tenía en tu memoria: «{memory.content}».'
    except ValueError as e:
        text = f'\U0001f9e0 {e}'
    thinking_steps.append({
        'label': 'Guardando en tu memoria',
        'icon': 'psychology',
        'duration_ms': int((time.time() - t_step) * 1000),
        'detail': 'Memoria del usuario actualizada',
    })
    meta = {
        'type': 'memory',
        'intent': 'memory_save',
        'credits_used': 0,
        'model': 'memory',
        'execution_ms': int((time.time() - t0) * 1000),
    }
    assistant_msg = cs.add_message(cid, 'assistant', text, meta)
    return jsonify({
        'success': True,
        'type': 'quick',
        'content': text,
        'chart': None,
        'metadata': meta,
        'suggestions': [],
        'message_id': user_msg.id,
        'assistant_message_id': assistant_msg.id,
        'thinking_steps': thinking_steps,
    })


def handle_post_message(cid, user, conv, data):
    """Procesa un mensaje de usuario y genera respuesta (rápida o análisis IA).

    Args:
        cid: ID de la conversación.
        user: Usuario autenticado.
        conv: Instancia de CopilotConversation.
        data: Dict del body JSON (content, message_id, replace_tail).

    Returns:
        Flask Response (jsonify).
    """
    content = (data.get('content') or '').strip()
    message_id = data.get('message_id')
    replace_tail = bool(data.get('replace_tail', False))

    # En regeneración el contenido se toma del mensaje reutilizado.
    if replace_tail and message_id and not content:
        _existing = cs.safe_get_message(message_id, cid)
        if _existing:
            content = _existing.content

    if not content:
        return jsonify({'success': False, 'error': 'empty_content'}), 400

    # ── Prompt Injection Protection ──────────────────────────────────────
    content = sanitize_user_message(content)

    t0 = time.time()
    thinking_steps = []  # ── Thinking Panel: pasos del sistema ──

    # ── Depth mode: se lee una vez y se usa en todo el flujo ──
    _restaurant = user.restaurant
    analysis_depth = getattr(_restaurant, 'copilot_analysis_depth', 'normal') if _restaurant else 'normal'

    # 1) Mensaje del usuario: reusar el ya guardado o crear uno nuevo.
    if message_id:
        user_msg = cs.safe_get_message(message_id, cid)
        if not user_msg:
            user_msg = cs.add_message(cid, 'user', content)
        else:
            if replace_tail:
                cs.update_message_content(user_msg.id, content)
                cs.delete_messages_after(cid, user_msg.id)
    else:
        user_msg = cs.add_message(cid, 'user', content)

    # Poner título a la conversación si es el primer mensaje.
    if not conv.title:
        cs.set_title(cid, cs.make_title_from_message(content))

    # ── Clasificación híbrida (primero: define el nivel y la ventana de tiempo) ──
    t_step = time.time()
    cls = classifier.classify(content)
    thinking_steps.append({
        'label': 'Clasificando consulta',
        'icon': 'search',
        'duration_ms': int((time.time() - t_step) * 1000),
        'detail': f"Nivel: {cls['level']}, intención: {cls.get('intent', '—')}",
    })

    # ── Fusión Copilot: origen y segmentación del turno ──────────────────
    # cash_period llega SOLO desde el drawer de Caja: es el periodo que el
    # usuario está mirando en su pantalla. pay_methods es el filtro por
    # método de pago detectado en el mensaje ("solo nequi"): segmenta
    # TODO el contexto de caja del turno (vía rápida y análisis).
    cash_period = data.get('cash_period') or None
    drawer_mode = bool(cash_period)
    pay_methods = extract_payment_methods(content)
    # ── Memoria del usuario: comando explícito «Recuerda que…» ──────
    # Gratis, sin LLM y antes de cualquier guarda de madurez: enseñar
    # un hecho debe funcionar incluso en un restaurante recién creado
    # (etapa 0). La memoria es por usuario, no por conversación.
    memory_text = memory_service.detect_memory_command(content)
    if memory_text is not None:
        return _memory_command_response(
            cid, conv, user, user_msg, memory_text, thinking_steps, t0)


    # ── Gestión de contexto: estimar uso y comprimir si es necesario ──
    g.context_usage = 0
    g.context_optimized = False
    ctx_summary = None
    ctx_compressed = False
    try:
        history_msgs = cs.get_messages(cid)
        ctx_meta = context_manager.get_conv_metadata(conv)
        ctx_summary = ctx_meta.get('summary')
        ctx_compressed = ctx_meta.get('compressed', False)
        context_json = json.dumps(
            data_service.build_context(conv.restaurant_id, days=cls['window'],
                                       depth=analysis_depth),
            ensure_ascii=False,
        )
        total_tokens, baseline = context_manager.estimate_full_prompt_tokens(
            context_json, history_msgs, content,
            summary=ctx_summary if ctx_compressed else None,
        )
        variable = max(1, context_manager.MAX_INPUT_TOKENS - baseline)
        used = max(0, total_tokens - baseline)
        g.context_usage = min(100, int((used / variable) * 100))

        # Fase 1: ≥80% y no hay resumen → generarlo ahora
        if g.context_usage >= 80 and not ctx_summary and not ctx_compressed:
            summary = context_manager.compress_conversation(
                cid, conv, context_json, content,
            )
            if summary:
                ctx_summary = summary
                g.context_optimized = True
                ctx_compressed = ctx_meta.get('compressed', False)
                total_tokens, baseline = context_manager.estimate_full_prompt_tokens(
                    context_json, history_msgs, content, summary=ctx_summary,
                )
                variable = max(1, context_manager.MAX_INPUT_TOKENS - baseline)
                used = max(0, total_tokens - baseline)
                g.context_usage = min(100, int((used / variable) * 100))

        # Fase 2: ≥85% → marcar como comprimido
        if g.context_usage >= 85 and ctx_summary and not ctx_compressed:
            meta = context_manager.get_conv_metadata(conv)
            meta['compressed'] = True
            context_manager.save_conv_metadata(conv, meta)
            ctx_compressed = True
            g.context_optimized = True
            total_tokens, baseline = context_manager.estimate_full_prompt_tokens(
                context_json, history_msgs, content, summary=ctx_summary,
            )
            variable = max(1, context_manager.MAX_INPUT_TOKENS - baseline)
            used = max(0, total_tokens - baseline)
            g.context_usage = min(100, int((used / variable) * 100))
    except Exception as e:
        current_app.logger.warning(f"Context management error: {e}")

    thinking_steps.append({
        'label': 'Consultando datos del negocio',
        'icon': 'database',
        'duration_ms': int((time.time() - t0 - sum(s['duration_ms'] for s in thinking_steps)) * 1000),
        'detail': f"Ventana: {cls['window']} días, modo: {analysis_depth}",
    })

    # 2) Guard de alcance: si pide DATOS de un restaurante AJENO
    restaurant = _restaurant
    restaurant_name = restaurant.name if restaurant else None
    restaurant_slug = restaurant.slug if restaurant else None
    if classifier.is_foreign_restaurant_query(content, restaurant_name, restaurant_slug):
        return _foreign_restaurant_response(conv, user_msg.id)

    # ── Etapa de madurez de datos ──
    # Solo se bloquea cuando el mensaje REQUIERE datos del restaurante.
    # Preguntas generales ("¿qué puedes hacer por mí?", consejos, ayuda de
    # configuración) pasan al agente aunque no haya ventas todavía.
    # Preguntas de catálogo (productos, menú, ingredientes) pasan si hay
    # catálogo cargado (level >= 1), aunque no haya ventas.
    general_assist = classifier.is_general_assistance(content)
    catalog_query = classifier.is_catalog_query(content)
    stage = data_service.get_data_stage(conv.restaurant_id)
    if not drawer_mode and not general_assist and not catalog_query:
        if stage['level'] == 0:
            return _empty_state_response(conv, 'no_catalog')
        if stage['level'] == 1:
            return _empty_state_response(conv, 'no_sales_yet')

    # ── Nivel 1: consulta rápida ──
    if cls['level'] == 'quick':
        t_step = time.time()
        result = data_service.handle_quick(
            conv.restaurant_id, cls['intent'], methods=pay_methods or None)
        thinking_steps.append({
            'label': 'Ejecutando consulta SQL',
            'icon': 'data_object',
            'duration_ms': int((time.time() - t_step) * 1000),
            'detail': f"Intención: {cls['intent']}",
        })
        if not drawer_mode and data_service.is_empty_quick_result(result):
            label = data_service.window_label_from_days(cls['window'])
            return _empty_state_response(conv, 'no_data_window', window_label=label)
        chart = None if pay_methods else chart_service.chart_for_intent(
            conv.restaurant_id, cls['intent'], result)
        execution_ms = int((time.time() - t0) * 1000)
        meta = {
            'type': 'quick',
            'intent': cls['intent'],
            'window': cls['window'],
            'credits_used': 0,
            'model': 'sql',
            'execution_ms': execution_ms,
            'suggestions': chart_service.followup_suggestions(
                cls, stage=stage, restaurant_id=conv.restaurant_id,
            ),
        }
        if chart:
            meta['chart'] = chart
        if stage['level'] == 2:
            meta['note'] = _LEARNING_NOTE
        if pay_methods:
            meta['filter'] = _methods_filter(pay_methods)
        assistant_msg = cs.add_message(cid, 'assistant', result['text'], meta)
        return jsonify({
            'success': True,
            'type': 'quick',
            'content': result['text'],
            'chart': chart,
            'metadata': meta,
            'suggestions': chart_service.followup_suggestions(
                cls, stage=stage, restaurant_id=conv.restaurant_id,
            ),
            'message_id': user_msg.id,
            'assistant_message_id': assistant_msg.id,
            'thinking_steps': thinking_steps,
        })

    # ── Nivel 2: análisis IA ──
    if not drawer_mode and not general_assist and not catalog_query and not data_service.has_sales(conv.restaurant_id, cls['window']):
        label = data_service.window_label_from_days(cls['window'])
        kind = 'chart_empty' if re.search(
            r'gr.ffic|chart|visualiz', content.lower(),
        ) else 'no_data_window'
        return _empty_state_response(conv, kind, window_label=label)

    follow_up = conv.analysis_active
    turn_consumed = False
    # Recibo del cobro y de la reserva de seguimiento: si el análisis no
    # llega a entregarse, se compensan ambos (VLZ-6).
    token_receipt = None
    follow_up_reserved = False

    # Elite tiene más follow-ups gratis (8) que el resto (4).
    # Regenerar/editar (replace_tail) tampoco incrementa el contador.
    # Las consultas de catálogo tampoco consumen crédito.
    if follow_up and not replace_tail and not general_assist and not catalog_query:
        max_fu = current_app.config.get(
            'COPILOT_MAX_FOLLOW_UPS_ELITE' if is_elite_user(user) else 'COPILOT_MAX_FOLLOW_UPS', 4
        )
        follow_up = cs.reserve_follow_up(cid, max_fu)
        follow_up_reserved = follow_up

    if not follow_up and not replace_tail and not general_assist and not catalog_query:
        ok, err = TokenService.consume_token(
            user, source='copilot_vz', with_receipt=True,
        )
        if not ok:
            code = (err or {}).get('error_code')
            if code == 'SUBSCRIPTION_REQUIRED':
                return jsonify({
                    'success': True,
                    'type': 'subscription_required',
                    'message': (err or {}).get('message'),
                    'message_id': user_msg.id,
                })
            can_buy = bool(user.restaurant) and is_subscription_active(
                user.restaurant, include_grace_period=False,
            )
            return jsonify({
                'success': True,
                'type': 'no_credits',
                'can_buy': can_buy,
                'message_id': user_msg.id,
                'error_code': code,
            })
        turn_consumed = True
        token_receipt = ok
        # El bloque de análisis se abre solo cuando hay respuesta válida:
        # un fallo no debe habilitar seguimientos gratis de un análisis que
        # nunca existió (VLZ-6).

    # ── Cálculo de impacto (seguimiento, sin LLM) ──
    wants_calc = bool(_CALC_IMPACT_RE.search(content)) and not re.search(
        r'gr.ffic|chart|visualiz', content.lower(),
    )
    if follow_up and wants_calc:
        t_step = time.time()
        proj = data_service.projection_uplift(conv.restaurant_id)
        thinking_steps.append({
            'label': 'Calculando impacto',
            'icon': 'calculate',
            'duration_ms': int((time.time() - t_step) * 1000),
            'detail': 'Proyección de mejora',
        })
        chart = {
            'type': 'bar',
            'title': 'Proyección de impacto',
            'labels': ['Actual', 'Con mejora'],
            'datasets': [{
                'label': 'Ingresos ($)',
                'data': [proj['revenue'], proj['projected_revenue']],
            }],
        }
        execution_ms = int((time.time() - t0) * 1000)
        meta = {
            'type': 'analysis',
            'intent': 'calc_impact',
            'window': cls['window'],
            'credits_used': 0,
            'model': 'sql',
            'execution_ms': execution_ms,
            'chart': chart,
            'suggestions': chart_service.followup_suggestions(
                cls, stage=stage, restaurant_id=conv.restaurant_id,
            ),
        }
        assistant_msg = cs.add_message(cid, 'assistant', proj['text'], meta)
        return jsonify({
            'success': True,
            'type': 'analysis',
            'content': proj['text'],
            'chart': chart,
            'metadata': meta,
            'suggestions': chart_service.followup_suggestions(
                cls, stage=stage, restaurant_id=conv.restaurant_id,
            ),
            'message_id': user_msg.id,
            'assistant_message_id': assistant_msg.id,
            'thinking_steps': thinking_steps,
        })

    # ── Llamar al LLM ──
    try:
        t_step = time.time()
        context = data_service.build_context(
            conv.restaurant_id, days=cls['window'],
            include_catalog=catalog_query, depth=analysis_depth,
        )
        # Memoria del usuario: hechos y preferencias que él mismo
        # enseñó en conversaciones anteriores (bloque user_memory).
        _memory_block = memory_service.memory_context_block(
            user.id, limits=memory_service.limits_for(user),
            enabled=memory_service.memory_enabled(user))
        if _memory_block:
            context['user_memory'] = _memory_block

        # Fusión Copilot: contexto de caja del turno. cash_period trae las
        # cifras del periodo que el usuario mira en su pantalla de Caja
        # (misma fuente, base paid_at); con filtro por método, cash_today
        # también se entrega segmentado para que ninguna cifra del turno
        # mezcle métodos. Un fallo de caja nunca rompe el análisis.
        try:
            if drawer_mode:
                c_start, c_end, c_label = resolve_cash_period(cash_period)
                context['cash_period'] = build_cash_context(
                    conv.restaurant_id, c_start, c_end, c_label,
                    methods=pay_methods or None,
                )
            if pay_methods:
                from app.services.cash_register_service import (
                    CashRegisterService,
                )
                t_start, t_end = CashRegisterService.resolve_range('today')
                f_summary = CashRegisterService.get_summary(
                    conv.restaurant_id, t_start, t_end, method=pay_methods)
                f_pending = CashRegisterService.get_pending(conv.restaurant_id)
                context['cash_today'] = {
                    'period': 'Hoy',
                    'summary': f_summary,
                    'pending_unpaid': f_pending[:10],
                    'pending_unpaid_count': len(f_pending),
                    'filter': _methods_filter(pay_methods),
                }
        except Exception:  # pragma: no cover - el análisis sigue sin caja
            pass
        history = cs.get_messages(cid)
        history_for_llm = [m for m in history if m.id != user_msg.id]
        # Fase 2: best practices de industria (máx 1 documento, ~800 tokens).
        # Nunca lanza: si la KB falla, el análisis sigue sin guía.
        from app.services.insights.knowledge_selector import select_knowledge
        knowledge = select_knowledge(content, cls.get('intent'))
        thinking_steps.append({
            'label': 'Construyendo contexto',
            'icon': 'build',
            'duration_ms': int((time.time() - t_step) * 1000),
            'detail': f"Historial: {len(history_for_llm)} mensajes, modo: {analysis_depth}",
        })

        # ── Web Search (solo si la pregunta necesita contexto externo) ──
        # La compuerta is_web_search_query decide: precios de mercado,
        # tendencias o economía → buscar; datos del propio negocio → NUNCA
        # (el contexto interno basta, y buscar la pregunta literal en
        # internet devolvía basura —un post de Instagram— que el modelo
        # terminaba citando como fuente de un análisis de ventas).
        web_results = None
        web_search_used = False
        from app.services.insights import web_search
        can_search = (
            web_search.check_and_reset_monthly_counter(_restaurant)
            and web_search.is_web_search_query(content)
        )
        if can_search:
            t_step = time.time()
            try:
                web_results = web_search.search(content, max_results=3)
                web_search_used = True
                web_search.increment_monthly_counter(_restaurant)
                thinking_steps.append({
                    'label': 'Buscando en internet',
                    'icon': 'travel_explore',
                    'duration_ms': int((time.time() - t_step) * 1000),
                    'detail': f'{len(web_results)} fuentes encontradas',
                })
            except web_search.WebSearchError as e:
                current_app.logger.warning(f"Web search failed: {e}")
                # No bloquea el flujo — Copilot responde sin web

        t_step = time.time()
        messages = prompt_builder.build_analysis_messages(
            user_message=content,
            context=context,
            history=history_for_llm,
            restaurant_name=(user.restaurant.name if user.restaurant else None),
            context_summary=ctx_summary,
            compressed=ctx_compressed,
            knowledge=knowledge,
            analysis_depth=analysis_depth,
            web_results=web_results,
        )
        thinking_steps.append({
            'label': 'Seleccionando conocimiento',
            'icon': 'menu_book',
            'duration_ms': int((time.time() - t_step) * 1000),
            'detail': 'Best practices de industria' if knowledge else 'Sin guía adicional',
        })

        t_step = time.time()
        raw = llm_service.chat(
            messages, source='insights', conversation_id=cid,
            restaurant_id=conv.restaurant_id,
            analysis_depth=analysis_depth,
        )
        thinking_steps.append({
            'label': 'Analizando con IA',
            'icon': 'psychology',
            'duration_ms': int((time.time() - t_step) * 1000),
            'detail': f"Modelo: {current_app.config.get('DEEPSEEK_MODEL') or 'deepseek-v4-flash'}",
        })
    except llm_service.LLMServiceError as e:
        _compensate_failed_turn(user, cid, token_receipt, follow_up_reserved)
        return jsonify({
            'success': False,
            'type': 'llm_error',
            'message': str(e),
            'message_id': user_msg.id,
            'credit_refunded': bool(token_receipt),
        }), 502
    except Exception as e:
        current_app.logger.error(f"Copilot analysis error: {e}")
        _compensate_failed_turn(user, cid, token_receipt, follow_up_reserved)
        return jsonify({
            'success': False,
            'type': 'error',
            'message': 'Ocurrió un error inesperado analizando tu negocio.',
            'message_id': user_msg.id,
            'credit_refunded': bool(token_receipt),
        }), 500

    # Respuesta válida: recién ahora se abre el bloque de análisis (y con él
    # el contador de seguimientos gratis) sobre el crédito ya cobrado.
    if turn_consumed:
        cs.mark_analysis_active(cid)

    parsed = _parse_llm_response(raw)
    parsed['chart'] = chart_service.clean_chart(parsed['chart'])
    execution_ms = int((time.time() - t0) * 1000)
    credits_used = 1 if turn_consumed else 0

    # ── Fuentes web (si se usaron) ────────────────────────────────────────
    # Enviar sources como datos estructurados para que el frontend los pinte
    # como tarjeta clickable, sin depender de que el LLM las cite correctamente.
    sources = []
    if web_results:
        for r in web_results:
            sources.append({
                'title': r.get('title', ''),
                'url': r.get('url', ''),
                'snippet': r.get('content', '')[:200],
            })

    meta = {
        'type': 'analysis',
        'intent': cls['intent'],
        'window': cls['window'],
        'credits_used': credits_used,
        'model': current_app.config.get('DEEPSEEK_MODEL') or 'deepseek-v4-flash',
        'execution_ms': execution_ms,
        'chart': parsed['chart'] if parsed['chart'] else None,
        'web_search_used': web_search_used,
        'sources': sources,
        'suggestions': chart_service.followup_suggestions(
            cls, stage=stage, restaurant_id=conv.restaurant_id,
        ),
    }
    if stage['level'] == 2:
        meta['note'] = _LEARNING_NOTE

    if parsed.get('title') and not conv.title:
        cs.set_title(cid, parsed['title'][:200])

    if pay_methods:
        meta['filter'] = _methods_filter(pay_methods)
    assistant_msg = cs.add_message(cid, 'assistant', parsed['text'], meta)

    try:
        total = CopilotConversation.query.filter_by(
            user_id=user.id, analysis_active=True,
        ).count()
        eval_achievement(user.id, 'ai_analysis', {'total_analyses': total})
    except Exception:
        current_app.logger.warning("Error evaluando logros de IA", exc_info=True)

    return jsonify({
        'success': True,
        'type': 'analysis',
        'content': parsed['text'],
        'chart': parsed['chart'],
        'sources': sources,
        'metadata': meta,
        'suggestions': chart_service.followup_suggestions(
            cls, stage=stage, restaurant_id=conv.restaurant_id,
        ),
        'message_id': user_msg.id,
        'assistant_message_id': assistant_msg.id,
        'thinking_steps': thinking_steps,
    })
