"""Publicar datos cambia cotizaciones futuras, jamás pedidos ya confirmados."""
import copy
import json
import threading
import uuid
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest
from sqlalchemy import text

from app.services.pilot_publication_service import publish_configuration

pytestmark = pytest.mark.integration
ROOT = '/api/v1/marketplace'


def prepare(scenario, *, version=None, base=5000, threshold=40000, extended_base=6500):
    from app.models import DeliveryZone, MarketplaceCategory, Restaurant, User, db
    from app.services.pilot_configuration_service import stage_configuration

    path = Path(__file__).resolve().parents[1] / 'docs/05-MARKETPLACE/datos/riosucio-piloto-v1.json'
    manifest = json.loads(path.read_text(encoding='utf-8'))
    manifest['version'] = version or uuid.uuid4().hex
    manifest['tariffs']['promise']['base_cop'] = base
    manifest['tariffs']['extended']['base_cop'] = extended_base
    manifest['free_delivery_threshold_cop'] = threshold
    manifest['promise_zone'] = {
        'geometry': {'type': 'Polygon', 'coordinates': [[
            [-75.59, 6.24], [-75.55, 6.24], [-75.55, 6.28], [-75.59, 6.28], [-75.59, 6.24],
        ]]}, 'map_source': 'Synthetic map', 'route_evidence': 'Synthetic routes',
        'anchors': dict.fromkeys(('parque', 'hospital', 'terminal', 'alcaldia', 'colegios', 'zona_comercial'),
                                'Synthetic evidence'), 'local_reviews': [],
    }
    with scenario.app.app_context():
        root_zone = db.session.get(Restaurant, scenario.store_id).zone_id
        manifest['city'] = db.session.get(DeliveryZone, root_zone).city
        operator = User(username='Synthetic operator', email=uuid.uuid4().hex + '@example.test',
                        password='test-only', role='operator', is_active=True)
        category = MarketplaceCategory(name='Synthetic supermarket', slug=uuid.uuid4().hex)
        db.session.add_all([operator, category])
        db.session.commit()
        operator_id, category_id = operator.id, category.id
        configuration, _ = stage_configuration(manifest, operator_id=operator_id, supermarket_category_id=category_id)
        return configuration.id, root_zone, operator_id


def publish(scenario, values):
    configuration, root_zone, actor = values
    with scenario.app.app_context():
        return publish_configuration(configuration, root_zone_id=root_zone, operator_id=actor,
                                     approval_reference='Synthetic test approval, not operational authorization',
                                     announced_at=datetime.now(timezone.utc) - timedelta(days=16)).id


def test_staging_does_not_change_quotes_and_publication_uses_saved_tariffs(scenario):
    values = prepare(scenario, base=6100)
    with scenario.app.test_client() as client:
        before = client.post(ROOT + '/cart/quote', json=scenario.body, headers=scenario.headers)
        assert before.status_code == 200
        assert before.json['data']['delivery']['quoted_delivery_fee'] == 5000
        assert 'pricing_version' not in before.json['data']['delivery']
    release_id = publish(scenario, values)
    with scenario.app.test_client() as client:
        after = client.post(ROOT + '/cart/quote', json=scenario.body, headers=scenario.headers)
        assert after.status_code == 200, after.json
        delivery = after.json['data']['delivery']
        assert delivery['quoted_delivery_fee'] == delivery['charged_delivery_fee'] == 6100
        assert after.json['data']['total'] == 30100
        assert delivery['pricing_version']['configuration_id'] == values[0]
        assert delivery['pricing_version']['publication_id'] == release_id
        assert not {'commission', 'percent', 'scope'} & set(delivery)
    with scenario.observer.connect() as connection:
        assert connection.execute(text('SELECT count(*) FROM orders WHERE restaurant_id=:id'),
                                  {'id': scenario.store_id}).scalar_one() == 0


def test_threshold_from_persisted_policy_is_inclusive_and_delivery_is_not_underpaid(scenario):
    values = prepare(scenario, threshold=24000)
    publish(scenario, values)
    with scenario.app.test_client() as client:
        quote = client.post(ROOT + '/cart/quote', json=scenario.body, headers=scenario.headers)
        assert quote.status_code == 200
        delivery = quote.json['data']['delivery']
        assert delivery['free_delivery_threshold'] == 24000
        assert delivery['free_delivery'] is True and delivery['charged_delivery_fee'] == 0
        assert delivery['quoted_delivery_fee'] == 5000


def test_old_signed_quote_requotes_and_confirmed_order_keeps_its_version(scenario):
    first = prepare(scenario)
    publish(scenario, first)
    with scenario.app.test_client() as client:
        stale = client.post(ROOT + '/orders', json=scenario.body, headers=scenario.headers)
        assert stale.status_code == 409 and stale.json['error_code'] == 'CART_CHANGED'
        quote = client.post(ROOT + '/cart/quote', json=scenario.body, headers=scenario.headers).json['data']
        body = {**scenario.body, 'quote_token': quote['quote_token']}
        created = client.post(ROOT + '/orders', json=body, headers=scenario.headers)
        assert created.status_code == 201, created.json
        order_id = created.json['data']['order']['id']
    with scenario.observer.connect() as connection:
        frozen = connection.execute(text('SELECT total,delivery_address_snapshot FROM orders WHERE id=:id'),
                                    {'id': order_id}).one()
        original = copy.deepcopy(tuple(frozen))
    second = prepare(scenario, base=6500)
    publish(scenario, second)
    with scenario.app.test_client() as client:
        future = client.post(ROOT + '/cart/quote', json=scenario.body, headers=scenario.headers)
        assert future.json['data']['delivery']['quoted_delivery_fee'] == 6500
        replay = client.post(ROOT + '/orders', json=body, headers=scenario.headers)
        assert replay.status_code == 200 and replay.json['data']['created'] is False
        assert replay.json['data']['totals']['delivery']['pricing_version']['configuration_id'] == first[0]
    with scenario.observer.connect() as connection:
        assert tuple(connection.execute(text('SELECT total,delivery_address_snapshot FROM orders WHERE id=:id'),
                                        {'id': order_id}).one()) == original


def test_confirmed_order_freezes_published_commission(scenario):
    """VLZ-61: al confirmar se congela la comisión publicada y su fee en pesos."""
    publish(scenario, prepare(scenario))
    with scenario.app.test_client() as client:
        quote = client.post(ROOT + '/cart/quote', json=scenario.body,
                            headers=scenario.headers).json['data']
        created = client.post(ROOT + '/orders',
                              json={**scenario.body, 'quote_token': quote['quote_token']},
                              headers=scenario.headers)
        assert created.status_code == 201, created.json
    with scenario.observer.connect() as connection:
        row = connection.execute(text(
            'SELECT commission_percent, commission_amount, delivery_fee, '
            "delivery_address_snapshot->'commission'->>'marketplace_fee' "
            'FROM orders WHERE restaurant_id=:id'),
            {'id': scenario.store_id}).one()
    # Productos 24.000 al 12% y domicilio 5.000 cobrado al cliente.
    assert str(row[0]) == '12.00'
    assert row[1] == 2880
    assert row[2] == 5000
    assert row[3] == '7880'


def test_unpublished_imported_zone_never_silently_uses_legacy_prices(scenario):
    from app.models import MarketplaceOperatingVersion, Restaurant, db

    values = prepare(scenario)
    with scenario.app.app_context():
        store = db.session.get(Restaurant, scenario.store_id)
        store.zone_id = db.session.get(MarketplaceOperatingVersion, values[0]).zone_id
        db.session.commit()
    with scenario.app.test_client() as client:
        result = client.post(ROOT + '/cart/quote', json=scenario.body, headers=scenario.headers)
        assert result.status_code == 503
        assert result.json['error_code'] == 'PRICING_UNAVAILABLE'


def test_publication_failure_rolls_back_zone_activation_and_audit(scenario, monkeypatch):
    from app.models import MarketplaceOperatingVersion, db

    values = prepare(scenario)

    def fail_commit():
        db.session.flush()
        raise RuntimeError('synthetic failed publication')

    with scenario.app.app_context(), monkeypatch.context() as patch:
        zone_id = db.session.get(MarketplaceOperatingVersion, values[0]).zone_id
        patch.setattr(db.session, 'commit', fail_commit)
        with pytest.raises(RuntimeError, match='failed publication'):
            publish_configuration(values[0], root_zone_id=values[1], operator_id=values[2],
                                  approval_reference='Synthetic approval')
    with scenario.observer.connect() as connection:
        assert connection.execute(text('SELECT is_active FROM delivery_zones WHERE id=:id'), {'id': zone_id}).scalar_one() is False
        assert connection.execute(text('SELECT count(*) FROM operating_publications WHERE configuration_id=:id'),
                                  {'id': values[0]}).scalar_one() == 0


def test_replacement_requires_fifteen_days_notice(scenario):
    first = prepare(scenario)
    publish(scenario, first)
    second = prepare(scenario, base=6500)
    with scenario.app.app_context(), pytest.raises(ValueError, match='15 días'):
        publish_configuration(second[0], root_zone_id=second[1], operator_id=second[2],
                              approval_reference='Synthetic approval without required notice')
    with scenario.app.test_client() as client:
        result = client.post(ROOT + '/cart/quote', json=scenario.body, headers=scenario.headers)
        assert result.json['data']['delivery']['quoted_delivery_fee'] == 5000


def test_future_publication_only_applies_when_its_effective_date_arrives(scenario, monkeypatch):
    from app.services import pilot_publication_service as publications
    from app.services.pilot_configuration_service import read_configuration

    first = prepare(scenario)
    publish(scenario, first)
    second = prepare(scenario, base=6500)
    now = datetime.now(timezone.utc)
    with scenario.app.app_context():
        publish_configuration(second[0], root_zone_id=second[1], operator_id=second[2],
                              approval_reference='Synthetic scheduled approval', announced_at=now,
                              effective_at=now + timedelta(days=16))
        assert read_configuration(second[0])['status'] == 'scheduled'
    with scenario.app.test_client() as client:
        before = client.post(ROOT + '/cart/quote', json=scenario.body, headers=scenario.headers)
        assert before.json['data']['delivery']['quoted_delivery_fee'] == 5000

    class Future(datetime):
        @classmethod
        def now(cls, tz=None):
            return (now + timedelta(days=17)).astimezone(tz or timezone.utc)

    monkeypatch.setattr(publications, 'datetime', Future)
    with scenario.app.test_client() as client:
        after = client.post(ROOT + '/cart/quote', json=scenario.body, headers=scenario.headers)
        assert after.json['data']['delivery']['quoted_delivery_fee'] == 6500
    with scenario.app.app_context():
        assert read_configuration(first[0])['status'] == 'superseded'
        assert read_configuration(second[0])['status'] == 'published'


def test_explicit_default_prices_apply_to_unassigned_merchants_as_extended(scenario):
    from app.models import Restaurant, db

    values = prepare(scenario, extended_base=7200)
    with scenario.app.app_context():
        publish_configuration(values[0], root_zone_id=values[1], operator_id=values[2],
                              approval_reference='Synthetic explicit default', set_as_unassigned_default=True,
                              announced_at=datetime.now(timezone.utc)-timedelta(days=16))
        db.session.get(Restaurant, scenario.store_id).zone_id = None
        db.session.commit()
    with scenario.app.test_client() as client:
        result = client.post(ROOT + '/cart/quote', json=scenario.body, headers=scenario.headers)
        assert result.status_code == 200, result.json
        assert result.json['data']['delivery']['zone'] == 'extended'
        assert result.json['data']['delivery']['quoted_delivery_fee'] == 7200


def test_disabled_published_zone_does_not_fall_back_to_hardcoded_tariffs(scenario):
    from app.models import DeliveryZone, MarketplaceOperatingVersion, db

    values = prepare(scenario)
    publish(scenario, values)
    with scenario.app.app_context():
        source_id = db.session.get(MarketplaceOperatingVersion, values[0]).zone_id
        db.session.get(DeliveryZone, source_id).is_active = False
        db.session.commit()
    with scenario.app.test_client() as client:
        response = client.post(ROOT + '/cart/quote', json=scenario.body, headers=scenario.headers)
        assert response.status_code == 503 and response.json['error_code'] == 'PRICING_UNAVAILABLE'


def test_publication_replay_cannot_silently_change_its_scope(scenario):
    values = prepare(scenario)
    first_id = publish(scenario, values)
    with scenario.app.app_context(), pytest.raises(ValueError, match='otro alcance'):
        publish_configuration(values[0], root_zone_id=values[1], operator_id=values[2],
                              approval_reference='Synthetic test approval, not operational authorization',
                              set_as_unassigned_default=True)
    with scenario.observer.connect() as connection:
        row = connection.execute(text('SELECT id,set_as_unassigned_default FROM operating_publications '
                                      'WHERE configuration_id=:id'), {'id': values[0]}).one()
        assert tuple(row) == (first_id, False)


def test_two_publishers_create_one_audit_entry(scenario):
    values = prepare(scenario)
    barrier = threading.Barrier(2)

    def concurrent_publish(_):
        with scenario.app.app_context():
            barrier.wait(timeout=10)
            row = publish_configuration(values[0], root_zone_id=values[1], operator_id=values[2],
                                        approval_reference='Synthetic concurrent approval')
            return row.id

    with ThreadPoolExecutor(max_workers=2) as pool:
        ids = list(pool.map(concurrent_publish, range(2)))
    assert ids[0] == ids[1]
    with scenario.observer.connect() as connection:
        assert connection.execute(text('SELECT count(*) FROM operating_publications WHERE configuration_id=:id'),
                                  {'id': values[0]}).scalar_one() == 1
