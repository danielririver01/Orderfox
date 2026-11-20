from flask_jwt_extended import get_jwt_identity, verify_jwt_in_request

from app.models import User
from app.utils.restaurant import get_current_restaurant


def resolve_user_from_identity(identity):
    """User del panel para una identity JWT, o None.

    Solo las identities numéricas (`str(user.id)`) pertenecen a `users`.
    El cliente del marketplace usa `customer:<id>` (VLZ-50): jamás se resuelve
    como usuario del SaaS, ni aunque un id numérico coincida.
    """
    if identity is None or not str(identity).isdigit():
        return None
    return User.query.get(int(identity))


def get_current_user_jwt():
    try:
        verify_jwt_in_request()
    except Exception:
        return None
    return resolve_user_from_identity(get_jwt_identity())


def get_current_customer_jwt():
    """Cliente del marketplace autenticado con su JWT propio, o None.

    Identidad con formato `customer:<id>` emitida por `/api/auth/mobile-sync`
    (VLZ-50). Devuelve None para tokens de usuario del panel o inválidos.
    """
    try:
        verify_jwt_in_request()
    except Exception:
        return None

    identity = str(get_jwt_identity() or '')
    if not identity.startswith('customer:'):
        return None
    try:
        customer_id = int(identity.split(':', 1)[1])
    except (ValueError, IndexError):
        return None

    from app.models import Customer
    return Customer.query.get(customer_id)


def get_current_restaurant_jwt():
    user = get_current_user_jwt()
    if user and user.restaurant:
        return user.restaurant
    # Fallback a la sesión del navegador (web sin JWT).
    return get_current_restaurant()
