"""VLZ-57: pin firmado, snapshot congelado e idempotencia en PostgreSQL real."""
import pytest
from sqlalchemy import text

pytestmark = pytest.mark.integration


def test_saved_pin_change_requotes_and_confirmed_order_keeps_original_point(scenario):
    api = '/api/v1/marketplace'
    before = scenario.observe()
    with scenario.app.test_client() as client:
        saved = client.post(api + '/cart/addresses', headers=scenario.headers, json={
            'label': 'Prueba', 'address': 'Dirección sintética', 'lat': 6.259, 'lng': -75.57,
        })
        assert saved.status_code == 201, saved.get_json()
        address_id = saved.get_json()['data']['id']
        body = {**scenario.body, 'delivery': {'address_id': address_id}}
        original = client.post(api + '/cart/quote', json=body, headers=scenario.headers)
        assert original.status_code == 200
        original_quote = original.get_json()['data']
        body['quote_token'] = original_quote['quote_token']
        assert client.patch(f'{api}/cart/addresses/{address_id}', json={
            'lat': 6.260, 'lng': -75.57,
        }, headers=scenario.headers).status_code == 200
        fresh = client.post(api + '/cart/quote', json=body, headers=scenario.headers)
        assert fresh.status_code == 200
        fresh_quote = fresh.get_json()['data']
        assert fresh_quote['delivery'] == original_quote['delivery']
        assert fresh_quote['total'] == original_quote['total']
        stale = client.post(api + '/orders', json=body, headers=scenario.headers)
        assert stale.status_code == 409 and stale.get_json()['error_code'] == 'CART_CHANGED'
        rejected = scenario.observe()
        assert {k: v for k, v in before.items() if k != 'backend'} == {
            k: v for k, v in rejected.items() if k != 'backend'
        }
        body['quote_token'] = fresh_quote['quote_token']
        created = client.post(api + '/orders', json=body, headers=scenario.headers)
        assert created.status_code == 201, created.get_json()
        order_id = created.get_json()['data']['order']['id']
        with scenario.observer.connect() as connection:
            snapshot = connection.execute(text(
                'SELECT delivery_address_snapshot FROM orders WHERE id=:id'),
                {'id': order_id}).scalar_one()
            assert (snapshot['lat'], snapshot['lng']) == (6.260, -75.57)
        assert client.patch(f'{api}/cart/addresses/{address_id}', json={
            'lat': 6.30, 'lng': -75.57,
        }, headers=scenario.headers).status_code == 200
        replay = client.post(api + '/orders', json={}, headers=scenario.headers)
        assert replay.status_code == 200
        assert replay.get_json()['data']['order']['id'] == order_id
    with scenario.observer.connect() as connection:
        assert connection.execute(text(
            'SELECT delivery_address_snapshot FROM orders WHERE id=:id'),
            {'id': order_id}).scalar_one() == snapshot
        assert connection.execute(text(
            'SELECT count(*) FROM orders WHERE restaurant_id=:store'),
            {'store': scenario.store_id}).scalar_one() == 1
