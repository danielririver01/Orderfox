"""VLZ-80: asociación estable de expedientes privados con su comercio real."""
# Fixtures compartidas por nombre.
# ruff: noqa: F811
from flask_jwt_extended import create_access_token

from app.models import Restaurant, User
from app.models.merchant_dossier import MerchantDossier
from tests.test_marketplace_merchant_dossiers import (  # noqa: F401
    _accept,
    _checks,
    _create,
    _files,
    _prepare_store,
    setup,
)

ROOT = '/api/v1/marketplace'


def _headers(app, actor):
    with app.test_request_context():
        token = create_access_token(identity=str(actor.id), additional_claims={'actor': 'user'})
    return {'Authorization': 'Bearer ' + token}


def _other_owner(db, owner, category):
    # Un nombre coincidente no sirve para asociar personas o expedientes.
    store = Restaurant(name=owner.restaurant.name, slug='duplicate-name-dossier',
                       whatsapp_phone='3001234567')
    db.session.add(store)
    db.session.flush()
    other = User(username='other-dossier-owner', email='other@example.test',
                 password='test-only', role='owner', restaurant_id=store.id)
    db.session.add(other)
    _prepare_store(store, category.id)
    db.session.commit()
    return other


def test_create_and_private_lists_use_stored_store_id_not_submitted_id(setup, app, client, db):
    owner, operator, category = setup
    other = _other_owner(db, owner, category)
    other_row = _create(other)
    response = client.post(ROOT + '/merchant/dossiers', headers=_headers(app, owner), data={
        'legal_name': 'Persona Prueba', 'document_id': '12345', 'device': 'Prueba aislada',
        'restaurant_id': str(other.restaurant_id), **_files(),
    })
    assert response.status_code == 201, response.get_json()
    created = response.get_json()['data']
    assert created['restaurant_id'] == owner.restaurant_id
    assert db.session.get(MerchantDossier, created['id']).restaurant_id == owner.restaurant_id
    for actor, expected_id in ((owner, created['id']), (other, other_row.id)):
        own = client.get(ROOT + '/merchant/dossiers', headers=_headers(app, actor))
        assert own.status_code == 200
        assert 'no-store' in own.headers['Cache-Control']
        assert [(row['id'], row['restaurant_id']) for row in own.get_json()['data']] == [
            (expected_id, actor.restaurant_id),
        ]
    assert client.get(ROOT + '/merchant/dossiers').status_code == 401
    assert client.get(ROOT + '/merchant/dossiers', headers=_headers(app, operator)).status_code == 403


def test_operator_joins_profiles_by_id_and_review_retains_association(setup, app, client, db):
    owner, operator, category = setup
    other = _other_owner(db, owner, category)
    rows = [_accept(actor, _create(actor)) for actor in (owner, other)]
    headers = _headers(app, operator)
    queue_url = ROOT + '/operator/dossiers'
    assert client.get(queue_url).status_code == 401
    assert client.get(queue_url, headers=_headers(app, owner)).status_code == 403
    response = client.get(queue_url, headers=headers)
    assert response.status_code == 200
    expected = {row.id: row.restaurant_id for row in rows}
    assert {row['id']: row['restaurant_id'] for row in response.get_json()['data']} == expected
    profiles = client.get(ROOT + '/operator/pending', headers=headers)
    assert profiles.status_code == 200
    assert set(expected.values()) <= {store['id'] for store in profiles.get_json()['data']}
    reviewed = client.post(f'{queue_url}/{rows[0].id}/review', headers=headers, json={
        'checks': _checks(), 'reason': 'Comprobación manual sintética favorable',
    })
    assert reviewed.status_code == 200, reviewed.get_json()
    assert reviewed.get_json()['data']['restaurant_id'] == owner.restaurant_id
    assert reviewed.get_json()['data']['status'] == 'approved'
    remaining = client.get(queue_url, headers=headers).get_json()['data']
    assert [(row['id'], row['restaurant_id']) for row in remaining] == [(rows[1].id, other.restaurant_id)]


def test_published_contract_describes_store_id_on_dossier_responses(client):
    response = client.get(ROOT + '/openapi.json')
    assert response.status_code == 200
    paths = response.get_json()['paths']
    for route, verb, code, many in (
        ('/merchant/dossiers', 'get', '200', True),
        ('/merchant/dossiers', 'post', '201', False),
        ('/merchant/dossiers/{dossier_id}/accept', 'post', '200', False),
        ('/operator/dossiers', 'get', '200', True),
        ('/operator/dossiers/{dossier_id}/review', 'post', '200', False),
    ):
        operation = paths[route][verb]
        assert operation['security'] == [{'BearerAuth': []}]
        schema = operation['responses'][code]['content']['application/json']['schema']['properties']['data']
        if many:
            assert schema['type'] == 'array'
            schema = schema['items']
        assert 'restaurant_id' in schema['required']
        assert schema['properties']['restaurant_id']['type'] == 'integer'
