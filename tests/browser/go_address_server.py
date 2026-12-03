"""GO VLZ-52: servidor efímero SQLite, solo datos sintéticos y JWT de prueba.

Solo se sustituye la identidad externa de Clerk. Direcciones, catálogo y
cotización recorren las rutas y servicios reales con protecciones de aislamiento.
"""
import tempfile
from pathlib import Path

from tests import isolation

isolation.install()
workspace = tempfile.TemporaryDirectory(prefix='velzia-address-qa-')
database = 'sqlite:///' + str(Path(workspace.name) / 'test.db').replace('\\', '/')

from flask import jsonify, request
from flask_jwt_extended import create_access_token

from app import create_app
from app.models import (
    Category,
    Customer,
    CustomerAddress,
    MarketplaceCategory,
    Order,
    Product,
    Restaurant,
    RestaurantMarketplaceCategory,
    db,
)

app = create_app({
    'TESTING': True, 'SQLALCHEMY_DATABASE_URI': database,
    'SECRET_KEY': 'synthetic-address-qa-only',
    'JWT_SECRET_KEY': 'synthetic-address-qa-key-longer-than-32-chars',
    'WTF_CSRF_ENABLED': False, 'RATELIMIT_ENABLED': False,
})
quotes = []
with app.app_context():
    db.create_all()
    customer = Customer(name='Cuenta sintética', phone='3000000000')
    store = Restaurant(name='Comercio sintético', slug='synthetic-address-qa',
                       whatsapp_phone='3000000000', marketplace_enabled=True,
                       marketplace_status='approved', is_open=True,
                       location='POINT(-75.57 6.25)')
    category = MarketplaceCategory(name='Restaurantes', slug='restaurantes')
    db.session.add_all([customer, store, category])
    db.session.flush()
    product_category = Category(name='Productos de prueba', restaurant_id=store.id, is_active=True)
    db.session.add(product_category)
    db.session.flush()
    db.session.add_all([
        RestaurantMarketplaceCategory(restaurant_id=store.id, category_id=category.id),
        Product(name='Producto sintético', restaurant_id=store.id, category_id=product_category.id,
                price=12000, is_active=True),
    ])
    db.session.commit()
    customer_id = customer.id
    token = create_access_token(identity=f'customer:{customer.id}', additional_claims={'actor': 'customer'})


def synthetic_sync():
    return jsonify(success=True, data={'access_token': token, 'refresh_token': 'synthetic-only'})


# Sustituir únicamente el intercambio externo; nunca publicar este servidor.
sync_rule = next(rule for rule in app.url_map.iter_rules() if rule.rule == '/api/auth/mobile-sync')
app.view_functions[sync_rule.endpoint] = synthetic_sync


@app.before_request
def record_quote():
    if request.path == '/api/v1/marketplace/cart/quote' and request.method == 'POST':
        quotes.append(request.get_json(silent=True))


@app.after_request
def qa_cors(response):
    response.headers['Access-Control-Allow-Origin'] = 'http://127.0.0.1:8087'
    response.headers['Access-Control-Allow-Headers'] = 'Content-Type,Authorization,Idempotency-Key'
    response.headers['Access-Control-Allow-Methods'] = 'GET,POST,PATCH,OPTIONS'
    return response


@app.get('/__test__/state')
def state():
    return jsonify(testing=app.testing, quotes=quotes,
                   addresses=[{'id': row.id, 'label': row.label, 'address': row.address,
                               'location': row.location, 'customer_id': row.customer_id}
                              for row in CustomerAddress.query.all()], orders=Order.query.count())


@app.post('/api/__test__/reset')
def reset():
    assert app.testing and Path(db.engine.url.database).resolve() == (Path(workspace.name) / 'test.db').resolve()
    CustomerAddress.query.delete()
    db.session.commit()
    quotes.clear()
    return jsonify(success=True)


if __name__ == '__main__':
    try:
        app.run(host='127.0.0.1', port=5999, use_reloader=False)
    finally:
        workspace.cleanup()
