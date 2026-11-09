"""PostGIS smoke test for marketplace delivery-zone classification.

Runs against an already migrated PostgreSQL/PostGIS DATABASE_URL. Routes are
stubbed: this verifies real spatial SQL and API wiring without Google credentials.
"""
import os
import uuid

from geoalchemy2.elements import WKTElement
from sqlalchemy import text

from app import create_app
from app.models import DeliveryZone, Restaurant, db
from app.services import delivery_quote_service


class FixedRoutesProvider:
    def __init__(self, api_key):
        assert api_key == 'postgis-smoke-test-key'

    def route(self, origin, destination):
        return delivery_quote_service.RouteResult(distance_km=5.72, duration_min=22)


def main():
    if not os.environ.get('DATABASE_URL'):
        raise SystemExit('DATABASE_URL is required')

    app = create_app()
    app.config.update(TESTING=True, GOOGLE_ROUTES_API_KEY='postgis-smoke-test-key')
    original_provider = delivery_quote_service.GoogleRoutesProvider
    delivery_quote_service.GoogleRoutesProvider = FixedRoutesProvider
    zone_id = store_id = None

    try:
        with app.app_context():
            if db.engine.dialect.name != 'postgresql':
                raise RuntimeError('This smoke test requires PostgreSQL/PostGIS')
            db.session.execute(text('SELECT PostGIS_Full_Version()')).scalar_one()

            suffix = uuid.uuid4().hex[:10]
            # Small square around the store; inside/outside pins straddle its edge.
            zone = DeliveryZone(
                city='PostGIS smoke test', name=f'test-{suffix}',
                polygon=WKTElement(
                    'POLYGON((-75.59 6.24,-75.55 6.24,-75.55 6.27,-75.59 6.27,-75.59 6.24))',
                    srid=4326,
                ),
                base_fee=5000, is_active=True,
            )
            db.session.add(zone)
            db.session.flush()
            store = Restaurant(
                name=f'PostGIS smoke {suffix}', slug=f'postgis-smoke-{suffix}',
                whatsapp_phone='3000000000', marketplace_enabled=True,
                marketplace_status='approved', zone_id=zone.id,
                location=WKTElement('POINT(-75.57 6.25)', srid=4326),
            )
            db.session.add(store)
            db.session.commit()
            zone_id, store_id = zone.id, store.id

            client = app.test_client()
            inside = client.post('/api/v1/marketplace/delivery/quote', json={
                'store_id': store.id, 'lat': 6.26, 'lng': -75.57,
            })
            outside = client.post('/api/v1/marketplace/delivery/quote', json={
                'store_id': store.id, 'lat': 6.30, 'lng': -75.57,
            })
            assert inside.status_code == 200, inside.get_data(as_text=True)
            assert outside.status_code == 200, outside.get_data(as_text=True)
            assert inside.get_json()['data']['zone'] == 'promise'
            assert outside.get_json()['data']['zone'] == 'extended'
            assert inside.get_json()['data']['delivery_fee'] == 7800
            assert outside.get_json()['data']['delivery_fee'] == 10100
            print('PostGIS delivery quote smoke test passed (inside=promise, outside=extended).')
    finally:
        with app.app_context():
            db.session.rollback()
            if store_id is not None:
                Restaurant.query.filter_by(id=store_id).delete(synchronize_session=False)
            if zone_id is not None:
                DeliveryZone.query.filter_by(id=zone_id).delete(synchronize_session=False)
            db.session.commit()
            db.session.remove()
        delivery_quote_service.GoogleRoutesProvider = original_provider


if __name__ == '__main__':
    main()
