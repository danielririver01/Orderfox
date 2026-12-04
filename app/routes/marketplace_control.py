"""Shell web independiente de Control. Las operaciones usan las API existentes."""
from datetime import timedelta

from flask import Blueprint, jsonify, make_response, render_template, session
from flask_jwt_extended import create_access_token

from app.models import User, db

control_bp = Blueprint('marketplace_control', __name__)


@control_bp.get('/operator/control')
def control():
    user_id = session.get('user_id')
    user = db.session.get(User, user_id) if type(user_id) is int else None
    if user is None:
        return jsonify(success=False, message='Inicia sesión para entrar a Control'), 401
    if user.role != 'operator' or not user.is_active:
        return jsonify(success=False, message='Se requiere un operador activo'), 403
    # Memoria de la página; nunca localStorage, URL ni credencial de terceros.
    token = create_access_token(identity=str(user.id),
                                additional_claims={'actor': 'user'},
                                expires_delta=timedelta(minutes=15))
    response = make_response(render_template('marketplace-control/index.html', api_token=token))
    response.headers['Cache-Control'] = 'no-store, private'
    response.headers['X-Content-Type-Options'] = 'nosniff'
    return response
