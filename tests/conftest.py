import pytest
import os
from contextlib import contextmanager
from datetime import datetime, timezone, timedelta
from unittest import mock

from werkzeug.security import generate_password_hash

from tests import isolation

isolation.install()

from app import create_app
from app.models import db as _db
from app.models import (
    Restaurant, User, Order, OrderItem, Category, Product,
    Modifier, Table, TrialHistory, AITokenWallet, AITokenTransaction,
    DiscountCoupon
)
from app.utils import checkout_token


@pytest.fixture(scope='session')
def app():
    app = create_app({
        'TESTING': True,
        'SQLALCHEMY_DATABASE_URI': 'sqlite:///:memory:',
        'WTF_CSRF_ENABLED': False,
        'MAIL_SUPPRESS_SEND': True,
        # La suite corre sobre http:// (VLZ-11): sin la marca Secure.
        'SESSION_COOKIE_SECURE': False,
        # Neutraliza Web Search real (tavily-python sí está instalado en el
        # venv): sin API key, web_search.search() lanza WebSearchError que el
        # handler captura silenciosamente -> web_results=None determinista.
        # Evita que la suite llame a Tavily (cuota real + tests no herméticos).
        'TAVILY_API_KEY': '',
        # Las cotizaciones de tests nunca consumen la clave de rutas del .env local.
        'GOOGLE_ROUTES_API_KEY': '',
        # Clerk calls are mocked in tests; never require a developer's real secret.
        'CLERK_SECRET_KEY': 'test-clerk-secret',
    })
    with app.app_context():
        _db.create_all()
        yield app
        _db.session.close()
        _db.drop_all()


@pytest.fixture(scope='function')
def db(app):
    with app.app_context():
        _db.create_all()
        yield _db
        _db.session.rollback()
        _db.session.close()
        _db.drop_all()


@pytest.fixture(scope='function')
def client(app):
    return app.test_client()


# ───────────── Factory Fixtures ─────────────

@pytest.fixture
def sample_restaurant(db):
    r = Restaurant(
        name='Test Restaurant',
        slug='test-restaurant',
        whatsapp_phone='+573001234567',
        plan_type='emprendedor',
        is_active=True,
        is_open=True,
        subscription_expires_at=datetime.now(timezone.utc) + timedelta(days=30),
        has_used_trial=False,
    )
    db.session.add(r)
    db.session.commit()
    return r


@pytest.fixture
def sample_user(db, sample_restaurant):
    u = User(
        restaurant_id=sample_restaurant.id,
        username='admin',
        email='admin@test.com',
        password=generate_password_hash('TestPass123'),
        clerk_id='clerk_test_123',
    )
    db.session.add(u)
    db.session.commit()
    return u


@pytest.fixture
def sample_category(db, sample_restaurant):
    c = Category(
        restaurant_id=sample_restaurant.id,
        name='Bebidas',
        sort_order=1,
        is_active=True,
    )
    db.session.add(c)
    db.session.commit()
    return c


@pytest.fixture
def sample_product(db, sample_restaurant, sample_category):
    p = Product(
        restaurant_id=sample_restaurant.id,
        category_id=sample_category.id,
        name='Coca Cola',
        price=5000,
        is_active=True,
    )
    db.session.add(p)
    db.session.commit()
    return p


@pytest.fixture
def sample_order(db, sample_restaurant):
    o = Order(
        restaurant_id=sample_restaurant.id,
        order_number='ORD-001',
        customer_name='Cliente Test',
        customer_phone='+573001234567',
        status='pending',
        total=15000,
        expires_at=datetime.now(timezone.utc) + timedelta(hours=24),
    )
    db.session.add(o)
    db.session.commit()
    return o


@pytest.fixture
def expired_restaurant(db):
    r = Restaurant(
        name='Expired Restaurant',
        slug='expired-restaurant',
        whatsapp_phone='+573009876543',
        plan_type='emprendedor',
        is_active=True,
        is_open=True,
        subscription_expires_at=datetime.now(timezone.utc) - timedelta(days=15),
        has_used_trial=False,
    )
    db.session.add(r)
    db.session.commit()
    return r


@pytest.fixture
def grace_period_restaurant(db):
    r = Restaurant(
        name='Grace Restaurant',
        slug='grace-restaurant',
        whatsapp_phone='+573005555555',
        plan_type='emprendedor',
        is_active=True,
        is_open=True,
        subscription_expires_at=datetime.now(timezone.utc) - timedelta(days=2),
        has_used_trial=False,
    )
    db.session.add(r)
    db.session.commit()
    return r


@pytest.fixture
def sample_coupon(db, sample_restaurant):
    c = DiscountCoupon(
        restaurant_id=sample_restaurant.id,
        percentage=20,
        status='pending',
        expires_at=datetime.now(timezone.utc) + timedelta(days=30),
    )
    db.session.add(c)
    db.session.commit()
    return c


@pytest.fixture
def expired_coupon(db, sample_restaurant):
    c = DiscountCoupon(
        restaurant_id=sample_restaurant.id,
        percentage=15,
        status='pending',
        expires_at=datetime.now(timezone.utc) - timedelta(days=1),
    )
    db.session.add(c)
    db.session.commit()
    return c


@pytest.fixture
def trial_restaurant(db):
    r = Restaurant(
        name='Trial Restaurant',
        slug='trial-restaurant',
        whatsapp_phone='+573006666666',
        plan_type='trial',
        is_active=True,
        is_open=True,
        subscription_expires_at=datetime.now(timezone.utc) + timedelta(days=10),
        has_used_trial=True,
    )
    db.session.add(r)
    db.session.commit()
    return r


@pytest.fixture
def checkout_clock():
    """Envejece el reloj del verificador de checkout para probar la regla de 3 s.

    La regla anti-bot (RN-02) compara la hora actual contra la marca de tiempo
    que Flask firmó en el token. Sin ``freezegun`` (no es dependencia del
    proyecto) desplazamos solo el reloj de ``app.utils.checkout_token``::

        with checkout_clock(5):   # el verificador ve que pasaron 5 s → permitido
        with checkout_clock(0):   # token recién emitido → 429

    Los tests siguen siendo deterministas: 0 s reales de espera.
    """
    @contextmanager
    def _aged(seconds: float):
        real = checkout_token.datetime

        class _ShiftedDatetime(real):
            @classmethod
            def now(cls, tz=None):
                return real.now(tz) + timedelta(seconds=seconds)

        with mock.patch.object(checkout_token, 'datetime', _ShiftedDatetime):
            yield

    return _aged


@pytest.fixture
def checkout_ready(client, checkout_clock):
    """Token de checkout con la regla de 3 s ya satisfecha (flujo real).

    Reproduce lo que hace el navegador: ``POST /menu/api/init-checkout`` para
    obtener el token firmado y, ``seconds`` después, el pedido::

        with checkout_ready() as token:      # 5 s de antigüedad → permitido
            res = client.post('/menu/api/order', json={..., 'checkout_token': token})

        with checkout_ready(0) as token:     # recién emitido → 429
    """
    @contextmanager
    def _ready(seconds: float = 5):
        token = client.post('/menu/api/init-checkout').get_json()['checkout_token']
        with checkout_clock(seconds):
            yield token

    return _ready


# --- Suite rápida: marcado automático (marketplace + contratos core) --------
# El desarrollo activo es el VELZIA marketplace; la web SaaS ya está cerrada.
# El marcado por nombre de archivo evita etiquetar a mano cada test nuevo:
# cualquier test_marketplace_* / test_m1_* / test_m2_* que se agregue entra
# solo en la suite rápida (``pytest -m "marketplace or core"``).
# Ojo: test_mp_* es Mercado Pago, no marketplace; no comparte prefijo.
MARKETPLACE_PREFIXES = ('test_marketplace_', 'test_m1_', 'test_m2_')

# Contratos compartidos que el marketplace sí consume (modelos, órdenes,
# checkout, OpenAPI y salud). Se listan explícitamente porque no comparten
# un prefijo común.
CORE_FILES = frozenset({
    'test_models.py',
    'test_order_idempotency.py',
    'test_order_properties.py',
    'test_order_traceability.py',
    'test_checkout_token.py',
    'test_api_docs.py',
    'test_health.py',
    'test_test_isolation.py',
    'test_postgresql_safety.py',
    'test_catalog_isolation.py',
    'test_catalog_permissions.py',
})


def pytest_collection_modifyitems(config, items):
    """Marca la suite rápida sin tocar los 930 archivos de test."""
    for item in items:
        name = os.path.basename(item.nodeid.split('::')[0])
        if name.startswith(MARKETPLACE_PREFIXES):
            item.add_marker(pytest.mark.marketplace)
        elif name in CORE_FILES:
            item.add_marker(pytest.mark.core)


@pytest.fixture(autouse=True)
def isolated_mailbox(app):
    """El correo capturado no se comparte entre casos ni conserva OTP anteriores."""
    app.extensions['mail_outbox'] = []
    yield
    app.extensions['mail_outbox'] = []


def pytest_terminal_summary(terminalreporter):
    terminalreporter.write_line(
        f"Isolation guards: {isolation.ATTEMPTS['network']} network attempts and "
        f"{isolation.ATTEMPTS['database']} unsafe database attempts blocked."
    )


def pytest_unconfigure(config):
    isolation.uninstall()
