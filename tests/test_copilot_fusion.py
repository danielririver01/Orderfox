"""Fusión Copilot (fase 1): Copilot VZ aprende la verdad de Caja.

Desde la fusión, `build_context` (el análisis de /insights) incluye el
bloque `cash_today` construido con CashRegisterService (base paid_at,
la misma cifra de la pantalla de Caja), y el historial de /insights
muestra en una sola lista las conversaciones de ambos orígenes.

Reglas que estos tests protegen:
- Ventas de hoy = pedidos COBRADOS (paid_at), no pedidos creados.
- Un pedido cancelado nunca suma, aunque tenga método y paid_at.
- Los pendientes por cobrar viajan en el contexto (máx. 10 + conteo).
- El listado de /insights mezcla source 'insights' y 'cash_register';
  el listado del drawer de Caja sigue viendo solo las suyas.
"""
import uuid
from datetime import datetime, timezone


def _order(db, rid, **kw):
    from app.models import Order
    from datetime import timedelta
    defaults = dict(
        restaurant_id=rid,
        order_number=f'F{uuid.uuid4().hex[:8].upper()}',
        customer_name='Cliente Fusión',
        status='delivered',
        total=50000,
        payment_method=None,
        expires_at=datetime.now(timezone.utc) + timedelta(hours=24),
    )
    defaults.update(kw)
    order = Order(**defaults)
    db.session.add(order)
    db.session.commit()
    return order


def _login(client, user):
    with client.session_transaction() as sess:
        sess['user_id'] = user.id


class TestCashTodayInAnalysisContext:
    def test_build_context_includes_paid_at_truth(self, db, sample_restaurant):
        from app.services.insights import data_service
        now = datetime.now(timezone.utc).replace(tzinfo=None)
        rid = sample_restaurant.id

        # Cobrado hoy por nequi → SÍ cuenta (base paid_at).
        _order(db, rid, payment_method='nequi', paid_at=now, total=50000)
        # Cobrado hoy pero CANCELADO → nunca cuenta.
        _order(db, rid, payment_method='cash', paid_at=now,
               total=99999, status='cancelled')
        # Creado hoy sin pagar → NO suma a ventas; aparece como pendiente.
        pending = _order(db, rid, total=20000, status='pending')

        context = data_service.build_context(rid)

        assert 'cash_today' in context
        cash = context['cash_today']
        assert cash['summary']['total_sales'] == 50000
        assert cash['summary']['breakdown']['nequi']['total'] == 50000
        assert cash['summary']['breakdown']['nequi']['orders'] == 1
        assert cash['pending_unpaid_count'] == 1
        assert cash['pending_unpaid'][0]['id'] == pending.id

    def test_cash_today_survives_without_orders(self, db, sample_restaurant):
        from app.services.insights import data_service
        context = data_service.build_context(sample_restaurant.id)
        cash = context['cash_today']
        assert cash['summary']['total_sales'] == 0
        assert cash['pending_unpaid_count'] == 0
        assert cash['pending_unpaid'] == []


class TestUnifiedConversationHistory:
    def test_insights_list_mixes_both_sources(self, client, db, sample_user,
                                              sample_restaurant):
        from app.services.insights import conversation_service as cs
        vz = cs.create_conversation(sample_user.id, sample_restaurant.id,
                                    title='Análisis VZ')
        cash = cs.create_conversation(sample_user.id, sample_restaurant.id,
                                      title='Caja de hoy',
                                      source='cash_register')
        # El historial solo muestra conversaciones que ya empezaron.
        cs.add_message(vz.id, 'user', 'Primer mensaje')
        cs.add_message(cash.id, 'user', 'Primer mensaje')

        _login(client, sample_user)
        resp = client.get('/insights/api/conversations')
        assert resp.status_code == 200
        ids = {c['id'] for c in resp.get_json()['data']}
        assert vz.id in ids
        assert cash.id in ids

    def test_empty_conversation_hidden_until_first_message(
            self, db, sample_user, sample_restaurant):
        # «Nueva conversación» crea un borrador vacío: no debe aparecer
        # como «Análisis sin título» en el historial hasta que el
        # usuario escriba su primer mensaje.
        from app.services.insights import conversation_service as cs
        draft = cs.create_conversation(sample_user.id, sample_restaurant.id)
        cs.create_conversation(sample_user.id, sample_restaurant.id,
                               source='cash_register')
        assert cs.list_conversations(sample_user.id) == []
        assert cs.list_conversations(
            sample_user.id, source=('insights', 'cash_register')) == []
        # El drawer de Caja sí retoma su borrador vacío al abrir.
        assert len(cs.list_conversations(
            sample_user.id, include_empty=True)) == 1
        assert len(cs.list_conversations(
            sample_user.id, source='cash_register',
            include_empty=True)) == 1
        # Y el borrador se sigue reutilizando (no se acumulan).
        assert cs.find_draft(sample_user.id).id == draft.id

        cs.add_message(draft.id, 'user', '¿Cómo van las ventas?')
        listed = cs.list_conversations(sample_user.id)
        assert [c.id for c in listed] == [draft.id]

    def test_cash_drawer_list_stays_scoped(self, client, db, sample_user,
                                           sample_restaurant):
        from app.services.insights import conversation_service as cs
        vz = cs.create_conversation(sample_user.id, sample_restaurant.id,
                                    title='Análisis VZ')
        cash = cs.create_conversation(sample_user.id, sample_restaurant.id,
                                      title='Caja de hoy',
                                      source='cash_register')

        _login(client, sample_user)
        resp = client.get('/cash-register/copilot/conversations')
        assert resp.status_code == 200
        ids = {c['id'] for c in resp.get_json()['data']}
        assert ids == {cash.id}
        assert vz.id not in ids

    def test_list_conversations_accepts_source_tuple(self, db, sample_user,
                                                     sample_restaurant):
        from app.services.insights import conversation_service as cs
        vz = cs.create_conversation(sample_user.id, sample_restaurant.id,
                                    title='Análisis VZ')
        cash = cs.create_conversation(sample_user.id, sample_restaurant.id,
                                      title='Caja de hoy',
                                      source='cash_register')
        cs.add_message(vz.id, 'user', 'Primer mensaje')
        cs.add_message(cash.id, 'user', 'Primer mensaje')

        both = cs.list_conversations(
            sample_user.id, source=('insights', 'cash_register'))
        assert len(both) == 2
        only_vz = cs.list_conversations(sample_user.id)
        assert len(only_vz) == 1


# ── Fase 2: el drawer de Caja delega en el motor único ─────────────────────
# El drawer ya no tiene orquestador propio: sus mensajes los procesa
# message_handler.handle_post_message con cash_period (el periodo que el
# usuario mira en pantalla). Las preguntas simples de plata salen por la
# vía rápida determinista: gratis y con la verdad de caja (paid_at).

import re as _re

import pytest

from app.models import AITokenWallet


@pytest.fixture
def fusion_wallet(db, sample_user):
    wallet = AITokenWallet(
        user_id=sample_user.id, plan_limit=50, plan_tokens=5,
        extra_tokens=0, tokens_used_month=0,
    )
    db.session.add(wallet)
    db.session.commit()
    return wallet


class _LLMCapture:
    """Sustituye llm_service.chat capturando los mensajes del motor."""

    def __init__(self):
        self.calls = []
        self.return_value = '{"text": "Respuesta de prueba", "chart": null}'

    def __call__(self, messages, temperature=0.35, max_tokens=2000, **kwargs):
        self.calls.append(messages)
        return self.return_value


@pytest.fixture
def llm_capture(monkeypatch):
    cap = _LLMCapture()
    monkeypatch.setattr('app.services.insights.llm_service.chat', cap)
    return cap


class _DrawerAuth:
    def _login(self, client, user):
        with client.session_transaction() as sess:
            sess['user_id'] = user.id

    def _csrf_headers(self, client):
        page = client.get('/cash-register/')
        match = _re.search(
            r'name="csrf-token" content="([^"]+)"', page.get_data(as_text=True))
        assert match, 'no se encontró el token CSRF en /cash-register/'
        return {'X-CSRFToken': match.group(1)}

    def _conv_id(self, client):
        resp = client.post('/cash-register/copilot/conversations', json={},
                           headers=self._csrf_headers(client))
        return resp.get_json()['data']['id']

    def _post_message(self, client, cid, payload):
        return client.post(
            f'/cash-register/copilot/conversations/{cid}/messages',
            json=payload, headers=self._csrf_headers(client))


class TestDrawerDelegatesToUnifiedEngine(_DrawerAuth):
    def test_drawer_analysis_receives_cash_period_block(
            self, client, db, sample_user, sample_restaurant,
            fusion_wallet, llm_capture):
        """El análisis desde el drawer lleva el periodo EN PANTALLA al LLM."""
        self._login(client, sample_user)
        cid = self._conv_id(client)
        resp = self._post_message(
            client, cid,
            {'content': '¿Cómo puedo vender más?',
             'period': {'range': 'last_7'}})
        assert resp.status_code == 200
        assert resp.get_json()['type'] == 'analysis'

        assert llm_capture.calls, 'el LLM debió ser invocado'
        system = llm_capture.calls[0][0]['content']
        assert '"cash_period"' in system
        assert '"label": "Últimos 7 días"' in system
        assert '"cash_today"' in system

    def test_drawer_quick_with_method_filter(
            self, client, db, sample_user, sample_restaurant,
            fusion_wallet, llm_capture):
        """'¿cuánto vendí en nequi hoy?' → vía rápida segmentada y gratis."""
        now = datetime.now(timezone.utc).replace(tzinfo=None)
        _order(db, sample_restaurant.id, payment_method='cash',
               paid_at=now, total=25000)
        _order(db, sample_restaurant.id, payment_method='nequi',
               paid_at=now, total=15000)

        self._login(client, sample_user)
        cid = self._conv_id(client)
        resp = self._post_message(
            client, cid,
            {'content': '¿cuánto vendí en nequi hoy?',
             'period': {'range': 'today'}})
        assert resp.status_code == 200
        body = resp.get_json()
        assert body['type'] == 'quick'
        assert '$15.000' in body['content']
        assert '$40.000' not in body['content']
        assert body['metadata']['filter']['methods'] == ['nequi']
        assert body['metadata']['credits_used'] == 0
        assert not llm_capture.calls
        wallet = AITokenWallet.query.filter_by(
            user_id=sample_user.id).first()
        assert wallet.plan_tokens == 5

    def test_drawer_engine_never_blocks_on_empty_business(
            self, client, db, sample_user, sample_restaurant,
            fusion_wallet, llm_capture):
        """Negocio sin ventas: el drawer espejea la pantalla ($0), no un
        estado vacío de onboarding — el cajero está viendo su caja."""
        self._login(client, sample_user)
        cid = self._conv_id(client)
        resp = self._post_message(
            client, cid,
            {'content': '¿Cuánto vendí hoy?', 'period': {'range': 'today'}})
        assert resp.status_code == 200
        body = resp.get_json()
        assert body['type'] == 'quick'
        assert '$0' in body['content']


class TestQuickMoneyTruthUnit:
    def test_handle_quick_sales_today_paid_at_and_pending(
            self, db, sample_restaurant):
        from app.services.insights import data_service
        rid = sample_restaurant.id
        now = datetime.now(timezone.utc).replace(tzinfo=None)
        _order(db, rid, payment_method='cash', paid_at=now, total=10000)
        _order(db, rid, total=70000, status='pending')

        result = data_service.handle_quick(rid, 'sales_today')
        assert '$10.000' in result['text']
        assert '70.000' not in result['text'].split('por cobrar')[0]
        assert result['pending_count'] == 1
        assert 'por cobrar' in result['text']
        # Con pendientes, el resultado NO se trata como vacío.
        assert data_service.is_empty_quick_result(result) is False

    def test_handle_quick_methods_filter(self, db, sample_restaurant):
        from app.services.insights import data_service
        rid = sample_restaurant.id
        now = datetime.now(timezone.utc).replace(tzinfo=None)
        _order(db, rid, payment_method='cash', paid_at=now, total=25000)
        _order(db, rid, payment_method='nequi', paid_at=now, total=15000)

        result = data_service.handle_quick(
            rid, 'sales_today', methods=['nequi'])
        assert result['summary']['total'] == 15000
        assert result['filter']['label'] == 'Nequi'

    def test_payment_methods_are_not_foreign_restaurants(self):
        """'ventas de nequi' NO es un restaurante ajeno: el guard de
        alcance no debe bloquear preguntas de caja con métodos de pago."""
        from app.services.insights import classifier
        for text in ('analiza mis ventas de nequi',
                     '¿cuánto vendí de tarjeta esta semana?',
                     'ventas de daviplata de ayer'):
            assert classifier.is_foreign_restaurant_query(
                text, 'Mi Restaurante', 'mi-restaurante') is False, text
        # Un restaurante ajeno de verdad sigue bloqueado.
        assert classifier.is_foreign_restaurant_query(
            '¿cuántas ventas hizo KFC el mes pasado?',
            'Mi Restaurante', 'mi-restaurante') is True

    def test_old_cash_engine_retired(self):
        """handle_cash_message ya no existe: un solo motor de chat."""
        from app.services import cash_register_copilot
        assert not hasattr(cash_register_copilot, 'handle_cash_message')
        assert hasattr(cash_register_copilot, 'build_cash_context')


# ── Búsqueda web: solo contexto externo, jamás datos del negocio ──────────
# Regresión raíz: el handler buscaba en internet TODA pregunta de análisis
# (la compuerta is_web_search_query existía pero nadie la llamaba) y el
# modelo citaba la basura resultante —un post de Instagram— como fuente
# de "Analiza mis ventas del último mes", teniendo los datos del negocio.

class TestWebSearchGate:
    def test_own_business_questions_never_search(self):
        from app.services.insights.web_search import is_web_search_query
        for q in [
            'Analiza mis ventas del último mes',
            '¿cuánto vendí hoy?',
            '¿cuáles son mis pedidos de ayer?',
            '¿qué productos tengo en mi menú?',
            'dame consejos para vender más',
            '¿cómo va mi caja esta semana?',
        ]:
            assert is_web_search_query(q) is False, q

    def test_external_questions_do_search(self):
        from app.services.insights.web_search import is_web_search_query
        for q in [
            '¿a cómo está el kilo de pollo?',
            '¿cuánto cuesta el kilo de queso en Colombia?',
            '¿qué tendencias gastronómicas hay en 2026?',
            '¿cómo está la inflación en Colombia?',
        ]:
            assert is_web_search_query(q) is True, q


class TestWebSearchWiring(_DrawerAuth):
    def _mock_search(self, monkeypatch, results):
        calls = []
        monkeypatch.setattr(
            'app.services.insights.web_search.check_and_reset_monthly_counter',
            lambda restaurant: True)
        monkeypatch.setattr(
            'app.services.insights.web_search.search',
            lambda query, max_results=3: calls.append(query) or results)
        return calls

    def test_own_sales_analysis_does_not_call_web_search(
            self, client, db, sample_user, sample_restaurant,
            fusion_wallet, llm_capture, monkeypatch):
        """La frase reportada: análisis propio sin buscar en internet."""
        calls = self._mock_search(monkeypatch, [
            {'title': 'Post de Instagram', 'url': 'https://instagram.com/p/x',
             'content': 'basura'}])
        self._login(client, sample_user)
        cid = self._conv_id(client)
        resp = self._post_message(
            client, cid,
            {'content': 'Analiza mis ventas del último mes',
             'period': {'range': 'last_30'}})
        assert resp.status_code == 200
        body = resp.get_json()
        assert body['type'] == 'analysis'
        assert calls == [], 'no debió buscar en internet'
        assert not body.get('sources')

    def test_market_price_question_does_search(
            self, client, db, sample_user, sample_restaurant,
            fusion_wallet, llm_capture, monkeypatch):
        """Precio de mercado: la búsqueda sí se enciende y cita fuentes."""
        calls = self._mock_search(monkeypatch, [
            {'title': 'DANE-SIPSA', 'url': 'https://www.dane.gov.co/sipsa',
             'content': 'Boletín de precios mayoristas'}])
        self._login(client, sample_user)
        cid = self._conv_id(client)
        resp = self._post_message(
            client, cid,
            {'content': '¿a cómo está el kilo de pollo en la plaza mayorista?',
             'period': {'range': 'today'}})
        assert resp.status_code == 200
        body = resp.get_json()
        assert body['type'] == 'analysis'
        assert len(calls) == 1
        urls = [src['url'] for src in body.get('sources') or []]
        assert any('dane.gov.co' in u for u in urls)
