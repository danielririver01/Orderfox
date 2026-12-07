"""VLZ-61 [2.3]: comisión congelada, `marketplace_fee` y preferencia al comercio.

Los casos de dinero se derivan de TARIFAS-V1 (ejemplo A y umbral de $40.000),
no de la implementación. La preferencia no llama a Mercado Pago: solo valida
el payload que consumirá el cobro real de VLZ-59 [2.4].
"""
import uuid
from datetime import datetime, timedelta, timezone
from decimal import Decimal

import pytest
from flask_jwt_extended import create_access_token

from app.models import (
    Category,
    CommissionRule,
    Customer,
    MarketplaceCategory,
    MarketplaceOperatingVersion,
    Order,
    OrderItem,
    Product,
    Restaurant,
    RestaurantMarketplaceCategory,
)
from app.services.marketplace_commission_service import (
    CommissionError,
    apply_snapshot,
    compute_snapshot,
    resolve_rule,
    snapshot_for_quote,
)
from app.services.marketplace_preference_service import (
    PreferenceError,
    build_preference,
)

QUOTE_URL = '/api/v1/marketplace/cart/quote'
ORDER_URL = '/api/v1/marketplace/orders'
STORE_POINT = 'POINT(-75.57 6.25)'
NEAR = {'lat': 6.259, 'lng': -75.57}          # ~1 km → promesa, 1,5 km en redondeo
TARIFFS = {
    'promise': {'base_cop': 5000, 'included_meters': 2000, 'per_started_km_cop': 700},
    'extended': {'base_cop': 6500, 'included_meters': 2000, 'per_started_km_cop': 900},
}


# ─────────────────────────────── helpers ────────────────────────────────

def _config(db, *, percent='12.00', supermarket_percent=None, incentive=10, rules=True):
    category = MarketplaceCategory(name='Supermercado', slug='super-' + uuid.uuid4().hex[:8])
    db.session.add(category)
    db.session.flush()
    configuration = MarketplaceOperatingVersion(
        city='Riosucio', version='v-' + uuid.uuid4().hex[:8], manifest_sha256='a' * 64,
        manifest='{}', zone_id=None, supermarket_category_id=category.id,
        free_delivery_threshold_cop=40000, minimum_products_cop=10000,
        incentive_percent_of_commission=incentive, staged_by=1,
        staged_at=datetime.now(timezone.utc),
    )
    db.session.add(configuration)
    db.session.flush()
    if rules:
        db.session.add(CommissionRule(configuration_id=configuration.id, scope='global',
                                      scope_id=None, percent=Decimal(percent), version=1))
    if supermarket_percent is not None:
        db.session.add(CommissionRule(
            configuration_id=configuration.id, scope='marketplace_category',
            scope_id=category.id, percent=Decimal(supermarket_percent), version=1))
    db.session.commit()
    return configuration, category


def _store(db, *, categories=(), restaurant_percent=None, configuration=None):
    store = Restaurant(name='Ramen House', slug='ramen-' + uuid.uuid4().hex[:8],
                       whatsapp_phone='3000000000', marketplace_enabled=True,
                       marketplace_status='approved', is_open=True, location=STORE_POINT)
    db.session.add(store)
    db.session.flush()
    for category in categories:
        db.session.add(RestaurantMarketplaceCategory(
            restaurant_id=store.id, category_id=category.id))
    if restaurant_percent is not None:
        db.session.add(CommissionRule(configuration_id=configuration.id, scope='restaurant',
                                      scope_id=store.id,
                                      percent=Decimal(restaurant_percent), version=1))
    db.session.commit()
    return store


def _quote(configuration_id, *, subtotal=100000, charged=0):
    return {'subtotal': subtotal, 'delivery': {
        'charged_delivery_fee': charged,
        'pricing_version': {'configuration_id': configuration_id, 'version': 'v-test',
                            'zone_id': 1}}}


def _pricing(configuration_id):
    return {'zone_id': 1, 'force_extended': False, 'tariffs': TARIFFS,
            'minimum_products_cop': 10000, 'free_delivery_threshold_cop': 40000,
            'pricing_version': {'configuration_id': configuration_id, 'publication_id': 1,
                                'version': 'v-test', 'manifest_sha256': 'a' * 64,
                                'zone_id': 1}}


def _auth(customer):
    token = create_access_token(identity=f'customer:{customer.id}',
                                additional_claims={'actor': 'customer'})
    return {'Authorization': f'Bearer {token}'}


# ─────────────────────── ejemplo A de TARIFAS-V1 ────────────────────────

RULE_12 = {'percent': Decimal('12.00'), 'configuration_id': 7, 'rule_id': 70,
           'rule_version': 1, 'scope': 'marketplace_category', 'scope_id': 3}


def test_ejemplo_a_cuadra_peso_a_peso():
    """Comida, $100.000, ruta promesa 1,5 km: comisión 12.000 y fee 12.000."""
    snapshot = compute_snapshot(products_cop=100000, delivery_charged_cop=0,
                                rule=RULE_12, incentive_percent=10)

    assert snapshot['commission_amount'] == 12000
    assert snapshot['marketplace_fee'] == 12000          # domicilio gratis desde $40.000
    assert snapshot['incentive_amount'] == 1200          # bolsa = 10% de la comisión
    # Resultado de Velzia antes de otros costos: 12.000 − 1.200 − 5.000 al repartidor.
    assert snapshot['commission_amount'] - snapshot['incentive_amount'] - 5000 == 5800


def test_por_debajo_del_umbral_el_cliente_paga_el_domicilio():
    """Productos $30.000 y 2,5 km promesa: domicilio 5.700 y fee 9.300."""
    snapshot = compute_snapshot(products_cop=30000, delivery_charged_cop=5700,
                                rule=RULE_12, incentive_percent=10)

    assert snapshot['commission_amount'] == 3600
    assert snapshot['marketplace_fee'] == 9300
    assert snapshot['incentive_amount'] == 360


def test_redondeo_comercial_a_la_unidad():
    assert compute_snapshot(products_cop=10005, delivery_charged_cop=0, rule=RULE_12,
                            incentive_percent=10)['commission_amount'] == 1201
    assert compute_snapshot(products_cop=10000, delivery_charged_cop=0, rule=RULE_12,
                            incentive_percent=10)['commission_amount'] == 1200


def test_rechaza_comision_que_cubre_el_total():
    with pytest.raises(CommissionError):
        compute_snapshot(products_cop=1000, delivery_charged_cop=0,
                         rule={**RULE_12, 'percent': Decimal('100.00')},
                         incentive_percent=10)


def test_rechaza_productos_sin_valor_o_incentivo_fuera_de_rango():
    with pytest.raises(CommissionError):
        compute_snapshot(products_cop=0, delivery_charged_cop=0, rule=RULE_12,
                         incentive_percent=10)
    with pytest.raises(CommissionError):
        compute_snapshot(products_cop=10000, delivery_charged_cop=0, rule=RULE_12,
                         incentive_percent=101)


# ───────────────────────── precedencia de reglas ────────────────────────

def test_categoria_especifica_gana_al_global(db):
    configuration, category = _config(db, percent='12.00', supermarket_percent='10.00')
    store = _store(db, categories=[category])

    rule = resolve_rule(configuration.id, store.id)

    assert rule['scope'] == 'marketplace_category'
    assert rule['percent'] == Decimal('10.00')


def test_comercio_sin_categoria_usa_el_global(db):
    configuration, _ = _config(db, percent='12.00', supermarket_percent='10.00')
    store = _store(db)

    assert resolve_rule(configuration.id, store.id)['percent'] == Decimal('12.00')


def test_regla_del_comercio_gana_a_todo(db):
    configuration, category = _config(db, percent='12.00', supermarket_percent='10.00')
    store = _store(db, categories=[category], restaurant_percent='8.00',
                   configuration=configuration)

    rule = resolve_rule(configuration.id, store.id)

    assert rule['scope'] == 'restaurant'
    assert rule['percent'] == Decimal('8.00')


def test_categorias_con_comisiones_distintas_fallan_cerrado(db):
    configuration, supermarket = _config(db, percent='12.00')
    other = MarketplaceCategory(name='Comida', slug='comida-' + uuid.uuid4().hex[:8])
    db.session.add(other)
    db.session.flush()
    db.session.add(CommissionRule(configuration_id=configuration.id,
                                  scope='marketplace_category', scope_id=supermarket.id,
                                  percent=Decimal('10.00'), version=1))
    db.session.add(CommissionRule(configuration_id=configuration.id,
                                  scope='marketplace_category', scope_id=other.id,
                                  percent=Decimal('15.00'), version=1))
    db.session.commit()
    store = _store(db, categories=[supermarket, other])

    with pytest.raises(CommissionError):
        resolve_rule(configuration.id, store.id)


def test_regla_vencida_o_futura_no_aplica(db):
    """Una configuración cuyo global no está vigente falla cerrado."""
    now = datetime.now(timezone.utc)
    expired, _ = _config(db, rules=False)
    db.session.add(CommissionRule(configuration_id=expired.id, scope='global', scope_id=None,
                                  percent=Decimal('99.00'), version=1,
                                  valid_from=now - timedelta(days=10),
                                  valid_to=now - timedelta(days=1)))
    future, _ = _config(db, rules=False)
    db.session.add(CommissionRule(configuration_id=future.id, scope='global', scope_id=None,
                                  percent=Decimal('77.00'), version=1,
                                  valid_from=now + timedelta(days=1)))
    current, _ = _config(db, rules=False)
    db.session.add(CommissionRule(configuration_id=current.id, scope='global', scope_id=None,
                                  percent=Decimal('12.00'), version=1,
                                  valid_from=now - timedelta(days=10)))
    db.session.commit()
    store = _store(db)

    with pytest.raises(CommissionError):
        resolve_rule(expired.id, store.id)
    with pytest.raises(CommissionError):
        resolve_rule(future.id, store.id)
    assert resolve_rule(current.id, store.id)['percent'] == Decimal('12.00')


def test_sin_version_publicada_no_hay_comision(db):
    _config(db)
    store = _store(db)

    assert snapshot_for_quote(store, {'subtotal': 100000, 'delivery': {}}) is None


def test_version_inexistente_falla_cerrado(db):
    store = _store(db)
    with pytest.raises(CommissionError):
        snapshot_for_quote(store, _quote(999999))


# ─────────────────── subir la tarifa no altera pedidos ──────────────────

def test_subir_la_tarifa_no_altera_pedidos_anteriores(db):
    first, _ = _config(db, percent='12.00')
    store = _store(db)
    order = Order(restaurant_id=store.id, order_number='A-1', status='pending',
                  total=100000, channel='marketplace', delivery_fee=0)
    apply_snapshot(order, snapshot_for_quote(store, _quote(first.id)))
    db.session.add(order)
    db.session.commit()
    assert order.commission_amount == 12000

    second, _ = _config(db, percent='15.00')
    assert snapshot_for_quote(store, _quote(second.id))['commission_amount'] == 15000
    db.session.refresh(order)
    assert order.commission_amount == 12000
    assert order.commission_percent == Decimal('12.00')


# ─────────────────────────── checkout congelado ─────────────────────────

@pytest.fixture
def shop(db):
    store = Restaurant(name='Ramen House', slug='ramen-' + uuid.uuid4().hex[:8],
                       whatsapp_phone='3000000000', marketplace_enabled=True,
                       marketplace_status='approved', is_open=True, location=STORE_POINT)
    db.session.add(store)
    db.session.flush()
    product = Product(restaurant_id=store.id,
                      category=Category(restaurant_id=store.id, name='Principal',
                                        sort_order=1, is_active=True),
                      name='Ramen', price=100000, is_active=True)
    db.session.add(product)
    db.session.commit()
    return store, product


@pytest.fixture
def buyer(db):
    customer = Customer(name='María Gómez', phone='+573001112233')
    db.session.add(customer)
    db.session.commit()
    return customer


def _body(store, product, *, delivery=None):
    return {'store_id': store.id,
            'items': [{'product_id': product.id, 'quantity': 1, 'modifier_ids': []}],
            'delivery': delivery or {**NEAR, 'address': 'Calle 1 #2-3'}}


def _checkout(client, buyer, body):
    quote = client.post(QUOTE_URL, json=body, headers=_auth(buyer))
    assert quote.status_code == 200, quote.get_json()
    token = quote.get_json()['data']['quote_token']
    headers = {**_auth(buyer), 'Idempotency-Key': 'order-' + uuid.uuid4().hex[:12]}
    return client.post(ORDER_URL, json={**body, 'quote_token': token}, headers=headers)


def test_checkout_congela_el_ejemplo_a(client, db, shop, buyer, monkeypatch):
    store, product = shop
    configuration, _ = _config(db, percent='12.00')
    monkeypatch.setattr('app.services.marketplace_cart_service.resolve_pricing',
                        lambda _store: _pricing(configuration.id))

    response = _checkout(client, buyer, _body(store, product))

    assert response.status_code == 201, response.get_json()
    order = Order.query.one()
    assert order.delivery_fee == 0
    assert order.commission_percent == Decimal('12.00')
    assert order.commission_amount == 12000
    snapshot = order.delivery_address_snapshot['commission']
    assert snapshot['marketplace_fee'] == 12000
    assert snapshot['rule_id'] == resolve_rule(configuration.id, store.id)['rule_id']


def test_checkout_bajo_umbral_congela_domicilio_y_comision(client, db, shop, buyer, monkeypatch):
    store, product = shop
    product.price = 30000
    db.session.commit()
    configuration, _ = _config(db, percent='12.00')
    monkeypatch.setattr('app.services.marketplace_cart_service.resolve_pricing',
                        lambda _store: _pricing(configuration.id))

    response = _checkout(client, buyer, _body(store, product))

    assert response.status_code == 201, response.get_json()
    order = Order.query.one()
    assert order.delivery_fee == 5000       # tarifa promesa hasta 2 km (sin PostGIS en SQLite)
    assert order.commission_amount == 3600
    assert order.delivery_address_snapshot['commission']['marketplace_fee'] == 8600


def test_checkout_fuera_del_piloto_conserva_comision_nula(client, db, shop, buyer):
    store, product = shop

    response = _checkout(client, buyer, _body(store, product))

    assert response.status_code == 201, response.get_json()
    order = Order.query.one()
    assert order.commission_amount is None
    assert order.delivery_address_snapshot['commission'] is None


def test_checkout_sin_regla_aplicable_falla_cerrado(client, db, shop, buyer, monkeypatch):
    store, product = shop
    configuration, _ = _config(db, rules=False)
    monkeypatch.setattr('app.services.marketplace_cart_service.resolve_pricing',
                        lambda _store: _pricing(configuration.id))

    body = _body(store, product)
    quote = client.post(QUOTE_URL, json=body, headers=_auth(buyer))
    body['quote_token'] = quote.get_json()['data']['quote_token']
    headers = {**_auth(buyer), 'Idempotency-Key': 'no-rule'}
    response = client.post(ORDER_URL, json=body, headers=headers)

    assert response.status_code == 503
    assert response.get_json()['error_code'] == 'PRICING_UNAVAILABLE'
    assert Order.query.count() == 0


# ───────────────────────── preferencia de pago MP ───────────────────────

def _order(**kwargs):
    defaults = {'id': 7, 'restaurant_id': 1, 'order_number': 'A-7', 'status': 'pending',
                'total': 60000, 'channel': 'marketplace', 'delivery_fee': 0,
                'commission_percent': Decimal('12.00'), 'commission_amount': 7200,
                'service_fee': 0, 'tip': None,
                'delivery_address_snapshot': {'commission': {'configuration_id': 3,
                                                             'rule_id': 9}}}
    defaults.update(kwargs)
    return Order(**defaults)


def _items(*pairs):
    return [OrderItem(order_id=7, product_name=name, product_price=price,
                      quantity=quantity, subtotal=price * quantity)
            for name, price, quantity in pairs]


def test_preferencia_valida_con_fee_congelado():
    order = _order()
    payload = build_preference(order, _items(('Ramen', 60000, 1)),
                               back_urls={'success': 'https://velzia.app/ok'})

    assert payload['marketplace_fee'] == 7200
    assert payload['external_reference'] == '7'
    assert payload['auto_return'] == 'approved'
    assert payload['metadata']['commission_rule_id'] == 9
    assert payload['items'] == [{'title': 'Ramen', 'quantity': 1, 'unit_price': 60000,
                                 'currency_id': 'COP'}]


def test_preferencia_agrega_la_linea_de_domicilio_cobrado():
    order = _order(total=35700, delivery_fee=5700, commission_percent=Decimal('12.00'),
                   commission_amount=3600)
    payload = build_preference(order, _items(('Ramen', 30000, 1)),
                               back_urls={'success': 'https://velzia.app/ok'})

    assert payload['marketplace_fee'] == 9300
    assert payload['items'][-1] == {'title': 'Domicilio', 'quantity': 1,
                                    'unit_price': 5700, 'currency_id': 'COP'}


def test_preferencia_rechaza_sin_comision_congelada():
    with pytest.raises(PreferenceError):
        build_preference(_order(commission_amount=None), _items(('Ramen', 60000, 1)),
                         back_urls={'success': 'https://velzia.app/ok'})


def test_preferencia_rechaza_fee_que_cubre_el_total():
    with pytest.raises(PreferenceError):
        build_preference(_order(total=7200, commission_amount=7200),
                         _items(('Ramen', 7200, 1)),
                         back_urls={'success': 'https://velzia.app/ok'})


def test_preferencia_rechaza_items_que_no_suman_el_total():
    with pytest.raises(PreferenceError):
        build_preference(_order(total=70000), _items(('Ramen', 60000, 1)),
                         back_urls={'success': 'https://velzia.app/ok'})


def test_preferencia_rechaza_propina_y_canal_ajeno():
    with pytest.raises(PreferenceError):
        build_preference(_order(tip=1000), _items(('Ramen', 60000, 1)),
                         back_urls={'success': 'https://velzia.app/ok'})
    with pytest.raises(PreferenceError):
        build_preference(_order(channel='qr'), _items(('Ramen', 60000, 1)),
                         back_urls={'success': 'https://velzia.app/ok'})


def test_preferencia_exige_retorno_seguro_sin_credenciales():
    for url in ('http://evil.example/ok', 'https://user:pass@velzia.app/ok',
                'https://velzia.app/ok#frag', 'velzia.app/ok'):
        with pytest.raises(PreferenceError):
            build_preference(_order(), _items(('Ramen', 60000, 1)),
                             back_urls={'success': url})
    # Loopback HTTP solo para desarrollo local.
    payload = build_preference(_order(), _items(('Ramen', 60000, 1)),
                               back_urls={'success': 'http://127.0.0.1:3000/ok'})
    assert payload['back_urls']['success'] == 'http://127.0.0.1:3000/ok'
