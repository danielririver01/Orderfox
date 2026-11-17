"""VLZ-62: radicación privada, trazable e idempotente en pedidos marketplace."""

from importlib import import_module

import pytest
import sqlalchemy as sa
from alembic.migration import MigrationContext
from alembic.operations import Operations
from flask_jwt_extended import create_access_token

from app.models import Customer, Order, OrderEvent, OrderItem, SupportRequest
from app.services import marketplace_support_service as support

BODY = {'reason': 'Producto faltante', 'description': 'Faltó un producto del pedido.'}
KEY = 'case-48a7'


@pytest.fixture
def purchase(db, sample_order):
    customer = Customer(name='Compradora', phone='3000000001')
    other = Customer(name='Otro cliente', phone='3000000002')
    db.session.add_all([customer, other])
    db.session.flush()
    sample_order.customer_id = customer.id
    sample_order.channel = 'marketplace'
    sample_order.status = 'delivered'
    db.session.commit()
    return sample_order, customer, other


def _path(order_id):
    return f'/api/v1/marketplace/orders/{order_id}/support-requests'


def _headers(customer, key=KEY):
    token = create_access_token(identity=f'customer:{customer.id}', additional_claims={'actor': 'customer'})
    return {'Authorization': f'Bearer {token}', 'Idempotency-Key': key}


def test_customer_can_open_only_own_marketplace_order_from_history(client, db, purchase):
    order, customer, other = purchase
    list_url = '/api/v1/marketplace/orders'
    detail_url = f'{list_url}/{order.id}'

    assert client.get(list_url).status_code == 401
    assert client.get(detail_url).status_code == 401
    assert client.get(list_url, headers=_headers(other)).get_json()['data']['orders'] == []
    assert client.get(detail_url, headers=_headers(other)).status_code == 404

    response = client.get(list_url, headers=_headers(customer))
    assert response.status_code == 200
    assert response.cache_control.no_store
    data = response.get_json()['data']
    assert data['next_cursor'] is None
    assert len(data['orders']) == 1
    summary = data['orders'][0]
    assert summary['id'] == order.id
    assert summary['order_number'] == order.order_number
    assert summary['store_id'] == order.restaurant_id
    assert summary['store_name'] == order.restaurant.name
    assert summary['status'] == 'delivered'
    assert 'customer_phone' not in summary
    assert 'delivery_address_snapshot' not in summary
    assert client.get(detail_url, headers=_headers(customer)).get_json()['data'] == summary

    support_url = _path(summary['id'])
    registered = client.post(support_url, json=BODY, headers=_headers(customer))
    assert registered.status_code == 201
    radicado = registered.get_json()['data']
    replay = client.post(support_url, json=BODY, headers=_headers(customer))
    assert replay.status_code == 200
    assert replay.get_json()['data']['id'] == radicado['id']
    assert client.get(support_url, headers=_headers(customer)).get_json()['data'] == [radicado]

    order.channel = 'qr'
    db.session.commit()
    assert client.get(list_url, headers=_headers(customer)).get_json()['data']['orders'] == []
    assert client.get(detail_url, headers=_headers(customer)).status_code == 404


def test_customer_order_history_paginates_without_repeating_orders(client, db, purchase):
    order, customer, _ = purchase
    db.session.add_all([
        Order(restaurant_id=order.restaurant_id, customer_id=customer.id,
              channel='marketplace', order_number=f'M-{index}', status='pending', total=1000)
        for index in range(20)
    ])
    db.session.commit()
    url = '/api/v1/marketplace/orders'
    first = client.get(url, headers=_headers(customer)).get_json()['data']
    assert len(first['orders']) == 20
    assert first['next_cursor'] == first['orders'][-1]['id']
    second = client.get(f"{url}?before_id={first['next_cursor']}",
                        headers=_headers(customer)).get_json()['data']
    assert [item['id'] for item in second['orders']] == [order.id]
    assert second['next_cursor'] is None
    assert client.get(f'{url}?before_id=0', headers=_headers(customer)).status_code == 400
    assert client.get(f'{url}?before_id=abc', headers=_headers(customer)).status_code == 400


def test_order_history_includes_total_and_null_image_without_catalog_product(client, db, purchase):
    order, customer, _ = purchase
    db.session.add(OrderItem(
        order_id=order.id, restaurant_id=order.restaurant_id,
        product_name='Producto sin catálogo', product_price=1000, quantity=1, subtotal=1000,
    ))
    db.session.commit()
    summary = client.get('/api/v1/marketplace/orders', headers=_headers(customer)).get_json()['data']['orders'][0]
    assert summary['total'] == order.total
    assert summary['items'] == [{'name': 'Producto sin catálogo', 'quantity': 1, 'image_url': None}]


def test_customer_order_history_contract_is_private(client):
    spec = client.get('/api/v1/marketplace/openapi.json').get_json()
    assert spec['paths']['/orders']['get']['security'] == [{'BearerAuth': []}]
    assert spec['paths']['/orders/{order_id}']['get']['security'] == [{'BearerAuth': []}]
    assert 'CustomerOrder' in spec['components']['schemas']
    order_schema = spec['components']['schemas']['CustomerOrder']
    # store_id es aditivo: permite repetir la compra en la ficha del comercio.
    assert order_schema['properties']['store_id']['type'] == 'integer'
    assert 'store_id' in order_schema['required']
    # total e image_url alimentan el historial visible (Pedidos).
    assert order_schema['properties']['total']['type'] == 'integer'
    assert 'total' in order_schema['required']
    item_props = order_schema['properties']['items']['items']['properties']
    assert item_props['image_url']['nullable'] is True


def test_create_and_list_owned_case_with_private_order_evidence(client, db, purchase):
    order, customer, _ = purchase
    event = OrderEvent(order_id=order.id, event_type='status_changed',
                       event_data={'private_delivery_code': '1234'})
    db.session.add(event)
    db.session.commit()
    url = _path(order.id)
    headers = _headers(customer)
    assert client.get(url, headers=headers).get_json()['data'] == []

    response = client.post(url, json=BODY, headers=headers)
    assert response.status_code == 201
    assert response.cache_control.no_store
    case = response.get_json()['data']
    assert case == {
        'id': case['id'], 'order_id': order.id, 'status': 'open', **BODY,
        'created_at': case['created_at'],
    }
    assert case['created_at'].endswith('+00:00')
    record = db.session.get(SupportRequest, case['id'])
    assert record.customer_id == customer.id
    assert record.evidence == {
        'order_status': 'delivered',
        'order_created_at': order.created_at.isoformat(),
        'events': [{'type': 'status_changed', 'at': event.created_at.isoformat()}],
    }

    order.status = 'cancelled'
    db.session.commit()
    replay = client.post(url, json=BODY, headers=headers)
    assert replay.status_code == 200
    assert replay.get_json()['data'] == case
    assert record.evidence['order_status'] == 'delivered'
    listing = client.get(url, headers=headers)
    assert listing.get_json()['data'] == [case]
    assert listing.cache_control.no_store


def test_requires_active_customer_and_hides_foreign_legacy_and_missing_orders(client, db, purchase, sample_user):
    order, customer, other = purchase
    url = _path(order.id)
    user_token = create_access_token(identity=str(sample_user.id), additional_claims={'actor': 'user'})
    unauthorized = ({}, {'Authorization': f'Bearer {user_token}'})
    for headers in unauthorized:
        assert client.get(url, headers=headers).status_code == 401
        assert client.post(url, json=BODY, headers=headers).status_code == 401

    foreign = client.get(url, headers=_headers(other))
    assert foreign.status_code == client.get(_path(order.id + 999), headers=_headers(customer)).status_code == 404
    foreign_post = client.post(url, json=BODY, headers=_headers(other))
    assert foreign_post.status_code == 404
    assert foreign.get_json() == foreign_post.get_json()

    order.channel = 'qr'
    db.session.commit()
    assert client.get(url, headers=_headers(customer)).status_code == 404
    assert client.post(url, json=BODY, headers=_headers(customer)).status_code == 404

    customer.is_active = False
    db.session.commit()
    assert client.get(url, headers=_headers(customer)).status_code == 401
    assert client.post(url, json=BODY, headers=_headers(customer)).status_code == 401
    assert SupportRequest.query.count() == 0


@pytest.mark.parametrize(('key', 'body'), [
    ('', BODY),
    ('invalid,key', BODY),
    ('k' * 65, BODY),
    (KEY, ['lista']),
    (KEY, {'reason': 'motivo'}),
    (KEY, {'reason': '   ', 'description': 'texto'}),
    (KEY, {'reason': 'r' * 121, 'description': 'texto'}),
    (KEY, {'reason': 'motivo', 'description': 'd' * 2001}),
    (KEY, {'reason': 'motivo', 'description': 'texto\x00'}),
    (KEY, {'reason': 'motivo', 'description': 10}),
    (KEY, {**BODY, 'evidence': {'order_status': 'cancelled'}}),
])
def test_rejects_invalid_case_without_insert(client, db, purchase, key, body):
    order, customer, _ = purchase
    assert client.post(_path(order.id), json=body, headers=_headers(customer, key)).status_code == 400
    assert SupportRequest.query.count() == 0


def test_reused_key_cannot_change_case_but_distinct_case_is_allowed(client, db, purchase):
    order, customer, _ = purchase
    url = _path(order.id)
    headers = _headers(customer)
    first = client.post(url, json=BODY, headers=headers)
    assert first.status_code == 201
    changed = {**BODY, 'description': 'Otra incidencia'}
    assert client.post(url, json=changed, headers=headers).status_code == 409
    assert client.post(url, json=changed, headers=_headers(customer, 'another-case')).status_code == 201
    assert len(client.get(url, headers=headers).get_json()['data']) == 2
    assert db.session.get(SupportRequest, first.get_json()['data']['id']).description == BODY['description']


def test_insert_collision_replays_existing_case(client, db, purchase, monkeypatch):
    order, customer, _ = purchase
    url = _path(order.id)
    headers = _headers(customer)
    first = client.post(url, json=BODY, headers=headers)
    assert first.status_code == 201
    original_lookup = support._existing_case

    def missed_first_lookup(*_):
        monkeypatch.setattr(support, '_existing_case', original_lookup)

    monkeypatch.setattr(support, '_existing_case', missed_first_lookup)
    replay = client.post(url, json=BODY, headers=headers)
    assert replay.status_code == 200
    assert replay.get_json() == first.get_json()
    assert SupportRequest.query.count() == 1


def test_head_does_not_create_case(client, db, purchase):
    order, customer, _ = purchase
    assert client.head(_path(order.id), json=BODY, headers=_headers(customer)).status_code == 200
    assert SupportRequest.query.count() == 0


def test_archived_order_case_remains_accessible_only_to_author(client, db, purchase):
    order, customer, other = purchase
    url = _path(order.id)
    headers = _headers(customer)
    response = client.post(url, json=BODY, headers=headers)
    assert response.status_code == 201
    db.session.delete(order)
    db.session.commit()

    assert client.get(url, headers=headers).get_json()['data'] == [response.get_json()['data']]
    assert client.post(url, json=BODY, headers=headers).status_code == 200
    assert client.post(url, json=BODY, headers=_headers(customer, 'new-case')).status_code == 404
    assert client.get(url, headers=_headers(other)).status_code == 404


def test_support_contract_requires_customer_bearer_and_idempotency_key(client):
    spec = client.get('/api/v1/marketplace/openapi.json').get_json()
    methods = spec['paths']['/orders/{order_id}/support-requests']
    assert methods['get']['security'] == methods['post']['security'] == [{'BearerAuth': []}]
    assert methods['post']['parameters'][0]['name'] == 'Idempotency-Key'
    assert methods['post']['parameters'][0]['required'] is True
    assert 'MarketplaceSupportRequest' in spec['components']['schemas']


def test_additive_migration_creates_and_drops_only_support_requests():
    migration = import_module('migrations.versions.8f6a7b8c9d0e_marketplace_support_requests')
    engine = sa.create_engine('sqlite:///:memory:')
    metadata = sa.MetaData()
    for table in ('orders', 'customers'):
        sa.Table(table, metadata, sa.Column('id', sa.Integer, primary_key=True))
    with engine.begin() as connection:
        connection.exec_driver_sql('PRAGMA foreign_keys = ON')
        metadata.create_all(connection)
        with Operations.context(MigrationContext.configure(connection)):
            migration.upgrade()
            inspector = sa.inspect(connection)
            assert set(inspector.get_table_names()) == {'orders', 'customers', 'support_requests'}
            assert inspector.get_unique_constraints('support_requests')[0]['column_names'] == [
                'original_order_id', 'customer_id', 'idempotency_key',
            ]
            assert {fk['referred_table'] for fk in inspector.get_foreign_keys('support_requests')} == {
                'orders', 'customers',
            }
            connection.exec_driver_sql('INSERT INTO orders (id) VALUES (1)')
            connection.exec_driver_sql('INSERT INTO customers (id) VALUES (1)')
            connection.exec_driver_sql(
                "INSERT INTO support_requests (order_id, original_order_id, customer_id, idempotency_key, "
                "reason, description, evidence) VALUES (1, 1, 1, 'key', 'motivo', 'texto', '{}')"
            )
            connection.exec_driver_sql('DELETE FROM orders WHERE id = 1')
            assert connection.exec_driver_sql(
                'SELECT order_id, original_order_id FROM support_requests'
            ).one() == (None, 1)
            migration.downgrade()
        assert set(sa.inspect(connection).get_table_names()) == {'orders', 'customers'}
