from flask_login import current_user
from werkzeug.exceptions import Forbidden

def verify_restaurant_access(restaurant_id):
    """
    Verifica que el usuario autenticado tiene acceso al restaurant_id solicitado.
    Lanza Forbidden si no tiene acceso o no está autenticado.
    """
    if not current_user or not current_user.is_authenticated:
        raise Forbidden("Usuario no autenticado")
    
    # Suponiendo que current_user tiene una relación o método para verificar acceso.
    # Si no existe, deberíamos implementarlo. 
    # Por ahora, verificamos si es el dueño o tiene permiso.
    if not current_user.has_access_to_restaurant(restaurant_id):
        raise Forbidden("No tienes permiso para acceder a este restaurante")
    
    return True
