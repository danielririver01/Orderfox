"""VLZ-57 P1: carrito de una tienda — validación, totales y umbral de domicilio.

Cubre las reglas de TARIFAS-V1 que el servidor debe garantizar por sí mismo:
precios del catálogo (nunca del cliente), domicilio gratis desde $40.000 en
productos, y los códigos de error del contrato (§4.1 del handoff).
"""
import pytest

from app.models import (
    Category,
    Customer,
    CustomerAddress,
    DeliveryZone,
    Modifier,
    Product,
    Restaurant,
)
from app.services.marketplace_cart_service import (
    FREE_DELIVERY_THRESHOLD,
    SERVICE_FEE,
    apply_delivery_rules,
    build_quote,
    validate_and_price,
)

STORE_POINT = 'POINT(-75.57 6.25)'
NEAR_POINT = 'POINT(-75.57 6.259)'   # ~1 km → zona de promesa
FAR_POINT = 'POINT(-75.57 6.34)'     # ~10 km → zona extendida


# ─────────────────────────────── helpers ────────────────────────────────

def _store(name='Ramen House', location=STORE_POINT, **kwargs):
    defaults = {
        'name': name, 'slug': name.lower().replace(' ', '-'),
        'whatsapp_phone': '3000000000',
        'marketplace_enabled': True, 'marketplace_status': 'approved', 'is_open': True,
    }
    defaults.update(kwargs)
    store = Restaurant(**defaults)
    if location is not None:
        store.location = location
    return store


def _product(store, name='Ramen', price=12000, **kwargs):
    category = Category(restaurant_id=store.id, name=f'Cat {name}', sort_order=1, is_active=True)
    product = Product(
        restaurant_id=store.id, category=category, name=name, price=price,
        is_active=kwargs.pop('is_active', True),
    )
    return product


def _modifier(product, name='Huevo', extra_price=1500, **kwargs):
    return Modifier(
        restaurant_id=product.restaurant_id, product=product, name=name,
        extra_price=extra_price, is_active=kwargs.pop('is_active', True),
    )


def _customer(name='María Gómez'):
    return Customer(name=name, phone='+573001112233')


def _cart(db, *, store=None, quantity=1, with_modifier=True, price=12000, **store_kwargs):
    """Carrito de una línea ya persistido. Devuelve (store, product, modifier).

    `**store_kwargs` se pasan a `_store` para crear la tienda con los rasgos
    del caso (cerrada, sin geometría, con zona, etc.).
    """
    store = store or _store(**store_kwargs)
    db.session.add(store)
    db.session.flush()
    product = _product(store, price=price)
    db.session.add(product)
    db.session.flush()
    modifier = _modifier(product) if with_modifier else None
    if modifier is not None:
        db.session.add(modifier)
    db.session.commit()
    return store, product, modifier


def _item(product, quantity=2, modifier=None):
    return {
        'product_id': product.id,
        'quantity': quantity,
        'modifier_ids': [modifier.id] if modifier is not None else [],
    }


# ───────────────────────── validate_and_price ───────────────────────────

def test_valoriza_con_catalogo_y_suma_modificadores_por_unidad(db):
    store, product, modifier = _cart(db=db, quantity=1)
    lines, subtotal, error = validate_and_price(store, [_item(product, 2, modifier)])

    assert error is None
    assert subtotal == (12000 + 1500) * 2
    assert lines[0].unit_price == 13500
    assert lines[0].subtotal == 27000
    assert lines[0].modifiers[0]['price'] == 1500


def test_ignora_los_precios_que_envia_el_cliente(db):
    store, product, _ = _cart(db=db, quantity=1)
    manipulado = {
        'product_id': product.id, 'quantity': 2, 'price': 1,
        'unit_price': 1, 'subtotal': 2, 'modifier_ids': [],
    }

    lines, subtotal, error = validate_and_price(store, [manipulado])

    assert error is None
    assert lines[0].unit_price == 12000
    assert subtotal == 24000


def test_carrito_vacio_o_sin_lista(db):
    store, _, _ = _cart(db=db, quantity=1)

    for items in ([], None, 'ramen'):
        _, subtotal, error = validate_and_price(store, items)
        assert error.code == 'CART_EMPTY'
        assert error.status == 400
        assert subtotal == 0


def test_demasiadas_lineas(db):
    store, product, _ = _cart(db=db, quantity=1)
    items = [{'product_id': product.id + i, 'quantity': 1} for i in range(51)]

    _, _, error = validate_and_price(store, items)

    assert error.code == 'CART_TOO_LARGE'


@pytest.mark.parametrize('quantity', [0, -1, 2.5, '2', True, 100])
def test_quantity_invalida(db, quantity):
    store, product, _ = _cart(db=db, quantity=1)

    _, _, error = validate_and_price(store, [{'product_id': product.id, 'quantity': quantity}])

    assert error.code == 'INVALID_ITEM'
    assert error.status == 400


def test_linea_duplicada_se_rechaza(db):
    store, product, modifier = _cart(db=db, quantity=1)
    item = _item(product, 1, modifier)

    _, _, error = validate_and_price(store, [item, dict(item)])

    assert error.code == 'INVALID_ITEM'
    assert 'duplicada' in error.message.lower()


def test_producto_de_otra_tienda(db):
    store, _, _ = _cart(db=db, quantity=1)
    otra = _store(name='Otra Tienda')
    db.session.add(otra)
    db.session.flush()
    otra_product = _product(otra, name='Ceviche', price=20000)
    db.session.add(otra_product)
    db.session.commit()

    _, _, error = validate_and_price(store, [{'product_id': otra_product.id, 'quantity': 1}])

    assert error.code == 'CART_STORE_MISMATCH'
    assert error.status == 400


def test_producto_inactivo_o_inexistente(db):
    store, product, _ = _cart(db=db, quantity=1)
    product.is_active = False
    db.session.commit()

    for product_id in (product.id, 999999):
        _, _, error = validate_and_price(store, [{'product_id': product_id, 'quantity': 1}])
        assert error.code == 'INVALID_ITEM'


def test_producto_agotado_se_rechaza(db):
    # Agotado sigue visible en el menú, pero hoy no se puede pedir: el carrito
    # debe frenarlo, no solo el catálogo.
    store, product, _ = _cart(db=db, quantity=1)
    product.is_sold_out = True
    db.session.commit()

    _, _, error = validate_and_price(store, [{'product_id': product.id, 'quantity': 1}])

    assert error.code == 'INVALID_ITEM'
    assert error.status == 400
    assert 'agotado' in error.message.lower()


def test_build_quote_rechaza_producto_agotado(db):
    store, product, _ = _cart(db=db, quantity=1, with_modifier=False, price=10000)
    customer = _customer()
    db.session.add(customer)
    product.is_sold_out = True
    db.session.commit()

    data, error = build_quote(store, customer, {
        'items': [{'product_id': product.id, 'quantity': 1}],
        'delivery': {'lat': 6.259, 'lng': -75.57},
    })

    assert data is None
    assert error.code == 'INVALID_ITEM'


def test_modificador_de_otro_producto(db):
    store, product, _ = _cart(db=db, quantity=1)
    otro = _product(store, name='Gyoza', price=8000)
    db.session.add(otro)
    db.session.flush()
    ajeno = _modifier(otro, name='Salsa', extra_price=500)
    db.session.add(ajeno)
    db.session.commit()

    _, _, error = validate_and_price(
        store, [{'product_id': product.id, 'quantity': 1, 'modifier_ids': [ajeno.id]}])

    assert error.code == 'INVALID_MODIFIER'


def test_modificador_repetido_se_rechaza(db):
    store, product, modifier = _cart(db=db, quantity=1)

    _, _, error = validate_and_price(store, [{
        'product_id': product.id, 'quantity': 1,
        'modifier_ids': [modifier.id, modifier.id],
    }])

    assert error.code == 'INVALID_MODIFIER'


# ──────────────────────── apply_delivery_rules ──────────────────────────

def _quote(delivery_fee=5000, zone='promise', distance_km=1.3):
    return {'zone': zone, 'distance_km': distance_km, 'delivery_fee': delivery_fee,
            'eta_min': 35, 'currency': 'COP'}


def test_umbral_exacto_de_domicilio_gratis():
    exacto = apply_delivery_rules(FREE_DELIVERY_THRESHOLD, _quote())
    justo_abajo = apply_delivery_rules(FREE_DELIVERY_THRESHOLD - 1, _quote())

    assert exacto['free_delivery'] is True
    assert exacto['charged_delivery_fee'] == 0
    assert exacto['quoted_delivery_fee'] == 5000
    assert justo_abajo['free_delivery'] is False
    assert justo_abajo['charged_delivery_fee'] == 5000


def test_umbral_tambien_aplica_en_zona_extendida():
    block = apply_delivery_rules(FREE_DELIVERY_THRESHOLD, _quote(delivery_fee=16400, zone='extended'))

    assert block['zone'] == 'extended'
    assert block['charged_delivery_fee'] == 0
    assert block['quoted_delivery_fee'] == 16400


# ───────────────────────────── build_quote ──────────────────────────────

def test_build_quote_total_con_domicilio(db):
    store, product, modifier = _cart(db=db, quantity=1)
    customer = _customer()
    db.session.add(customer)
    db.session.commit()

    data, error = build_quote(store, customer, {
        'items': [_item(product, 2, modifier)],
        'delivery': {'lat': 6.259, 'lng': -75.57},
    })

    assert error is None
    assert data['subtotal'] == 27000
    assert data['delivery']['zone'] == 'promise'
    assert data['delivery']['charged_delivery_fee'] == data['delivery']['quoted_delivery_fee']
    assert data['delivery']['free_delivery'] is False
    assert data['service_fee'] == SERVICE_FEE == 0
    assert data['total'] == 27000 + data['delivery']['charged_delivery_fee']
    assert data['currency'] == 'COP'
    assert data['store'] == {'id': store.id, 'name': store.name, 'is_open': True}


def test_build_quote_domicilio_gratis_desde_umbral(db):
    store, product, _ = _cart(db=db, quantity=1, with_modifier=False, price=20000)
    customer = _customer()
    db.session.add(customer)
    db.session.commit()

    data, error = build_quote(store, customer, {
        'items': [{'product_id': product.id, 'quantity': 2}],
        'delivery': {'lat': 6.259, 'lng': -75.57},
    })

    assert error is None
    assert data['subtotal'] == 40000
    assert data['delivery']['free_delivery'] is True
    assert data['delivery']['charged_delivery_fee'] == 0
    assert data['delivery']['quoted_delivery_fee'] > 0
    assert data['total'] == 40000


def test_build_quote_zona_extendida_cobra_completo(db):
    store, product, _ = _cart(db=db, quantity=1, with_modifier=False, price=10000)
    customer = _customer()
    db.session.add(customer)
    db.session.commit()

    data, error = build_quote(store, customer, {
        'items': [{'product_id': product.id, 'quantity': 1}],
        'delivery': {'lat': 6.34, 'lng': -75.57},
    })

    assert error is None
    assert data['delivery']['zone'] == 'extended'
    assert data['delivery']['charged_delivery_fee'] >= 6500
    assert data['total'] == 10000 + data['delivery']['charged_delivery_fee']


def test_build_quote_usa_direccion_del_cliente(db):
    store, product, _ = _cart(db=db, quantity=1, with_modifier=False, price=10000)
    customer = _customer()
    db.session.add(customer)
    db.session.flush()
    address = CustomerAddress(
        customer_id=customer.id, label='Casa', address='Calle 1 #2-3',
        location=NEAR_POINT,
    )
    db.session.add(address)
    db.session.commit()

    data, error = build_quote(store, customer, {
        'items': [{'product_id': product.id, 'quantity': 1}],
        'delivery': {'address_id': address.id},
    })

    assert error is None
    assert data['delivery']['zone'] == 'promise'


def test_build_quote_direccion_de_otro_cliente(db):
    store, product, _ = _cart(db=db, quantity=1, with_modifier=False, price=10000)
    dueno = _customer('Dueño')
    intruso = _customer('Intruso')
    db.session.add_all([dueno, intruso])
    db.session.flush()
    address = CustomerAddress(
        customer_id=dueno.id, label='Casa', address='Calle 1 #2-3', location=NEAR_POINT)
    db.session.add(address)
    db.session.commit()

    _, error = build_quote(store, intruso, {
        'items': [{'product_id': product.id, 'quantity': 1}],
        'delivery': {'address_id': address.id},
    })

    assert error.code == 'ADDRESS_NOT_FOUND'
    assert error.status == 404


def test_build_quote_sin_delivery(db):
    store, product, _ = _cart(db=db, quantity=1, with_modifier=False, price=10000)
    customer = _customer()
    db.session.add(customer)
    db.session.commit()

    _, error = build_quote(store, customer, {
        'items': [{'product_id': product.id, 'quantity': 1}]})

    assert error.code == 'DELIVERY_REQUIRED'
    assert error.status == 400


def test_build_quote_coordenadas_invalidas(db):
    store, product, _ = _cart(db=db, quantity=1, with_modifier=False, price=10000)
    customer = _customer()
    db.session.add(customer)
    db.session.commit()

    for delivery in ({'lat': 'norte', 'lng': 1}, {'lat': 120, 'lng': -75.57},
                     {'lat': None, 'lng': -75.57}):
        _, error = build_quote(store, customer, {
            'items': [{'product_id': product.id, 'quantity': 1}],
            'delivery': delivery,
        })
        assert error.code in ('INVALID_COORDINATES', 'DELIVERY_REQUIRED')
        assert error.status == 400


def test_build_quote_tienda_cerrada(db):
    store, product, _ = _cart(db=db, quantity=1, with_modifier=False, price=10000,
                              is_open=False)
    customer = _customer()
    db.session.add(customer)
    db.session.commit()

    _, error = build_quote(store, customer, {
        'items': [{'product_id': product.id, 'quantity': 1}],
        'delivery': {'lat': 6.259, 'lng': -75.57},
    })

    assert error.code == 'STORE_CLOSED'
    assert error.status == 409


def test_build_quote_tienda_no_aprobada(db):
    store, product, _ = _cart(db=db, quantity=1, with_modifier=False, price=10000,
                              marketplace_status='pending')
    customer = _customer()
    db.session.add(customer)
    db.session.commit()

    _, error = build_quote(store, customer, {
        'items': [{'product_id': product.id, 'quantity': 1}],
        'delivery': {'lat': 6.259, 'lng': -75.57},
    })

    assert error.code == 'STORE_NOT_FOUND'
    assert error.status == 404


def test_build_quote_tienda_sin_geometria(db):
    store, product, _ = _cart(db=db, location=None, quantity=1, with_modifier=False, price=10000)
    customer = _customer()
    db.session.add(customer)
    db.session.commit()

    _, error = build_quote(store, customer, {
        'items': [{'product_id': product.id, 'quantity': 1}],
        'delivery': {'lat': 6.259, 'lng': -75.57},
    })

    assert error.code == 'STORE_LOCATION_MISSING'
    assert error.status == 422


def test_build_quote_minimo_de_la_zona(db):
    zone = DeliveryZone(city='Riosucio', name='Centro', polygon='POLYGON((0 0, 1 0, 1 1, 0 0))',
                        base_fee=5000, min_order=30000, is_active=True)
    db.session.add(zone)
    db.session.flush()
    store, product, _ = _cart(db=db, zone_id=zone.id, quantity=1, with_modifier=False, price=10000)
    customer = _customer()
    db.session.add(customer)
    db.session.commit()

    _, error = build_quote(store, customer, {
        'items': [{'product_id': product.id, 'quantity': 2}],
        'delivery': {'lat': 6.259, 'lng': -75.57},
    })

    assert error.code == 'MIN_ORDER_NOT_MET'
    assert error.status == 400

    data, error = build_quote(store, customer, {
        'items': [{'product_id': product.id, 'quantity': 3}],
        'delivery': {'lat': 6.259, 'lng': -75.57},
    })
    assert error is None
    assert data['subtotal'] == 30000


def test_build_quote_rechaza_carrito_vacio_antes_de_cotizar(db):
    store, _, _ = _cart(db=db, quantity=1, with_modifier=False, price=10000)
    customer = _customer()
    db.session.add(customer)
    db.session.commit()

    data, error = build_quote(store, customer, {'items': [], 'delivery': {'lat': 6.259, 'lng': -75.57}})

    assert data is None
    assert error.code == 'CART_EMPTY'
