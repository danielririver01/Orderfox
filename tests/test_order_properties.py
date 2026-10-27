"""
Tests del panel de propiedades del pedido (`order_properties`).

Dos capas:
- Unitarios puros de `build_order_properties` (sin base de datos): canal,
  prioridad por espera, responsable desde la traza y etiquetas.
- Integración: el fragmento del panel lateral renderiza las propiedades
  con datos reales del pedido.
"""
import json
from datetime import datetime, timedelta, timezone
from types import SimpleNamespace

from app.models import OrderEvent, OrderItem, Table
from app.services.order_properties import build_order_properties


def _order(status='pending', minutes_ago=5, table_name=None, ip=None, items=None):
    return SimpleNamespace(
        status=status,
        created_at=datetime.now(timezone.utc) - timedelta(minutes=minutes_ago),
        ip_address=ip,
        table=SimpleNamespace(name=table_name) if table_name else None,
        items=items or [],
    )


def _item(snapshot):
    return SimpleNamespace(modifiers_snapshot=snapshot)


def _event(actor):
    return {'actor': actor}


class TestChannel:
    def test_qr_con_mesa_e_ip(self):
        props = build_order_properties(_order(table_name='Mesa 4', ip='1.2.3.4'), [])
        assert props['channel'] == 'QR · Mesa 4'

    def test_mesa_sin_ip_es_del_equipo(self):
        props = build_order_properties(_order(table_name='Mesa 4'), [])
        assert props['channel'] == 'Mesa 4'

    def test_sin_mesa_con_ip_es_menu_web(self):
        props = build_order_properties(_order(ip='1.2.3.4'), [])
        assert props['channel'] == 'Menú web'

    def test_sin_mesa_sin_ip_es_mostrador(self):
        props = build_order_properties(_order(), [])
        assert props['channel'] == 'Mostrador'


class TestPriority:
    def test_pendiente_recien_es_normal(self):
        props = build_order_properties(_order(status='pending', minutes_ago=3), [])
        assert props['priority']['level'] == 'normal'

    def test_pendiente_12_min_es_alta(self):
        props = build_order_properties(_order(status='pending', minutes_ago=12), [])
        assert props['priority']['level'] == 'alta'

    def test_pendiente_25_min_es_urgente(self):
        props = build_order_properties(_order(status='pending', minutes_ago=25), [])
        assert props['priority']['level'] == 'urgente'
        assert '25 min' in props['priority']['wait_label']

    def test_confirmado_tiene_mas_aire(self):
        props = build_order_properties(_order(status='confirmed', minutes_ago=20), [])
        assert props['priority']['level'] == 'alta'

    def test_pedido_cerrado_sin_prioridad(self):
        props = build_order_properties(_order(status='delivered', minutes_ago=90), [])
        assert props['priority'] is None


class TestResponsable:
    def test_ultimo_actor_del_equipo(self):
        events = [
            _event({'name': 'laura', 'role_label': 'Mesero'}),
            _event({'name': 'admin', 'role_label': 'Dueño'}),
        ]
        props = build_order_properties(_order(), events)
        assert props['responsable']['name'] == 'admin'
        assert props['responsable']['initials'] == 'AD'

    def test_ignora_cliente_y_sistema(self):
        events = [
            _event({'name': None, 'role_label': 'Cliente'}),
            _event({'name': None, 'role_label': 'Sistema'}),
        ]
        props = build_order_properties(_order(), events)
        assert props['responsable'] is None

    def test_sin_eventos_sin_responsable(self):
        props = build_order_properties(_order(), [])
        assert props['responsable'] is None


class TestTags:
    def test_modificadores_como_etiquetas_sin_duplicados(self):
        items = [
            _item(json.dumps([{'name': 'Sin cebolla'}, {'name': 'Servir ya'}])),
            _item(json.dumps([{'name': 'Sin cebolla'}])),
        ]
        props = build_order_properties(_order(items=items), [])
        assert props['tags'] == ['Sin cebolla', 'Servir ya']

    def test_snapshot_invalido_no_rompe(self):
        props = build_order_properties(_order(items=[_item('no-es-json')]), [])
        assert props['tags'] == []

    def test_snapshot_ya_parseado(self):
        props = build_order_properties(_order(items=[_item([{'name': 'Término medio'}])]), [])
        assert props['tags'] == ['Término medio']


class TestFragmentRender:
    def test_panel_muestra_propiedades_reales(self, client, db, sample_restaurant,
                                               sample_user, sample_order):
        table = Table(restaurant_id=sample_restaurant.id, name='Mesa 4')
        db.session.add(table)
        db.session.flush()
        sample_order.table_id = table.id
        sample_order.ip_address = '1.2.3.4'
        # 25 minutos esperando confirmación -> prioridad urgente
        sample_order.created_at = datetime.now(timezone.utc) - timedelta(minutes=25)

        item = OrderItem(
            order_id=sample_order.id,
            restaurant_id=sample_restaurant.id,
            product_name='Hamburguesa artesanal',
            product_price=28900,
            quantity=1,
            subtotal=28900,
            modifiers_snapshot=json.dumps([{'name': 'Sin cebolla'}]),
        )
        db.session.add(item)
        db.session.add(OrderEvent(
            order_id=sample_order.id,
            actor_id=sample_user.id,
            actor_role='owner',
            event_type='order_created',
        ))
        db.session.commit()

        with client.session_transaction() as sess:
            sess['user_id'] = sample_user.id

        resp = client.get(f'/orders/{sample_order.id}/fragment')
        assert resp.status_code == 200
        html = resp.get_data(as_text=True)
        assert 'Prioridad' in html
        assert 'Urgente' in html
        assert 'QR · Mesa 4' in html
        assert 'Sin cebolla' in html
        assert 'Pendiente' in html  # pago sin registrar
        assert sample_user.username in html  # responsable
