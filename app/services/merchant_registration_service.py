"""Registro solo marketplace: Clerk verificado, sin alta ni crédito SaaS."""
import secrets
from datetime import datetime, timezone

import requests
from flask import current_app
from sqlalchemy.exc import IntegrityError
from werkzeug.security import generate_password_hash

from app.models import Restaurant, User, db
from app.services.token_service import TokenService


class RegistrationError(ValueError):
    def __init__(self, message, status):
        super().__init__(message)
        self.status = status


def _verified_email(clerk_id):
    secret = current_app.config.get('CLERK_SECRET_KEY')
    if not secret:
        raise RegistrationError('El registro no está disponible en este momento', 503)
    try:
        response = requests.get(f'https://api.clerk.com/v1/users/{clerk_id}',
                                headers={'Authorization': f'Bearer {secret}'}, timeout=10)
        if response.status_code != 200:
            raise RegistrationError('No pudimos comprobar tu cuenta', 503)
        data = response.json()
    except (requests.RequestException, ValueError) as exc:
        raise RegistrationError('No pudimos comprobar tu cuenta', 503) from exc
    primary = next((email for email in data.get('email_addresses', [])
                    if email.get('id') == data.get('primary_email_address_id')), {})
    address = primary.get('email_address', '')
    if primary.get('verification', {}).get('status') != 'verified' or not address or len(address) > 120:
        raise RegistrationError('Verifica tu correo antes de registrar el comercio', 403)
    return address.strip().lower()


def register(data):
    if not isinstance(data, dict):
        raise RegistrationError('Se requiere un objeto JSON', 400)
    token = data.get('clerk_token')
    clerk_id = TokenService.verify_clerk_jwt(token) if isinstance(token, str) and token else None
    if not clerk_id:
        raise RegistrationError('Inicia sesión con una cuenta verificada', 401)
    user = User.query.filter_by(clerk_id=clerk_id).first()
    if user and (user.role != 'owner' or not user.is_active):
        raise RegistrationError('Esta cuenta no puede registrar un comercio', 403)
    if user and user.restaurant_id:
        return user.restaurant, False
    name, phone = data.get('store_name'), data.get('phone')
    if not isinstance(name, str) or not 2 <= len(name.strip()) <= 100:
        raise RegistrationError('Indica un nombre de comercio de 2 a 100 caracteres', 400)
    if not isinstance(phone, str) or not 7 <= len(phone.strip()) <= 20:
        raise RegistrationError('Indica el teléfono del comercio', 400)
    email = _verified_email(clerk_id)
    collision = User.query.filter_by(email=email).first()
    if collision and collision.id != getattr(user, 'id', None):
        raise RegistrationError('Este correo ya tiene otra cuenta. Accede con su identidad original o contacta a soporte', 409)
    store = Restaurant(name=name.strip(), slug='hub-' + secrets.token_hex(12),
                       whatsapp_phone=phone.strip(), is_active=False,
                       subscription_state='dormant', dormant_at=datetime.now(timezone.utc),
                       subscription_expires_at=None, marketplace_enabled=False,
                       marketplace_status='none')
    try:
        db.session.add(store)
        db.session.flush()
        if user is None:
            user = User(username=name.strip()[:80], email=email, clerk_id=clerk_id,
                        password=generate_password_hash(secrets.token_urlsafe(32)), role='owner')
            db.session.add(user)
        user.restaurant_id = store.id
        db.session.commit()
        return store, True
    except IntegrityError:
        db.session.rollback()
        winner = User.query.filter_by(clerk_id=clerk_id, role='owner').first()
        if winner and winner.restaurant_id:
            return winner.restaurant, False
        raise RegistrationError('No pudimos registrar el comercio. Consulta el estado antes de reintentar', 409) from None
