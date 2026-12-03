"""VLZ-52: pin escrito y clasificado por PostGIS, no por texto ni datos del cliente."""
import uuid

import pytest
from geoalchemy2.elements import WKTElement
from sqlalchemy import text

pytestmark = pytest.mark.integration


def test_saved_pin_boundary_and_extended_persist_independently(scenario):
    from app.models import DeliveryZone, db

    with scenario.app.app_context():
        zone = DeliveryZone(city='Synthetic', name=uuid.uuid4().hex, base_fee=5000,
                            is_active=True, polygon=WKTElement(
                                'POLYGON((20 10,21 10,21 11,20 11,20 10))', srid=4326))
        db.session.add(zone)
        db.session.commit()
        zone_id = zone.id
    before = scenario.observe()
    path = '/api/v1/marketplace/cart/addresses'
    with scenario.app.test_client() as client:
        response = client.post(path, headers=scenario.headers, json={
            'label': 'Prueba', 'address': 'Dirección sintética sin validez comercial',
            'lat': 10, 'lng': 20, 'zone_id': 99999, 'customer_id': 99999,
        })
        assert response.status_code == 201, response.get_json()
        address_id = response.get_json()['data']['id']
        with scenario.observer.connect() as connection:
            row = connection.execute(text(
                'SELECT customer_id,zone_id,ST_Y(location),ST_X(location) '
                'FROM customer_addresses WHERE id=:id'), {'id': address_id}).one()
            assert tuple(row) == (scenario.customer_id, zone_id, 10, 20)
        response = client.patch(f'{path}/{address_id}', headers=scenario.headers,
                                json={'lat': 12, 'lng': 22})
        assert response.status_code == 200
        with scenario.observer.connect() as connection:
            row = connection.execute(text(
                'SELECT customer_id,zone_id,ST_Y(location),ST_X(location) '
                'FROM customer_addresses WHERE id=:id'), {'id': address_id}).one()
            assert tuple(row) == (scenario.customer_id, None, 12, 22)
        precise = client.post(path, headers=scenario.headers, json={
            'label': 'Precisión', 'address': 'Dirección sintética', 'lat': 1e-7, 'lng': -1e-7,
        })
        assert precise.status_code == 201, precise.get_json()
        assert precise.get_json()['data']['lat'] == pytest.approx(1e-7)
        with scenario.observer.connect() as connection:
            point = connection.execute(text(
                'SELECT ST_Y(location),ST_X(location) FROM customer_addresses WHERE id=:id'),
                {'id': precise.get_json()['data']['id']}).one()
            assert tuple(point) == pytest.approx((1e-7, -1e-7))
    after = scenario.observe()
    assert {k: v for k, v in before.items() if k != 'backend'} == {
        k: v for k, v in after.items() if k != 'backend'
    }
