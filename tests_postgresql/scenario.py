"""Datos sintéticos y observaciones desde conexiones independientes."""
import uuid
from dataclasses import dataclass

from sqlalchemy import create_engine, text
from sqlalchemy.pool import NullPool


def snapshot(connection, store_id):
    params = {'store': store_id}
    values = {}
    for key, statement in {
        'orders': 'SELECT count(*) FROM orders WHERE restaurant_id=:store',
        'items': 'SELECT count(*) FROM order_items WHERE restaurant_id=:store',
        'events': 'SELECT count(*) FROM order_events e JOIN orders o ON o.id=e.order_id '
                  'WHERE o.restaurant_id=:store',
        'counter_rows': 'SELECT count(*) FROM order_counters WHERE restaurant_id=:store',
        'counter': 'SELECT coalesce(sum(counter),0) FROM order_counters WHERE restaurant_id=:store',
    }.items():
        values[key] = connection.execute(text(statement), params).scalar_one()
    values['all_events'] = connection.execute(text('SELECT count(*) FROM order_events')).scalar_one()
    values['backend'] = connection.execute(text('SELECT pg_backend_pid()')).scalar_one()
    return values


@dataclass
class Scenario:
    app: object
    observer: object
    store_id: int
    customer_id: int
    body: dict
    headers: dict
    total: int

    def observe(self):
        with self.observer.connect() as connection:
            return snapshot(connection, self.store_id)


def create_scenario(app, target, monkeypatch):
    from flask_jwt_extended import create_access_token
    from geoalchemy2.elements import WKTElement
    from app.models import Category, Customer, DeliveryZone, Product, Restaurant, db
    from app.services import delivery_quote_service as routes

    class FixedRoutes:
        def __init__(self, api_key):
            assert api_key == 'synthetic-routes-only'

        def route(self, origin, destination):
            return routes.RouteResult(distance_km=1.5, duration_min=8)

    monkeypatch.setattr(routes, 'GoogleRoutesProvider', FixedRoutes)
    monkeypatch.setitem(app.config, 'GOOGLE_ROUTES_API_KEY', 'synthetic-routes-only')
    routes.clear_route_cache()
    suffix = uuid.uuid4().hex
    with app.app_context():
        zone = DeliveryZone(city='Synthetic', name=suffix, base_fee=5000, is_active=True,
                            polygon=WKTElement('POLYGON((-75.59 6.24,-75.55 6.24,'
                                               '-75.55 6.28,-75.59 6.28,-75.59 6.24))', srid=4326))
        db.session.add(zone)
        db.session.flush()
        store = Restaurant(name='Synthetic merchant', slug='pg-' + suffix,
                           whatsapp_phone='3000000000', marketplace_enabled=True,
                           marketplace_status='approved', is_open=True, zone_id=zone.id,
                           location=WKTElement('POINT(-75.57 6.25)', srid=4326))
        customer = Customer(name='Synthetic customer', phone='3000000000')
        db.session.add_all([store, customer])
        db.session.flush()
        category = Category(restaurant_id=store.id, name='Synthetic', is_active=True)
        db.session.add(category)
        db.session.flush()
        product = Product(restaurant_id=store.id, category_id=category.id,
                          name='Synthetic product', price=12000, is_active=True)
        db.session.add(product)
        db.session.commit()
        store_id, customer_id, product_id = store.id, customer.id, product.id
        token = create_access_token(identity=f'customer:{customer_id}', additional_claims={'actor': 'customer'})
    body = {'store_id': store_id, 'items': [{'product_id': product_id, 'quantity': 2, 'modifier_ids': []}],
            'delivery': {'lat': 6.26, 'lng': -75.57, 'address': 'Dirección sintética sin validez comercial'}}
    headers = {'Authorization': 'Bearer ' + token, 'Idempotency-Key': 'synthetic-' + suffix}
    with app.test_client() as client:
        response = client.post('/api/v1/marketplace/cart/quote', json=body, headers=headers)
        assert response.status_code == 200, response.get_data(as_text=True)
        quote = response.get_json()['data']
        body['quote_token'] = quote['quote_token']
    observer = create_engine(target.url, poolclass=NullPool, connect_args={'connect_timeout': 5})
    return Scenario(app, observer, store_id, customer_id, body, headers, quote['total'])
