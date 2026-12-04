"""UI de producto y API real aisladas, con resultados expresamente sintéticos."""
import io
from datetime import time

from flask import jsonify, redirect, request, session
from PIL import Image
from werkzeug.datastructures import FileStorage

from tests.browser.merchant_dossier_server import app, service

lose_next_resolution = False

with app.app_context():
    from app.models import (
        BusinessHour,
        MarketplaceCategory,
        Restaurant,
        RestaurantMarketplaceCategory,
        User,
        db,
    )
    from app.models.merchant_dossier import MerchantDossier
    from app.models.merchant_exception import MerchantException
    from app.services.merchant_exception_service import record_exception

    category = MarketplaceCategory.query.first()
    operator_id = User.query.filter_by(username='operator').one().id
    image = io.BytesIO()
    Image.new('RGB', (80, 80), '#c4f45d').save(image, format='PNG')
    for index, name in enumerate(('Café del Parque · muestra', 'Tienda La Esquina · muestra', 'Pendiente sin excepción · muestra')):
        if index == 0:
            owner = User.query.filter_by(username='owner').one()
            store = owner.restaurant
            store.name = name
        else:
            store = Restaurant(name=name, slug=f'control-synthetic-{index}', whatsapp_phone='3000000000',
                               address='Dirección ficticia', location='POINT(-75 5)', marketplace_enabled=False)
            db.session.add(store)
            db.session.flush()
            owner = User(username=f'synthetic-{index}', email=f'synthetic-{index}@example.test',
                         password='test-only', role='owner', restaurant_id=store.id)
            db.session.add_all([owner, BusinessHour(restaurant_id=store.id, weekday=0, opens_at=time(8), closes_at=time(18)),
                                RestaurantMarketplaceCategory(restaurant_id=store.id, category_id=category.id)])
        db.session.commit()
        files = {kind: FileStorage(stream=io.BytesIO(image.getvalue()), filename=kind + '.png') for kind in ('identity', 'selfie')}
        row = service.create(owner, {'legal_name': f'Persona ficticia {index}', 'document_id': 'MUESTRA-SIN-VALIDEZ', 'device': 'QA Control'}, files)
        import json
        service.accept_authenticated(owner, row.id, json.loads(row.snapshot)['contract']['sha256'],
                                     session_id='synthetic-control-session', device='QA Control')
        if index < 2:
            record_exception(row.id, issue_code='identity_mismatch' if index == 0 else 'possible_duplicate',
                finding='El nombre del responsable no coincide con el documento.' if index == 0 else 'El documento está vinculado a otra cuenta.',
                checks={'identity_matches': 'attention' if index == 0 else 'passed', 'selfie_matches': 'passed', 'documents_valid': 'passed'},
                source='synthetic', source_reference=f'control-fixture-{index}',
                account_id=f'merchant-{store.id}-dossier-{row.id}')


@app.get('/__test__/control-login')
def control_login():
    session['user_id'] = operator_id
    return redirect('/api/v1/marketplace/operator/control')


@app.get('/__test__/state')
def state():
    return jsonify(testing=True, pending=MerchantDossier.query.filter_by(status='pending').count(),
                   open_cases=MerchantException.query.filter_by(status='open').count(),
                   cases=[{'id': case.id, 'status': case.status, 'decision': case.decision, 'reason': case.reason,
                           'resolved_by': case.resolved_by} for case in MerchantException.query.order_by(MerchantException.id)],
                   published=[store.name for store in Restaurant.query.filter_by(marketplace_enabled=True)])


@app.post('/api/__test__/lose-next-resolution')
def lose_resolution():
    global lose_next_resolution
    lose_next_resolution = True
    return jsonify(testing=True)


@app.after_request
def simulate_lost_resolution_response(response):
    global lose_next_resolution
    if lose_next_resolution and request.path.endswith('/resolve') and response.status_code == 200:
        lose_next_resolution = False
        response.status_code = 503
        response.set_data('{"success":false,"message":"Respuesta sintética perdida después de guardar"}')
    return response


if __name__ == '__main__':
    app.run(host='127.0.0.1', port=5099, use_reloader=False, debug=False)
