"""Carga de geometría aprobada y precios reales en base aislada, sin publicar."""
import json
import uuid
from pathlib import Path

import pytest
from sqlalchemy import text

from scripts.marketplace.local_pilot import local_actor, stage

pytestmark = pytest.mark.integration
ROOT = Path(__file__).resolve().parents[1]


def test_approved_contour_and_tariffs_load_inactive_and_replay_once(pg_app, monkeypatch):
    from app.models import MarketplaceCategory, User, db
    from scripts.marketplace import local_pilot

    manifest = json.loads((ROOT / 'docs/05-MARKETPLACE/datos/riosucio-piloto-v1-zona-v0.json').read_text(encoding='utf-8'))
    monkeypatch.setattr(local_pilot, 'ACTOR_EMAIL', uuid.uuid4().hex + '@local.example.invalid')
    with pg_app.app_context():
        actor_id = local_actor(create=True)
        actor = db.session.get(User, actor_id)
        assert actor.role == 'operator' and actor.restaurant_id is None and actor.clerk_id is None
        assert not actor.check_password('test-only')
        assert local_actor() == actor_id
        category = MarketplaceCategory(name='Supermercados', slug='supermercados')
        db.session.add(category)
        db.session.commit()
        result = stage(manifest, operator_id=actor_id, category_id=category.id)
        assert result['created'] and result['status'] == 'staged'
        assert not result['public_traffic_enabled']
        assert result['preview']['customer_delivery_cop'] == 5700
        replay = stage(manifest, operator_id=actor_id, category_id=category.id)
        assert not replay['created'] and replay['configuration_id'] == result['configuration_id']
        with db.engine.connect() as observer:
            row = observer.execute(text('''
              SELECT z.is_active,ST_Equals(z.polygon,ST_SetSRID(ST_GeomFromGeoJSON(:geom),4326)),
                (SELECT count(*) FROM delivery_tariff_rules WHERE configuration_id=v.id),
                (SELECT count(*) FROM commission_rules WHERE configuration_id=v.id),
                (SELECT count(*) FROM operating_publications WHERE configuration_id=v.id)
              FROM marketplace_operating_versions v JOIN delivery_zones z ON z.id=v.zone_id
              WHERE v.id=:id
            '''), {'id': result['configuration_id'], 'geom': json.dumps(manifest['promise_zone']['geometry'])}).one()
            assert tuple(row) == (False, True, 2, 2, 0)


def test_local_loader_cannot_repurpose_existing_identity(pg_app, monkeypatch):
    from app.models import User, db
    from scripts.marketplace import local_pilot

    email = uuid.uuid4().hex + '@local.example.invalid'
    monkeypatch.setattr(local_pilot, 'ACTOR_EMAIL', email)
    with pg_app.app_context():
        user = User(username='Existing owner', email=email, password='test-only', role='owner')
        db.session.add(user)
        db.session.commit()
        with pytest.raises(ValueError, match='otro alcance'):
            local_actor(create=True)
        assert db.session.get(User, user.id).role == 'owner'


def test_real_contour_drives_public_quote_and_frozen_order_only_in_disposable_db(scenario):
    from geoalchemy2.elements import WKTElement

    from app.models import MarketplaceCategory, Restaurant, db
    from app.services.pilot_configuration_service import stage_configuration
    from app.services.pilot_publication_service import publish_configuration

    # Geometría/precios reales aprobados; actores, comercio y rutas son sintéticos.
    manifest = json.loads((ROOT / 'docs/05-MARKETPLACE/datos/riosucio-piloto-v1-zona-v0.json').read_text(encoding='utf-8'))
    manifest['version'] = 'disposable-proof-' + uuid.uuid4().hex
    with scenario.app.app_context():
        category = MarketplaceCategory.query.filter_by(slug='supermercados').first()
        if category is None:
            category = MarketplaceCategory(name='Supermercados', slug='supermercados')
            db.session.add(category)
            db.session.commit()
        actor = local_actor(create=True)
        configuration, _ = stage_configuration(manifest, operator_id=actor, supermarket_category_id=category.id)
        configuration_id, zone_id = configuration.id, configuration.zone_id
        store = db.session.get(Restaurant, scenario.store_id)
        store.zone_id = zone_id
        store.location = WKTElement('POINT(-75.70267925 5.42101631)', srid=4326)
        db.session.commit()
    inside = {**scenario.body, 'delivery': {'lat': 5.421217775, 'lng': -75.702935825,
                                           'address': 'Synthetic delivery near town hall'}}
    with scenario.app.test_client() as client:
        blocked = client.post('/api/v1/marketplace/cart/quote', json=inside, headers=scenario.headers)
        assert blocked.status_code == 503 and blocked.json['error_code'] == 'PRICING_UNAVAILABLE'
    with scenario.app.app_context():
        publish_configuration(configuration_id, root_zone_id=zone_id, operator_id=actor,
                              approval_reference='Isolated synthetic publication; NOT local/prod release')
    with scenario.app.test_client() as client:
        quote = client.post('/api/v1/marketplace/cart/quote', json=inside, headers=scenario.headers)
        assert quote.status_code == 200, quote.json
        delivery = quote.json['data']['delivery']
        assert delivery['zone'] == 'promise' and delivery['charged_delivery_fee'] == 5000
        assert delivery['pricing_version']['configuration_id'] == configuration_id
        outside = {**inside, 'delivery': {**inside['delivery'], 'lat': 5.438, 'lng': -75.72}}
        extended = client.post('/api/v1/marketplace/cart/quote', json=outside, headers=scenario.headers)
        assert extended.status_code == 200, extended.json
        assert extended.json['data']['delivery']['zone'] == 'extended'
        assert extended.json['data']['delivery']['charged_delivery_fee'] == 6500
        order_body = {**inside, 'quote_token': quote.json['data']['quote_token']}
        created = client.post('/api/v1/marketplace/orders', json=order_body, headers=scenario.headers)
        assert created.status_code == 201, created.json
        order_id = created.json['data']['order']['id']
    with scenario.observer.connect() as connection:
        total, snapshot = connection.execute(text(
            'SELECT total,delivery_address_snapshot FROM orders WHERE id=:id'), {'id': order_id}).one()
        assert total == 29000
        assert snapshot['delivery']['pricing_version']['configuration_id'] == configuration_id
        assert snapshot['delivery']['pricing_version']['manifest_sha256'] == delivery['pricing_version']['manifest_sha256']
