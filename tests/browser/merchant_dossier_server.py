"""Servidor efímero de pruebas VLZ-80. Usa solo SQLite temporal y correo capturado."""
import os
import tempfile
from pathlib import Path
from unittest.mock import patch
from tests import isolation

isolation.install()

# Nunca usar el PostgreSQL ni el SMTP del entorno del propietario.
workspace = tempfile.TemporaryDirectory(prefix='velzia-dossier-test-')
os.environ['DATABASE_URL'] = 'sqlite:///' + str(Path(workspace.name) / 'test.db').replace('\\', '/')
os.environ['SECRET_KEY'] = 'local-test-only-secret'
os.environ['JWT_SECRET_KEY'] = 'local-test-jwt-key-long-enough-32-chars'
os.environ['RATELIMIT_STORAGE_URL'] = 'memory://'

from flask import jsonify
from flask_jwt_extended import create_access_token

from app import create_app
from app.models import (
    BusinessHour,
    MarketplaceCategory,
    Restaurant,
    RestaurantMarketplaceCategory,
    User,
    db,
)
from app.services import merchant_dossier_service as service

app = create_app({
    'TESTING': True,
    'SQLALCHEMY_DATABASE_URI': os.environ['DATABASE_URL'],
    'WTF_CSRF_ENABLED': False,
    'MERCHANT_EVIDENCE_KEY': 'local-test-evidence-key-longer-than-32-chars',
})
agreement = Path(workspace.name) / 'contract.md'
agreement.write_text('Acuerdo sintético para pruebas de aceptación. Sin validez comercial.', encoding='utf-8')
app.config.update(MERCHANT_CONTRACT_FILE=str(agreement), MERCHANT_CONTRACT_VERSION='TEST-1')
mail = []


def capture_email(*args, **kwargs):
    mail.append(args[3])
    return True


with app.app_context():
    from datetime import time
    db.create_all()
    store = Restaurant(name='Comercio sintético', slug='synthetic-dossier', whatsapp_phone='3001234567',
                       address='Calle de pruebas', location='POINT(-75 5)', marketplace_enabled=False)
    db.session.add(store)
    db.session.flush()
    owner = User(username='owner', email='owner@example.test', password='test-only',
                 role='owner', restaurant_id=store.id)
    operator = User(username='operator', email='operator@example.test', password='test-only', role='operator')
    category = MarketplaceCategory(name='Prueba', slug='prueba')
    db.session.add_all([owner, operator, category])
    db.session.flush()
    db.session.add_all([
        BusinessHour(restaurant_id=store.id, weekday=0, opens_at=time(8), closes_at=time(18)),
        RestaurantMarketplaceCategory(restaurant_id=store.id, category_id=category.id),
    ])
    db.session.commit()
    tokens = {role: create_access_token(identity=str(actor.id), additional_claims={'actor': 'user'})
              for role, actor in [('owner', owner), ('operator', operator)]}


@app.get('/__test__/session')
def test_session():
    return jsonify(tokens=tokens, mail=mail)


if __name__ == '__main__':
    with patch.object(service, 'send_email', side_effect=capture_email):
        app.run(host='127.0.0.1', port=5098, use_reloader=False)
