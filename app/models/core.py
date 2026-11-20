"""
Modelos del núcleo: tipos base, Restaurant, User, catálogo de productos.
"""

from datetime import datetime, timezone
from werkzeug.security import generate_password_hash, check_password_hash
from sqlalchemy.orm import validates
from geoalchemy2 import Geometry
from app.models import db

# M2: instancia propia (no compartida) para no propagar NOT NULL (lección GeoAlchemy2).
point_type_m2 = db.Text().with_variant(
    Geometry('POINT', srid=4326, spatial_index=False), 'postgresql'
)


class AwareDateTime(db.TypeDecorator):
    """
    Asegura que los objetos datetime sean siempre UTC-aware al leer,
    y se guarden correctamente en UTC al escribir.
    """
    impl = db.DateTime(timezone=True)
    cache_ok = True

    def process_bind_param(self, value, dialect):
        """
        Al guardar en DB: PostgreSQL maneja timezone internamente (TIMESTAMPTZ).
        Si es naive, la tratamos como UTC para compatibilidad con SQLite/tests.
        """
        if value is not None:
            if value.tzinfo is None:
                return value.replace(tzinfo=timezone.utc)
            else:
                return value
        return value

    def process_result_value(self, value, dialect):
        """
        Al leer de DB: PostgreSQL devuelve aware, SQLite naive.
        Normalizamos a UTC-aware siempre.
        """
        if value is not None and value.tzinfo is None:
            return value.replace(tzinfo=timezone.utc)
        return value


class Restaurant(db.Model):
    __tablename__ = 'restaurants'

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    slug = db.Column(db.String(50), unique=True, nullable=False)
    whatsapp_phone = db.Column(db.String(20), nullable=False)
    # Rediseño menú público (v1.5): identidad visual y metadata del menú.
    cover_image = db.Column(db.String(255), nullable=True)      # URL propia (Cloudinary); null = banco por cuisine_type
    estimated_time = db.Column(db.Integer, nullable=True)        # Minutos de preparación; null = ocultar en UI
    brand_color = db.Column(db.String(7), nullable=True)         # Hex '#RRGGBB'; null = acento por defecto (#FF7A29)
    cuisine_type = db.Column(db.String(30), nullable=False, default='general')  # ver CUISINE_TYPES en app/utils/cover_bank.py
    plan_type = db.Column(db.String(20), default='emprendedor', nullable=False)
    subscription_expires_at = db.Column(AwareDateTime, nullable=True)
    is_active = db.Column(db.Boolean, default=False, nullable=False)
    # Ciclo de vida de suscripción SaaS:
    # active | cancellation_pending | dormant
    # (la gracia NO es un estado: se calcula con las fechas de vencimiento)
    # cancellation_pending = usuario pidió cancelar, acceso hasta vencimiento.
    # dormant = suspendido, pero CON todos los datos preservados.
    subscription_state = db.Column(db.String(20), default='active', server_default='active', nullable=False)
    dormant_at = db.Column(AwareDateTime, nullable=True)
    cancellation_requested_at = db.Column(AwareDateTime, nullable=True)
    is_open = db.Column(db.Boolean, default=True, nullable=False)
    has_used_trial = db.Column(db.Boolean, default=False, nullable=False)
    # Benchmarking anónimo (Ley 1581 de 2012): participa por defecto.
    # El usuario puede desactivarlo desde el toggle en Copilot VZ.
    allow_benchmark = db.Column(db.Boolean, default=True, nullable=False,
                                server_default='1')
    # Copilot VZ: profundidad del análisis ('fast', 'normal', 'detailed')
    copilot_analysis_depth = db.Column(db.String(10), default='normal',
                                       nullable=False, server_default='normal')
    # Copilot VZ: notificaciones de eventos de negocio activadas
    copilot_notifications = db.Column(db.Boolean, default=True, nullable=False,
                                      server_default='1')
    # Copilot VZ: búsqueda web en tiempo real (Tavily) — opt-in, desactivado por defecto
    web_search_enabled = db.Column(db.Boolean, default=False, nullable=False,
                                   server_default='0')
    # Contador mensual de queries de búsqueda web (reset el 1ro de cada mes)
    web_search_queries_this_month = db.Column(db.Integer, default=0,
                                              nullable=False, server_default='0')
    web_search_month_reset = db.Column(AwareDateTime, nullable=True)
    # M2 (VLZ-49): opt-in del marketplace, apagado por defecto (regla D6).
    # marketplace_status: none | pending | approved | rejected.
    marketplace_enabled = db.Column(db.Boolean, nullable=True, server_default='false')
    marketplace_status = db.Column(db.String(20), nullable=True, server_default='none')
    marketplace_status_reason = db.Column(db.Text, nullable=True)
    address = db.Column(db.Text, nullable=True)
    location = db.Column(point_type_m2, nullable=True)
    zone_id = db.Column(db.Integer, db.ForeignKey('delivery_zones.id'), nullable=True)
    # Configuración de expiración de pedidos pendientes (en horas, default 24)
    pending_expiry_hours = db.Column(db.Integer, default=24, nullable=False)
    ntfy_topic = db.Column(db.String(64), unique=True, nullable=True)
    created_at = db.Column(AwareDateTime, default=db.func.now())

    def __repr__(self):
        return f'<Restaurant {self.name}>'

    @property
    def is_subscription_active(self):
        """
        Verifica si la suscripción está activa
        Retorna True si: 
        - Tiene fecha de expiración Y
        - Esa fecha es mayor a la fecha actual (UTC)
        """
        if not self.subscription_expires_at:
            return False

        # Asegurar que la fecha de expiración sea aware (UTC)
        expires_at = self.subscription_expires_at
        if expires_at.tzinfo is None:
            expires_at = expires_at.replace(tzinfo=timezone.utc)

        # Comparar con la fecha actual (UTC)
        now_utc = datetime.now(timezone.utc)

        return expires_at > now_utc


class User(db.Model):
    __tablename__ = 'users'
    id = db.Column(db.Integer, primary_key=True)
    restaurant_id = db.Column(db.Integer, db.ForeignKey('restaurants.id', ondelete='CASCADE'), nullable=True)
    username = db.Column(db.String(80), nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    password = db.Column(db.String(255), nullable=False)
    # v2.0.0: ID de Clerk para lookup desde JWT (Scanner IA)
    clerk_id = db.Column(db.String(100), unique=True, nullable=True, index=True)
    # v2.1.0: Sistema de roles. Valores: owner | cashier | waiter.
    # M2 (VLZ-49): se agrega 'operator' — operador VELZIA del marketplace,
    # siempre con restaurant_id NULL (sin restaurante propio).
    # Todos los usuarios existentes quedan como 'owner' vía server_default.
    role = db.Column(db.String(20), default='owner', nullable=False, server_default='owner')
    # PIN (hash) solo para empleados (cashier/waiter). El dueño no tiene PIN.
    pin_hash = db.Column(db.String(255), nullable=True)
    # v2.1.3: Protección contra fuerza bruta de PIN.
    failed_pin_attempts = db.Column(db.Integer, default=0, server_default='0', nullable=False)
    locked_until = db.Column(AwareDateTime, nullable=True)
    # Permite desactivar empleados sin borrarlos. El dueño siempre queda activo.
    is_active = db.Column(db.Boolean, default=True, server_default='1', nullable=False)
    # Memoria del Copilot: interruptor general del usuario (Ajustes).
    # En off, sus recuerdos no se inyectan en los análisis ni se
    # guardan nuevos; la lista se conserva intacta.
    copilot_memory_enabled = db.Column(db.Boolean, default=True, server_default='1', nullable=False)

    # Relación con Restaurant
    restaurant = db.relationship('Restaurant', backref=db.backref('users', lazy=True, cascade='all, delete-orphan'))

    def has_access_to_restaurant(self, restaurant_id):
        """
        Verifica si el usuario tiene acceso al restaurante solicitado.
        - Los propietarios tienen acceso a su restaurante.
        - Los operadores tienen acceso total (None).
        """
        if self.role == 'operator':
            return True
        return self.restaurant_id == restaurant_id

    @validates('role')
    def _validate_role(self, key, value):
        allowed = {'owner', 'cashier', 'waiter', 'operator'}
        if value not in allowed:
            raise ValueError(f"role inválido: {value!r} (permitidos: {sorted(allowed)})")
        return value

    @validates('restaurant_id')
    def _validate_operator_restaurant(self, key, value):
        # Regla M2: el rol operator no pertenece a ningún restaurante.
        if getattr(self, 'role', None) == 'operator' and value is not None:
            raise ValueError('un usuario operator debe tener restaurant_id NULL')
        return value

    def set_password(self, password):
        self.password = generate_password_hash(password)

    def check_password(self, password):
        return check_password_hash(self.password, password)


class Category(db.Model):
    __tablename__ = 'categories'

    id = db.Column(db.Integer, primary_key=True)
    restaurant_id = db.Column(db.Integer, db.ForeignKey('restaurants.id', ondelete='CASCADE'), nullable=False)
    name = db.Column(db.String(100), nullable=False)
    description = db.Column(db.Text)
    sort_order = db.Column(db.Integer, nullable=False, default=0)
    is_active = db.Column(db.Boolean, default=True, nullable=False)
    image_url = db.Column(db.String(255), nullable=True)
    created_at = db.Column(AwareDateTime, default=lambda: datetime.now(timezone.utc))
    updated_at = db.Column(AwareDateTime, default=lambda: datetime.now(timezone.utc),
                           onupdate=lambda: datetime.now(timezone.utc))

    # Relación con Restaurant
    restaurant = db.relationship('Restaurant', backref=db.backref('categories', lazy=True, cascade='all, delete-orphan'))

    def __repr__(self):
        return f'<Category {self.name}>'


class Product(db.Model):
    __tablename__ = 'products'

    id = db.Column(db.Integer, primary_key=True)
    restaurant_id = db.Column(db.Integer, db.ForeignKey('restaurants.id', ondelete='CASCADE'), nullable=False)
    category_id = db.Column(db.Integer, db.ForeignKey('categories.id', ondelete='CASCADE'), nullable=False)
    name = db.Column(db.String(100), nullable=False)
    description = db.Column(db.Text)
    price = db.Column(db.Integer, nullable=False)  # En pesos colombianos
    is_active = db.Column(db.Boolean, default=True, nullable=False)
    # Badges del menú público (v1.5): resaltan atributos en la tarjeta.
    is_vegetarian = db.Column(db.Boolean, nullable=False, default=False)
    is_spicy = db.Column(db.Boolean, nullable=False, default=False)
    is_featured = db.Column(db.Boolean, nullable=False, default=False)  # "Más pedido"
    # "Agotado": el producto sigue en el menú pero hoy no se puede pedir.
    # No es lo mismo que is_active: inactivo = lo quitaste del menú y el
    # cliente no lo ve; agotado = el cliente lo ve tachado y sabe por qué.
    is_sold_out = db.Column(db.Boolean, nullable=False, default=False)
    image_url = db.Column(db.String(255), nullable=True)
    # AutoPhoto metadata
    image_source = db.Column(db.String(30), nullable=True)  # 'user_upload' | 'unsplash' | 'pexels' | 'local_library'
    is_auto_image = db.Column(db.Boolean, default=False, nullable=False, server_default='0')
    suggested_image_pool = db.Column(db.Text, nullable=True)  # JSON string con URLs alternativas
    unsplash_source_url = db.Column(db.Text, nullable=True)  # URL original de Unsplash (sin params) para unicidad
    created_at = db.Column(AwareDateTime, default=lambda: datetime.now(timezone.utc))
    updated_at = db.Column(AwareDateTime, default=lambda: datetime.now(timezone.utc),
                           onupdate=lambda: datetime.now(timezone.utc))

    # Relaciones
    restaurant = db.relationship('Restaurant', backref=db.backref('products', lazy=True, cascade='all, delete-orphan'))
    category = db.relationship('Category', backref=db.backref('products', lazy=True))

    def __repr__(self):
        return f'<Product {self.name}>'


class Modifier(db.Model):
    __tablename__ = 'modifiers'

    id = db.Column(db.Integer, primary_key=True)
    restaurant_id = db.Column(db.Integer, db.ForeignKey('restaurants.id', ondelete='CASCADE'), nullable=False)
    product_id = db.Column(db.Integer, db.ForeignKey('products.id', ondelete='CASCADE'), nullable=False)
    name = db.Column(db.String(50), nullable=False)
    extra_price = db.Column(db.Integer, default=0, nullable=False)  # $0 o positivo
    is_active = db.Column(db.Boolean, default=True, nullable=False)
    created_at = db.Column(AwareDateTime, default=lambda: datetime.now(timezone.utc))
    updated_at = db.Column(AwareDateTime, default=lambda: datetime.now(timezone.utc),
                           onupdate=lambda: datetime.now(timezone.utc))

    # Relaciones
    restaurant = db.relationship('Restaurant', backref=db.backref('modifiers', lazy=True, cascade='all, delete-orphan'))
    product = db.relationship('Product', backref=db.backref('modifiers', lazy=True, cascade='all, delete-orphan'))

    def __repr__(self):
        return f'<Modifier {self.name}>'


class Table(db.Model):
    __tablename__ = 'tables'

    id = db.Column(db.Integer, primary_key=True)
    restaurant_id = db.Column(db.Integer, db.ForeignKey('restaurants.id', ondelete='CASCADE'), nullable=False)
    name = db.Column(db.String(50), nullable=False)
    # Capacidad en personas (v1.5, reservas). NULL = sin definir → el servicio
    # de reservas la trata como 4 por defecto. Las mesas QR preexistentes no
    # requieren backfill obligatorio.
    capacity = db.Column(db.Integer, nullable=True)
    qr_code = db.Column(db.String(255), nullable=True)
    is_active = db.Column(db.Boolean, default=True, nullable=False)
    created_at = db.Column(AwareDateTime, default=lambda: datetime.now(timezone.utc))

    # Relación con Restaurant
    restaurant = db.relationship('Restaurant', backref=db.backref('tables', lazy=True, cascade='all, delete-orphan'))

    def __repr__(self):
        return f'<Table {self.name}>'
