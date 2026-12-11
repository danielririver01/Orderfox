"""Contratos del menú público: variantes, precios e integridad del pedido."""
import json

import pytest

from app.models import Modifier, Order, OrderItem


def _post(client, restaurant, cart, token, **kwargs):
    return client.post('/menu/api/order', json={
        'restaurant_id': restaurant.id, 'cart': cart,
        'customer_name': 'Cliente de prueba', 'customer_phone': '3000000000',
        'checkout_token': token, **kwargs,
    })


def test_variants_quantities_totals_and_idempotent_replay(
        client, db, sample_restaurant, sample_product, checkout_ready, monkeypatch):
    monkeypatch.setattr('app.routes.public.notify_new_order', lambda *_: None)
    mods = [Modifier(restaurant_id=sample_restaurant.id, product_id=sample_product.id,
                     name='Queso', extra_price=1000),
            Modifier(restaurant_id=sample_restaurant.id, product_id=sample_product.id,
                     name='Tocineta', extra_price=2000)]
    db.session.add_all(mods)
    db.session.commit()
    cart = [{'product_id': sample_product.id, 'quantity': 2, 'extras': [{'id': mods[0].id}]},
            {'product_id': sample_product.id, 'quantity': 3, 'extras': [{'id': mods[1].id}]},
            {'product_id': sample_product.id, 'quantity': 1, 'extras': []}]
    total = 2 * 6000 + 3 * 7000 + 5000
    with checkout_ready() as token:
        response = _post(client, sample_restaurant, cart, token, total=total, idempotency_key='variantes-1')
        replay = _post(client, sample_restaurant, cart, token, total=total, idempotency_key='variantes-1')
    assert response.status_code == replay.status_code == 200
    data, again = response.get_json(), replay.get_json()
    assert data['total'] == again['total'] == total
    assert data['items'] == again['items']
    assert data['items'] == [
        {'name': sample_product.name, 'qty': 2, 'extras': ['Queso']},
        {'name': sample_product.name, 'qty': 3, 'extras': ['Tocineta']},
        {'name': sample_product.name, 'qty': 1, 'extras': []},
    ]
    assert Order.query.count() == 1
    items = OrderItem.query.order_by(OrderItem.id).all()
    assert [(x.quantity, x.subtotal) for x in items] == [(2, 12000), (3, 21000), (1, 5000)]
    assert [[m['name'] for m in json.loads(x.modifiers_snapshot)] for x in items] == [['Queso'], ['Tocineta'], []]


def test_legacy_dictionary_is_still_accepted(client, db, sample_restaurant, sample_product, checkout_ready, monkeypatch):
    monkeypatch.setattr('app.routes.public.notify_new_order', lambda *_: None)
    with checkout_ready() as token:
        response = _post(client, sample_restaurant, {str(sample_product.id): {'quantity': 2, 'extras': []}}, token)
    assert response.status_code == 200
    assert response.get_json()['total'] == 10000


@pytest.mark.parametrize('quantity', [0, -1, 100, 1.5, True, '2', None])
def test_invalid_quantities_never_create_orders(client, db, sample_restaurant, sample_product, checkout_ready, quantity):
    with checkout_ready() as token:
        res = _post(client, sample_restaurant, [{'product_id': sample_product.id, 'quantity': quantity, 'extras': []}], token)
    assert res.status_code == 400
    assert Order.query.count() == 0


@pytest.mark.parametrize('kind', ['missing_product', 'bad_modifier', 'duplicate_modifier', 'sold_out', 'stale_total'])
def test_invalid_cart_is_rejected_atomically(client, db, sample_restaurant, sample_product, checkout_ready, kind):
    mod = Modifier(restaurant_id=sample_restaurant.id, product_id=sample_product.id, name='Extra', extra_price=1000)
    db.session.add(mod)
    db.session.commit()
    line = {'product_id': sample_product.id, 'quantity': 1, 'extras': []}
    lines = [line]
    total = 5000
    if kind == 'missing_product':
        lines.append({'product_id': 999999, 'quantity': 1, 'extras': []})
    elif kind == 'bad_modifier':
        line['extras'] = [{'id': 999999}]
    elif kind == 'duplicate_modifier':
        line['extras'] = [{'id': mod.id}, {'id': mod.id}]
    elif kind == 'sold_out':
        sample_product.is_sold_out = True
        db.session.commit()
    elif kind == 'stale_total':
        total = 1
    with checkout_ready() as token:
        response = _post(client, sample_restaurant, lines, token, total=total)
    assert response.status_code == 400
    assert Order.query.count() == 0
    assert OrderItem.query.count() == 0


def test_checkout_rejects_table_from_another_restaurant(client, db, sample_restaurant,
                                                         sample_product, checkout_ready):
    from app.models import Restaurant, Table
    other = Restaurant(name='Otro comercio ficticio', slug='otro-comercio-aislado',
                       whatsapp_phone='0000000000', is_active=True, is_open=True)
    db.session.add(other)
    db.session.flush()
    table = Table(restaurant_id=other.id, name='Mesa ajena', qr_code='foreign-table-test')
    db.session.add(table)
    db.session.commit()
    with checkout_ready() as token:
        response = _post(client, sample_restaurant,
                         [{'product_id': sample_product.id, 'quantity': 1, 'extras': []}],
                         token, total=5000, table_id=table.id)
    assert response.status_code == 400
    assert Order.query.count() == 0
    assert OrderItem.query.count() == 0
