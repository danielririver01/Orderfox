import os
import logging
from datetime import timedelta
from dotenv import load_dotenv

load_dotenv()


def _env_flag(name, default=False):
    """Bandera booleana de entorno: '1'/'true'/'yes'/'on' = True.

    Si la variable no existe o viene vacía, devuelve `default`. Única fuente
    de verdad para flags derivados del entorno (cookies seguras, etc.).
    """
    raw = os.environ.get(name)
    if not raw:
        return default
    return raw.strip().lower() in ('1', 'true', 'yes', 'on')


def _mobile_app_versions(app_key):
    """Política de versión de una app móvil (M6 / VLZ-53).

    Versión **mínima soportada** y **última publicada**, independientes entre
    las tres apps (Comercios puede ir en 1.4 mientras Repartidores estrena la
    1.0). El backend las sirve en `GET /api/v1/marketplace/app-version` y la
    app que esté por debajo de la mínima muestra «actualiza para seguir».
    Sobrescribibles por entorno: `MOBILE_CLIENTES_MIN_VERSION`, etc.
    """
    prefix = f'MOBILE_{app_key.upper()}'
    return {
        'min_version': os.environ.get(f'{prefix}_MIN_VERSION') or '1.0.0',
        'latest_version': os.environ.get(f'{prefix}_LATEST_VERSION') or '1.0.0',
        'store_url': os.environ.get(f'{prefix}_STORE_URL') or None,
    }


# App Version
APP_VERSION = '1.6.0'
APP_RELEASE_DATE = '2026-09-20'

class Config:
    # Flask
    SECRET_KEY = os.environ.get('SECRET_KEY')
    if not SECRET_KEY:
        raise ValueError(
            "SECRET_KEY no está configurada. "
            "Establece SECRET_KEY en el archivo .env o como variable de entorno."
        )
    
    # Database
    SQLALCHEMY_DATABASE_URI = os.environ.get('DATABASE_URL') or 'postgresql+psycopg2://localhost/orderfox'
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    # Pool acotado: hosts free-tier (p.ej. max_user_connections=10) se saturan
    # con el default de SQLAlchemy (pool_size=5 + max_overflow=10 por proceso).
    # Las opciones de QueuePool solo aplican a motores con pool (MySQL/Postgres),
    # no a sqlite:// (StaticPool) que usa la suite de tests.
    _is_sqlite = (SQLALCHEMY_DATABASE_URI or '').startswith('sqlite')
    SQLALCHEMY_ENGINE_OPTIONS = {
        "pool_recycle": 280,
        "pool_pre_ping": True,
        **(
            {} if _is_sqlite else {
                "pool_size": int(os.environ.get('DB_POOL_SIZE', '2')),
                "max_overflow": int(os.environ.get('DB_MAX_OVERFLOW', '1')),
                "pool_timeout": int(os.environ.get('DB_POOL_TIMEOUT', '30')),
            }
        ),
    }
    
    # Google Routes API (VLZ-55). Clave solo server-side; jamás en el cliente móvil.
    GOOGLE_ROUTES_API_KEY = os.environ.get('GOOGLE_ROUTES_API_KEY')

    # Apps móviles (VLZ-53 [1.6], M6): versión mínima soportada y última
    # publicada por app. La consulta es pública — se hace antes del login.
    MOBILE_APP_VERSIONS = {key: _mobile_app_versions(key)
                           for key in ('clientes', 'comercios', 'repartidores')}

    # Mercado Pago
    MP_ACCESS_TOKEN = os.environ.get('MP_ACCESS_TOKEN')
    MP_PUBLIC_KEY = os.environ.get('MP_PUBLIC_KEY')
    MP_WEBHOOK_SECRET = os.environ.get('MP_WEBHOOK_SECRET')
    # Marketplace Connect aislado del cobro SaaS; preparación sandbox deshabilitada.
    MP_CONNECT_CLIENT_ID = os.environ.get('MP_CONNECT_CLIENT_ID')
    MP_CONNECT_CLIENT_SECRET = os.environ.get('MP_CONNECT_CLIENT_SECRET')
    MP_CONNECT_REDIRECT_URI = os.environ.get('MP_CONNECT_REDIRECT_URI')
    MP_CONNECT_ENCRYPTION_KEY = os.environ.get('MP_CONNECT_ENCRYPTION_KEY')
    MP_CONNECT_REQUESTS_ENABLED = _env_flag('MP_CONNECT_REQUESTS_ENABLED', False)
    MP_CONNECT_REVOCATION_WORKER_ENABLED = _env_flag('MP_CONNECT_REVOCATION_WORKER_ENABLED', False)
    MP_CONNECT_WEBHOOK_SECRET = os.environ.get('MP_CONNECT_WEBHOOK_SECRET')
    MP_CONNECT_CHECKOUT_SUCCESS_URL = os.environ.get('MP_CONNECT_CHECKOUT_SUCCESS_URL')
    MP_CONNECT_CHECKOUT_PENDING_URL = os.environ.get('MP_CONNECT_CHECKOUT_PENDING_URL')
    MP_CONNECT_CHECKOUT_FAILURE_URL = os.environ.get('MP_CONNECT_CHECKOUT_FAILURE_URL')
    
    # Soporte y Globales
    SUPPORT_EMAIL = os.environ.get('SUPPORT_EMAIL') or 'soporte@velzia.com'
    SUPPORT_PHONE = os.environ.get('SUPPORT_PHONE') or '+573000000000'
    BASE_URL = os.environ.get('BASE_URL') # URL base para QRs y links de Flask (ngrok o dominio)
    ASTRO_BASE_URL = os.environ.get('ASTRO_BASE_URL') # Origen del frontend Astro (menú público)
    # Landing pública (Astro en Vercel). La raíz '/' de Flask redirige aquí (301).
    LANDING_URL = os.environ.get('LANDING_URL') or 'https://menu.velzia.shop/'

    # Configuración de Archivos
    UPLOAD_FOLDER = os.path.join('app', 'static', 'uploads')
    MAX_CONTENT_LENGTH = 16 * 1024 * 1024  # 16MB

    # Clerk Configuration
    CLERK_PUBLISHABLE_KEY = os.environ.get('CLERK_PUBLISHABLE_KEY') or os.environ.get('NEXT_PUBLIC_CLERK_PUBLISHABLE_KEY')
    CLERK_SECRET_KEY = os.environ.get('CLERK_SECRET_KEY')
    CLERK_JWT_ISSUER = os.environ.get('CLERK_JWT_ISSUER') or 'https://oriented-tortoise-50.clerk.accounts.dev'
    CLERK_WEBHOOK_SECRET = os.environ.get('CLERK_WEBHOOK_SECRET')

    # Cloudinary Configuration
    CLOUDINARY_CLOUD_NAME = os.environ.get('CLOUDINARY_CLOUD_NAME')
    CLOUDINARY_API_KEY = os.environ.get('CLOUDINARY_API_KEY')
    CLOUDINARY_API_SECRET = os.environ.get('CLOUDINARY_API_SECRET')

    # Scanner IA Integration
    # En producción configurar como https://velzia.co/scanner-IA
    SCANNER_IA_URL = os.environ.get('SCANNER_IA_URL') or 'http://localhost:3000'
    SERVICE_API_KEY = os.environ.get('SERVICE_API_KEY')

    # Copilot VZ (DeepSeek AI) Integration
    DEEPSEEK_API_KEY = os.environ.get('DEEPSEEK_API_KEY')
    DEEPSEEK_API_URL = os.environ.get('DEEPSEEK_API_URL') or 'https://api.deepseek.com/v1/chat/completions'
    DEEPSEEK_MODEL = os.environ.get('DEEPSEEK_MODEL') or 'deepseek-v4-flash'

    # Copilot VZ — Control de costo por conversación
    # Nº de seguimientos gratis por bloque de análisis (1 token por bloque).
    # Al llegar al tope, el siguiente mensaje consume un token nuevo (bloque nuevo).
    COPILOT_MAX_FOLLOW_UPS = int(os.environ.get('COPILOT_MAX_FOLLOW_UPS', '4'))
    # Seguimientos gratis para plan Elite (más generoso que el resto).
    COPILOT_MAX_FOLLOW_UPS_ELITE = int(os.environ.get('COPILOT_MAX_FOLLOW_UPS_ELITE', '8'))
    # Máx. mensajes de historial enviados al LLM por llamada (control de tokens).
    # Aplica a TODOS los planes, incluido Elite.
    COPILOT_MAX_HISTORY_MESSAGES = int(os.environ.get('COPILOT_MAX_HISTORY_MESSAGES', '15'))

    # Copilot VZ — Búsqueda web en tiempo real (Tavily)
    TAVILY_API_KEY = os.environ.get('TAVILY_API_KEY', '')
    TAVILY_MONTHLY_LIMIT = int(os.environ.get('TAVILY_MONTHLY_LIMIT', '1000'))

    # AutoPhoto — Fotos automáticas para productos sin imagen
    UNSPLASH_ACCESS_KEY = os.environ.get('UNSPLASH_ACCESS_KEY')
    GEMINI_API_KEY = os.environ.get('GEMINI_API_KEY')
    AUTOPHOTO_ENABLED = os.environ.get('AUTOPHOTO_ENABLED', 'true').lower() in ('1', 'true', 'yes', 'on')

    # JWT Configuration (Mobile API)
    JWT_SECRET_KEY = os.environ.get('JWT_SECRET_KEY') or os.environ.get('SECRET_KEY')
    JWT_ACCESS_TOKEN_EXPIRES = timedelta(hours=24)
    JWT_REFRESH_TOKEN_EXPIRES = timedelta(days=7)

    # CSRF: disable default check; we run it manually for non-API routes
    WTF_CSRF_CHECK_DEFAULT = False

    # Session cookies
    SESSION_COOKIE_HTTPONLY = True
    # SECURE por entorno (VLZ-11): por defecto = not FLASK_DEBUG — el mismo
    # criterio que HSTS en app/__init__.py. Producción (FLASK_DEBUG=False,
    # Dockerfile) => True; local (.env con FLASK_DEBUG=True) => False, porque
    # el navegador ignoraría una cookie Secure sobre http://. Anulable en
    # cualquier entorno con SESSION_COOKIE_SECURE=true|false.
    SESSION_COOKIE_SECURE = _env_flag(
        'SESSION_COOKIE_SECURE', not _env_flag('FLASK_DEBUG', False))
    # SAMESITE por entorno (VLZ-11): Lax es la revisión — Strict rompe los
    # retornos de pago (Mercado Pago navega de vuelta top-level) y los enlaces
    # de correo/WhatsApp al panel: llegarían sin sesión. Lax ya bloquea el CSRF
    # cross-site en métodos mutantes. Valores válidos: Lax | Strict | None.
    _samesite = (os.environ.get('SESSION_COOKIE_SAMESITE') or 'Lax').strip().capitalize()
    SESSION_COOKIE_SAMESITE = _samesite if _samesite in ('Lax', 'Strict', 'None') else 'Lax'

    # Correo (Gmail SMTP) — reemplaza el envío que hacía n8n
    MERCHANT_EVIDENCE_KEY = os.environ.get('MERCHANT_EVIDENCE_KEY')
    MERCHANT_CONTRACT_FILE = os.environ.get('MERCHANT_CONTRACT_FILE')
    MERCHANT_CONTRACT_VERSION = os.environ.get('MERCHANT_CONTRACT_VERSION')
    # Preparación autorizada; habilitar solicitudes requiere aprobar cuenta/coste.
    TRUORA_API_KEY = os.environ.get('TRUORA_API_KEY')
    TRUORA_REQUESTS_ENABLED = _env_flag('TRUORA_REQUESTS_ENABLED', False)

    MAIL_SERVER = os.environ.get('MAIL_SERVER') or 'smtp.gmail.com'
    MAIL_PORT = int(os.environ.get('MAIL_PORT') or 587)
    MAIL_USE_TLS = os.environ.get('MAIL_USE_TLS', 'true').lower() in ('1', 'true', 'yes', 'on')
    MAIL_USERNAME = os.environ.get('MAIL_USERNAME')
    MAIL_PASSWORD = os.environ.get('MAIL_PASSWORD')
    MAIL_DEFAULT_SENDER = os.environ.get('MAIL_DEFAULT_SENDER') or os.environ.get('MAIL_USERNAME')

    # Sentry (error tracking)
    SENTRY_DSN = os.environ.get('SENTRY_DSN')

    # Logging
    LOG_LEVEL = os.environ.get('LOG_LEVEL', 'INFO').upper()
    LOG_FORMAT = os.environ.get('LOG_FORMAT', 'json')
