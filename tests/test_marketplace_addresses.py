"""VLZ-52: direcciones privadas; el pin persistido determina la cotización."""
# Fixtures compartidas por nombre.
# ruff: noqa: F811
import pytest
from flask_jwt_extended import create_access_token
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import Customer, CustomerAddress, Order
from tests.test_marketplace_checkout import _auth, _body, buyer, shop  # noqa: F401

URL = '/api/v1/marketplace/cart/addresses'
PAYLOAD = {'label': 'Casa', 'address': 'Dirección sintética',
           'lat': 6.259, 'lng': -75.57, 'instructions': 'Portería'}


def observed(db):
    with Session(db.engine) as observer:
        return [tuple(row) for row in observer.execute(select(
            CustomerAddress.id, CustomerAddress.customer_id, CustomerAddress.label,
            CustomerAddress.address, CustomerAddress.location,
            CustomerAddress.instructions, CustomerAddress.zone_id,
            CustomerAddress.is_default,
        ).order_by(CustomerAddress.id))]


def test_save_and_move_pin_requotes_without_orders(client, db, buyer, shop):
    headers = _auth(buyer)
    response = client.post(URL, json=PAYLOAD, headers=headers)
    assert response.status_code == 201
    address = response.get_json()['data']
    assert address['lat'] == PAYLOAD['lat'] and address['lng'] == PAYLOAD['lng']
    assert address['has_coordinates']
    rows = observed(db)
    assert len(rows) == 1 and rows[0][1] == buyer.id
    assert rows[0][2:4] == ('Casa', 'Dirección sintética')
    store, product, _ = shop
    body = _body(store, product, delivery={'address_id': address['id']})
    first = client.post('/api/v1/marketplace/cart/quote', json=body, headers=headers)
    assert first.status_code == 200
    moved = client.patch(f"{URL}/{address['id']}", json={'lat': 6.34, 'lng': -75.57}, headers=headers)
    assert moved.status_code == 200
    second = client.post('/api/v1/marketplace/cart/quote', json=body, headers=headers)
    assert second.status_code == 200
    assert second.get_json()['data']['delivery']['distance_km'] > first.get_json()['data']['delivery']['distance_km']
    assert second.get_json()['data']['total'] > first.get_json()['data']['total']
    assert second.get_json()['data']['delivery']['zone'] == 'extended'
    assert observed(db)[0][4] != rows[0][4]
    assert observed(db)[0][2:4] == rows[0][2:4]
    with Session(db.engine) as observer:
        assert observer.query(Order).count() == 0
    listing = client.get(URL, headers=headers).get_json()['data']
    assert listing[0]['lat'] == 6.34 and listing[0]['lng'] == -75.57


def test_cannot_edit_or_enumerate_another_customer_address(client, db, buyer):
    other = Customer(name='Otro cliente sintético', phone='0000000')
    db.session.add(other)
    db.session.commit()
    created = client.post(URL, json=PAYLOAD, headers=_auth(other))
    assert created.status_code == 201
    address_id = created.get_json()['data']['id']
    before = observed(db)
    forbidden = client.patch(f'{URL}/{address_id}', json={'address': 'Cambio ajeno'}, headers=_auth(buyer))
    missing = client.patch(f'{URL}/{address_id + 99999}', json={'address': 'Cambio ajeno'}, headers=_auth(buyer))
    assert forbidden.status_code == missing.status_code == 404
    assert forbidden.get_json() == missing.get_json()
    assert observed(db) == before
    assert client.get(URL, headers=_auth(buyer)).get_json()['data'] == []


def test_identity_and_zone_are_server_controlled(client, db, buyer):
    response = client.post(URL, json={**PAYLOAD, 'customer_id': 99999, 'zone_id': 99999}, headers=_auth(buyer))
    assert response.status_code == 201
    rows = observed(db)
    assert rows[0][1] == buyer.id and rows[0][6] is None


@pytest.mark.parametrize('lat,lng', [(0, 0), (-90, -180), (90, 180), (1e-7, -1e-7)])
def test_valid_coordinate_limits_remain_usable(client, db, buyer, lat, lng):
    response = client.post(URL, json={**PAYLOAD, 'lat': lat, 'lng': lng}, headers=_auth(buyer))
    assert response.status_code == 201
    address = response.get_json()['data']
    assert address['has_coordinates']
    assert address['lat'] == pytest.approx(lat)
    assert address['lng'] == pytest.approx(lng)


@pytest.mark.parametrize('method,path', [('post', URL), ('patch', URL + '/1')])
def test_only_active_customer_can_write(client, db, buyer, method, path):
    request = getattr(client, method)
    assert request(path, json=PAYLOAD).status_code == 401
    panel = create_access_token(identity=str(buyer.id))
    assert request(path, json=PAYLOAD, headers={'Authorization': 'Bearer ' + panel}).status_code == 401
    headers = _auth(buyer)
    buyer.is_active = False
    db.session.commit()
    assert request(path, json=PAYLOAD, headers=headers).status_code == 401
    assert observed(db) == []


@pytest.mark.parametrize('changes', [
    {'label': ''}, {'label': 'x' * 81}, {'address': ''}, {'instructions': []},
    {'lat': True}, {'lat': 'NaN'}, {'lat': 91}, {'lng': -181}, {'lng': None},
])
def test_invalid_data_never_persists(client, db, buyer, changes):
    response = client.post(URL, json={**PAYLOAD, **changes}, headers=_auth(buyer))
    assert response.status_code == 400
    assert response.get_json()['error_code'] == 'INVALID_ADDRESS'
    assert observed(db) == []


def test_partial_invalid_edit_is_atomic(client, db, buyer):
    headers = _auth(buyer)
    created = client.post(URL, json=PAYLOAD, headers=headers)
    assert created.status_code == 201
    path = f"{URL}/{created.get_json()['data']['id']}"
    before = observed(db)
    for changes in ({'lat': 6.30}, {'label': 'Cambio', 'lat': 999, 'lng': 0}, {}, []):
        response = client.patch(path, json=changes, headers=headers)
        assert response.status_code == 400
        assert observed(db) == before
    assert client.patch(path, json={'instructions': None}, headers=headers).status_code == 200
    assert observed(db)[0][5] is None
