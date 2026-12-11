"""API desechable para pruebas de navegador. Solo SQLite en memoria y loopback."""
import os
from datetime import datetime, timedelta, timezone

os.environ['PYTHON_DOTENV_DISABLED'] = '1'
os.environ['VELZIA_TESTING'] = '1'
os.environ['DATABASE_URL'] = 'sqlite:///:memory:'
os.environ['SECRET_KEY'] = 'browser-test-only'
os.environ['JWT_SECRET_KEY'] = 'browser-test-only'
os.environ['RATELIMIT_STORAGE_URL'] = 'memory://'
for key in ('SENTRY_DSN', 'MAIL_USERNAME', 'MAIL_PASSWORD', 'MP_ACCESS_TOKEN',
            'CLERK_SECRET_KEY', 'CLERK_PUBLISHABLE_KEY', 'CLOUDINARY_URL',
            'CLOUDINARY_API_KEY', 'CLOUDINARY_API_SECRET', 'TAVILY_API_KEY'):
    os.environ.pop(key, None)

from app import create_app  # noqa: E402
from app.models import db, Category, Modifier, Product, Restaurant  # noqa: E402
from app.routes import public  # noqa: E402

app = create_app({'TESTING': True, 'SQLALCHEMY_DATABASE_URI': 'sqlite:///:memory:',
                  'WTF_CSRF_ENABLED': False, 'SECRET_KEY': 'browser-test-only',
                  'SCHEDULER_ENABLED': False, 'CLERK_PUBLISHABLE_KEY': ''})
public.notify_new_order = lambda *_: None

with app.app_context():
    db.create_all()
    for slug, is_open in [('prueba', True), ('cerrado', False)]:
        restaurant = Restaurant(name='Restaurante Prueba', slug=slug,
                                whatsapp_phone='0000000000', is_active=True,
                                is_open=is_open, plan_type='emprendedor',
                                subscription_expires_at=datetime.now(timezone.utc) + timedelta(days=90))
        db.session.add(restaurant)
        db.session.flush()
        category = Category(restaurant_id=restaurant.id, name='Platos', is_active=True, sort_order=0)
        db.session.add(category)
        db.session.flush()
        product = Product(restaurant_id=restaurant.id, category_id=category.id,
                          name='Café clásico', price=5000, description='Bebida caliente', is_active=True)
        db.session.add(product)
        db.session.flush()
        db.session.add_all([
            Modifier(restaurant_id=restaurant.id, product_id=product.id, name='Leche', extra_price=1000),
            Modifier(restaurant_id=restaurant.id, product_id=product.id, name='Chocolate', extra_price=2000),
        ])
    db.session.commit()

if __name__ == '__main__':
    app.run(host='127.0.0.1', port=int(os.environ.get('MENU_TEST_API_PORT', '5109')),
            debug=False, use_reloader=False, threaded=False)
