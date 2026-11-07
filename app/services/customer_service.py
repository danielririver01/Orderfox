"""
CustomerService — Identidad del actor cliente del marketplace (VLZ-50 / [1.3]).

El cliente final NO vive en `users`: esa tabla tiene semántica de staff
(`restaurant_id`, `pin_hash`, roles) y cada pantalla del panel la consulta
(decisión B1 de MAPA-DE-BRECHAS.md). Se guarda en `customers` y se enlaza
por `clerk_id`, usando el mismo puente `POST /api/auth/mobile_sync`
(Clerk → JWT propio, decisión M3 de ARQUITECTURA-MOVIL.md).

Pattern: @staticmethod methods returning (result, None) / (None, error_dict).
"""
from sqlalchemy.exc import IntegrityError

from app.models import Customer, db


class CustomerService:
    """Registro y lookup del cliente final (tabla `customers`)."""

    # ── Lookup ──────────────────────────────────────────────

    @staticmethod
    def find_by_clerk_id(clerk_id):
        """Cliente por `clerk_id` o None."""
        if not clerk_id:
            return None
        return Customer.query.filter_by(clerk_id=clerk_id).first()

    # ── Sync (login / registro en el primer acceso) ─────────

    @staticmethod
    def sync_or_create_customer(clerk_id, name=None, phone=None, email=None):
        """Devuelve el cliente del `clerk_id`, creándolo en el primer login.

        El registro solo ocurre si todavía no existe y llegan `name` + `phone`
        (los que la app de clientes pide en el alta). Un login posterior con el
        mismo `clerk_id` reutiliza la fila: nunca se duplican clientes.

        Returns:
            (customer, is_new, None)            on success
            (None, False, error_dict)           on failure
        """
        if not clerk_id:
            return None, False, {
                'error_code': 'MISSING_CLERK_ID',
                'message': 'Identidad de Clerk requerida.',
            }

        customer = CustomerService.find_by_clerk_id(clerk_id)
        if customer:
            if not customer.is_active:
                return None, False, {
                    'error_code': 'CUSTOMER_DISABLED',
                    'message': 'Tu cuenta está desactivada. Contacta a soporte.',
                }
            return customer, False, None

        name = (name or '').strip()
        phone = (phone or '').strip()
        if not name or not phone:
            return None, False, {
                'error_code': 'MISSING_REGISTRATION_DATA',
                'message': 'Nombre y teléfono son requeridos para crear tu cuenta.',
            }

        customer = Customer(
            clerk_id=clerk_id,
            name=name[:120],
            phone=phone[:30],
            email=(email or '').strip().lower()[:254] or None,
        )
        db.session.add(customer)
        try:
            db.session.commit()
        except IntegrityError:
            # Dos primeros logins simultáneos con el mismo clerk_id: gana uno,
            # el otro reutiliza la fila creada (el índice único es la red).
            db.session.rollback()
            customer = CustomerService.find_by_clerk_id(clerk_id)
            if not customer:
                return None, False, {
                    'error_code': 'CUSTOMER_SYNC_FAILED',
                    'message': 'No fue posible crear tu cuenta. Intenta de nuevo.',
                }
            return customer, False, None

        return customer, True, None
