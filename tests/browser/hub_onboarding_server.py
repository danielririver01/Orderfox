"""Alta Hub real contra SQLite temporal. Clerk y correo son dependencias sintéticas."""
import io
import json
import re
import tempfile
from pathlib import Path
from unittest.mock import Mock, patch

from tests import isolation

isolation.install()
workspace = tempfile.TemporaryDirectory(prefix='velzia-hub-qa-')

from flask import jsonify, request
from flask_cors import CORS
from flask_jwt_extended import create_access_token
from PIL import Image

from app import create_app
from app.models import MarketplaceCategory, Restaurant, User, db
from app.models.merchant_dossier import MerchantDossier

app = create_app({
    'TESTING': True, 'SQLALCHEMY_DATABASE_URI': 'sqlite:///' + str(Path(workspace.name) / 'hub.db').replace('\\', '/'),
    'SECRET_KEY': 'synthetic-hub-only', 'JWT_SECRET_KEY': 'synthetic-hub-jwt-key-longer-than-32-chars',
    'WTF_CSRF_ENABLED': False, 'RATELIMIT_ENABLED': False,
    'MERCHANT_EVIDENCE_KEY': 'synthetic-hub-evidence-longer-than-32-chars',
    'CLERK_SECRET_KEY': 'synthetic-clerk-only',
})
CORS(app, origins=['http://localhost:8091', 'http://127.0.0.1:8091'])
agreement = Path(workspace.name) / 'agreement.md'
agreement.write_text('ACUERDO SINTÉTICO DE PRUEBAS v1.0\nSin validez comercial.\nCondiciones de ejemplo para probar aceptación y constancia.', encoding='utf8')
app.config.update(MERCHANT_CONTRACT_FILE=str(agreement), MERCHANT_CONTRACT_VERSION='QA-1')
mail = []
lose_next_upload = False


def seed():
    global lose_next_upload
    lose_next_upload = False
    db.drop_all()
    db.create_all()
    store = Restaurant(name='Comercio sintético Hub', slug='hub-test', whatsapp_phone='3000000000',
                       marketplace_enabled=False, marketplace_status='none', is_active=False)
    db.session.add(store)
    db.session.flush()
    owner = User(username='hub-owner', email='hub-owner@example.test', password='not-a-real-login',
                 clerk_id='clerk-hub-existing', role='owner', restaurant_id=store.id)
    operator = User(username='hub-operator', email='hub-operator@example.test', password='not-a-real-login', role='operator')
    db.session.add_all([owner, operator, MarketplaceCategory(name='Café', slug='cafe-hub'), MarketplaceCategory(name='Tiendas', slug='tiendas-hub')])
    db.session.commit()
    mail.clear()


with app.app_context():
    seed()


@app.post('/api/__test__/reset')
def reset():
    seed()
    app.config['MERCHANT_CONTRACT_FILE'] = str(agreement)
    return jsonify(testing=True)


@app.post('/api/__test__/contract')
def contract_state():
    app.config['MERCHANT_CONTRACT_FILE'] = str(agreement) if request.get_json().get('available') else None
    return jsonify(testing=True)


@app.post('/api/__test__/lose-next-upload')
def lose_upload():
    global lose_next_upload
    lose_next_upload = True
    return jsonify(testing=True)


@app.after_request
def simulate_lost_upload_response(response):
    global lose_next_upload
    if lose_next_upload and request.path.endswith('/merchant/dossiers') and request.method == 'POST' and response.status_code == 201:
        lose_next_upload = False
        response.status_code = 503
        response.set_data(json.dumps({'success': False, 'message': 'Fallo sintético después de persistir'}))
    return response


@app.get('/__test__/state')
def state():
    owner = User.query.filter_by(clerk_id='clerk-hub-existing').one()
    operator = User.query.filter_by(role='operator').one()
    rows = MerchantDossier.query.order_by(MerchantDossier.id).all()
    return jsonify(testing=True, mail=mail, store_id=owner.restaurant_id,
                   stores=[{'id': store.id, 'published': store.marketplace_enabled, 'status': store.marketplace_status,
                            'address': store.address, 'location': str(store.location) if store.location else None}
                           for store in Restaurant.query.all()],
                   dossiers=[{'id': row.id, 'status': row.status, 'accepted': bool(row.accepted_at),
                              'documents': [doc.kind for doc in row.documents], 'snapshot': json.loads(row.snapshot)} for row in rows],
                   operator_token=create_access_token(identity=str(operator.id), additional_claims={'actor': 'user'}))


def verify_clerk(token):
    return {'existing-synthetic-hub': 'clerk-hub-existing', 'new-synthetic-hub': 'clerk-hub-new'}.get(token)


def clerk_response(*args, **kwargs):
    return Mock(status_code=200, json=lambda: {'primary_email_address_id': 'test-email', 'email_addresses': [
        {'id': 'test-email', 'email_address': 'hub-new@example.test', 'verification': {'status': 'verified'}}]})


def capture_email(*args, **kwargs):
    mail.append(re.search(r'\b\d{6}\b', args[3]).group())
    return True


if __name__ == '__main__':
    output = Path('.pytest_cache/hub-onboarding')
    output.mkdir(parents=True, exist_ok=True)
    image = io.BytesIO()
    Image.new('RGB', (80, 80), '#c4f45d').save(image, format='PNG')
    (output / 'documento-sintetico.png').write_bytes(image.getvalue())
    with patch('app.services.token_service.TokenService.verify_clerk_jwt', side_effect=verify_clerk), \
            patch('app.services.merchant_dossier_service.send_email', side_effect=capture_email), \
            patch('app.services.merchant_registration_service.requests.get', side_effect=clerk_response):
        app.run(host='127.0.0.1', port=5100, use_reloader=False, debug=False)
