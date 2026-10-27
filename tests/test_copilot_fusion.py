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

        _login(client, sample_user)
        resp = client.get('/insights/api/conversations')
        assert resp.status_code == 200
        ids = {c['id'] for c in resp.get_json()['data']}
        assert vz.id in ids
        assert cash.id in ids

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
        cs.create_conversation(sample_user.id, sample_restaurant.id,
                               title='Análisis VZ')
        cs.create_conversation(sample_user.id, sample_restaurant.id,
                               title='Caja de hoy', source='cash_register')

        both = cs.list_conversations(
            sample_user.id, source=('insights', 'cash_register'))
        assert len(both) == 2
        only_vz = cs.list_conversations(sample_user.id)
        assert len(only_vz) == 1
