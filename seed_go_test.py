"""Seed aislado para la prueba E2E de Velzia GO en el emulador.

Uso (solo local, SQLite en memoria):
    python -c "from seed_go_test import seed; from app import create_app; \
a = create_app(); seed(a); a.run(port=5000)"
"""
from app.models import Category, MarketplaceCategory, Product, Restaurant, RestaurantMarketplaceCategory, db
from app.utils.latam_photo_library import lookup

STORE_POINT = 'POINT(-75.57 6.25)'  # Medellín (prueba emulador: emu geo fix -75.57 6.259)

EXPLORE_STORES = (
    ('burger', 'Demo Burger', 'Hamburguesas', 'hamburguesas', (
        ('Hamburguesa clásica', 18900), ('Hamburguesa doble', 24500), ('Perro caliente', 13900),
    )),
    ('pizza', 'Demo Pizza', 'Pizza', 'pizza', (
        ('Pizza margarita', 22900), ('Pizza de pepperoni', 26900), ('Pizza de vegetales', 23900),
    )),
    ('verde', 'Demo Verde', 'Saludable', 'saludable', (
        ('Ensalada de aguacate', 17900), ('Ensalada de pollo', 21900), ('Sándwich de queso', 14900),
    )),
    ('tacos', 'Demo Tacos', 'Mexicana', 'mexicana', (
        ('Tacos de pollo', 19500), ('Tacos de carne', 21900), ('Burrito de vegetales', 18900),
    )),
    ('arepas', 'Demo Arepas', 'Colombiana', 'colombiana', (
        ('Arepa con queso', 8900), ('Arepa de choclo', 9900), ('Arepa con pollo', 13900),
    )),
)
EXPLORE_PHOTOS = {
    'tacos': 'https://images.unsplash.com/photo-1551504734-5ee1c4a1479b?w=400',
    'arepas': 'https://images.unsplash.com/photo-1644753787071-8933b5daed2d?w=400',
}


def seed_explore(app):
    with app.app_context():
        for key, name, category_name, category_slug, products in EXPLORE_STORES:
            slug = f'explorar-demo-{key}'
            store = Restaurant.query.filter_by(slug=slug).first()
            if store is None:
                store = Restaurant(
                    name=name, slug=slug, whatsapp_phone='3000000000', cuisine_type='general',
                    is_active=True, is_open=True, marketplace_enabled=True,
                    marketplace_status='approved', location=STORE_POINT,
                )
                db.session.add(store)

            marketplace_category = MarketplaceCategory.query.filter_by(slug=category_slug).first()
            if marketplace_category is None:
                marketplace_category = MarketplaceCategory(name=category_name, slug=category_slug)
                db.session.add(marketplace_category)
            db.session.flush()
            if db.session.get(RestaurantMarketplaceCategory, (store.id, marketplace_category.id)) is None:
                db.session.add(RestaurantMarketplaceCategory(
                    restaurant_id=store.id, category_id=marketplace_category.id,
                ))

            category = Category.query.filter_by(restaurant_id=store.id, name=category_name).first()
            if category is None:
                category = Category(restaurant_id=store.id, name=category_name, sort_order=1, is_active=True)
                db.session.add(category)
            for product_name, price in products:
                photo = EXPLORE_PHOTOS.get(key) or lookup(product_name.replace('Sándwich', 'Sandwich'))
                existing = Product.query.filter_by(restaurant_id=store.id, name=product_name).first()
                if existing is not None:
                    if key in EXPLORE_PHOTOS:
                        existing.image_url = photo
                    continue
                db.session.add(Product(
                    restaurant_id=store.id, category=category, name=product_name, price=price,
                    is_active=True, image_url=photo, image_source='unsplash' if photo else None,
                    is_auto_image=bool(photo),
                ))
        db.session.commit()


def seed(app):
    with app.app_context():
        db.create_all()

        store = Restaurant.query.filter_by(slug='tienda-prueba-go').first()
        if store is None:
            store = Restaurant(
                name='Tienda de prueba GO',
                slug='tienda-prueba-go',
                whatsapp_phone='3000000000',
                cuisine_type='general',
                is_active=True,
                is_open=True,
                marketplace_enabled=True,
                marketplace_status='approved',
                address='Cra 50 #50-50, Medellín',
                location=STORE_POINT,
            )
            db.session.add(store)
            db.session.flush()

            category = Category(
                restaurant_id=store.id, name='Ramen', sort_order=1, is_active=True,
            )
            db.session.add(category)
            db.session.flush()

            db.session.add(Product(
                restaurant_id=store.id,
                category=category,
                name='Ramen de prueba',
                price=14000,
                is_active=True,
                image_url='https://images.unsplash.com/photo-1569718212165-3a8278d5f624?w=400',
                image_source='unsplash',
                is_auto_image=True,
            ))
            db.session.commit()
            print(f'seeded store id={store.id}', flush=True)
        else:
            print(f'store already exists id={store.id}', flush=True)
