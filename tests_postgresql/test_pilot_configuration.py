"""VLZ-77: carga aislada, versionada y atómica; nunca activa tráfico."""
import copy
import json
import threading
import uuid
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import pytest
from sqlalchemy import text
from sqlalchemy.exc import DBAPIError

pytestmark = pytest.mark.integration
ROOT = Path(__file__).resolve().parents[1]


def inputs(pg_app):
    from app.models import MarketplaceCategory, User, db

    suffix = uuid.uuid4().hex
    manifest = json.loads((ROOT / 'docs/05-MARKETPLACE/datos/riosucio-piloto-v1.json').read_text(encoding='utf-8'))
    manifest['city'] = 'Synthetic city ' + suffix
    # El fixture es interno a una base efímera; no se entrega como geometría real.
    with pg_app.app_context():
        operator = User(username='Synthetic operator', email=suffix + '@example.test',
                        password='test-only', role='operator', is_active=True)
        category = MarketplaceCategory(name='Synthetic supermarket', slug='super-' + suffix)
        db.session.add_all([operator, category])
        db.session.commit()
        return manifest, operator.id, category.id


def observe(pg_app, city):
    from app.models import db

    with pg_app.app_context(), db.engine.connect() as connection:
        rows = connection.execute(text(
            'SELECT id,version,manifest_sha256,zone_id FROM marketplace_operating_versions '
            'WHERE city=:city ORDER BY id'), {'city': city}).all()
        tariffs = connection.execute(text(
            'SELECT t.coverage,t.base_cop,t.included_meters,t.per_started_km_cop '
            'FROM delivery_tariff_rules t JOIN marketplace_operating_versions v ON v.id=t.configuration_id '
            'WHERE v.city=:city ORDER BY v.id,t.coverage'), {'city': city}).all()
        commissions = connection.execute(text(
            'SELECT c.scope,c.percent FROM commission_rules c '
            'JOIN marketplace_operating_versions v ON v.id=c.configuration_id '
            'WHERE v.city=:city ORDER BY v.id,c.scope'), {'city': city}).all()
        return [tuple(row) for row in rows], [tuple(row) for row in tariffs], [tuple(row) for row in commissions]


def test_draft_load_persists_prices_and_replay_does_not_duplicate(pg_app):
    from app.services.pilot_configuration_service import (
        read_configuration,
        stage_configuration,
    )

    manifest, actor, category = inputs(pg_app)
    with pg_app.app_context():
        first, created = stage_configuration(manifest, operator_id=actor, supermarket_category_id=category)
        assert created is True
        first_id = first.id
    with pg_app.app_context():
        replay, created = stage_configuration(manifest, operator_id=actor, supermarket_category_id=category)
        assert created is False and replay.id == first_id
        saved = read_configuration(first_id)
        assert saved['manifest'] == manifest
        assert saved['status'] == 'staged'
        assert saved['public_traffic_enabled'] is False
        assert saved['free_delivery_threshold_cop'] == 40000
        assert saved['incentive_percent_of_commission'] == 10
    rows, tariffs, commissions = observe(pg_app, manifest['city'])
    assert len(rows) == 1 and rows[0][3] is None
    assert tariffs == [('extended', 6500, 2000, 900), ('promise', 5000, 2000, 700)]
    assert commissions == [('global', 12), ('marketplace_category', 10)]


def test_changed_replay_is_rejected_and_new_version_preserves_old_prices(pg_app):
    from app.services.pilot_configuration_service import (
        preview_configuration,
        stage_configuration,
    )

    manifest, actor, category = inputs(pg_app)
    with pg_app.app_context():
        stage_configuration(manifest, operator_id=actor, supermarket_category_id=category)
    changed = copy.deepcopy(manifest)
    changed['tariffs']['promise']['base_cop'] = 5100
    with pg_app.app_context(), pytest.raises(ValueError, match='versión'):
        stage_configuration(changed, operator_id=actor, supermarket_category_id=category)
    changed['version'] = 'v2'
    with pg_app.app_context():
        stage_configuration(changed, operator_id=actor, supermarket_category_id=category)
    rows, tariffs, commissions = observe(pg_app, manifest['city'])
    assert [row[1] for row in rows] == ['v1', 'v2']
    assert [row[1] for row in tariffs if row[0] == 'promise'] == [5000, 5100]
    assert len(commissions) == 4
    with pg_app.app_context():
        previous = preview_configuration(rows[0][0], coverage='promise', distance_meters=1000, products_cop=10000)
        future = preview_configuration(rows[1][0], coverage='promise', distance_meters=1000, products_cop=10000)
        assert previous['customer_delivery_cop'] == 5000
        assert future['customer_delivery_cop'] == 5100
        assert previous['manifest_sha256'] != future['manifest_sha256']


def test_failure_after_sql_flush_rolls_back_entire_configuration(pg_app, monkeypatch):
    from app.models import db
    from app.services.pilot_configuration_service import stage_configuration

    manifest, actor, category = inputs(pg_app)

    def fail_commit():
        db.session.flush()
        raise RuntimeError('synthetic post-flush failure')

    with pg_app.app_context(), monkeypatch.context() as patch:
        patch.setattr(db.session, 'commit', fail_commit)
        with pytest.raises(RuntimeError, match='post-flush'):
            stage_configuration(manifest, operator_id=actor, supermarket_category_id=category)
    assert observe(pg_app, manifest['city']) == ([], [], [])


def test_inactive_operator_and_missing_category_cannot_load(pg_app):
    from app.models import User, db
    from app.services.pilot_configuration_service import stage_configuration

    manifest, actor, category = inputs(pg_app)
    with pg_app.app_context():
        db.session.get(User, actor).is_active = False
        db.session.commit()
        with pytest.raises(ValueError, match='operador'):
            stage_configuration(manifest, operator_id=actor, supermarket_category_id=category)
        db.session.get(User, actor).is_active = True
        db.session.commit()
        with pytest.raises(ValueError, match='categoría'):
            stage_configuration(manifest, operator_id=actor, supermarket_category_id=-1)
    assert observe(pg_app, manifest['city']) == ([], [], [])


def test_geometry_is_validated_by_postgis_and_staged_zone_is_inactive(pg_app):
    from app.models import DeliveryZone, db
    from app.services.pilot_configuration_service import stage_configuration

    manifest, actor, category = inputs(pg_app)
    manifest['promise_zone'] = {
        'geometry': {'type': 'Polygon', 'coordinates': [
            [[-75.71, 5.41], [-75.69, 5.41], [-75.69, 5.43], [-75.71, 5.41]],
        ]}, 'map_source': 'Synthetic cartography', 'route_evidence': 'Synthetic route evidence',
        'anchors': dict.fromkeys(('parque', 'hospital', 'terminal', 'alcaldia', 'colegios', 'zona_comercial'),
                                'Synthetic anchor evidence'), 'local_reviews': [],
    }
    with pg_app.app_context():
        row, _ = stage_configuration(manifest, operator_id=actor, supermarket_category_id=category)
        assert row.zone_id is not None
        assert db.session.get(DeliveryZone, row.zone_id).is_active is False
    invalid = copy.deepcopy(manifest)
    invalid['version'] = 'v2'
    invalid['promise_zone']['geometry']['coordinates'] = [[
        [-75.71, 5.41], [-75.69, 5.43], [-75.69, 5.41], [-75.71, 5.43], [-75.71, 5.41],
    ]]
    with pg_app.app_context(), pytest.raises(ValueError, match='geometría'):
        stage_configuration(invalid, operator_id=actor, supermarket_category_id=category)
    assert len(observe(pg_app, manifest['city'])[0]) == 1


def test_postgresql_rejects_direct_rewrites_of_any_persisted_rule(pg_app):
    from app.models import db
    from app.services.pilot_configuration_service import stage_configuration

    manifest, actor, category = inputs(pg_app)
    with pg_app.app_context():
        row, _ = stage_configuration(manifest, operator_id=actor, supermarket_category_id=category)
        saved = observe(pg_app, manifest['city'])
        for statement in (
            'UPDATE marketplace_operating_versions SET minimum_products_cop=1 WHERE id=:id',
            'UPDATE delivery_tariff_rules SET base_cop=1 WHERE configuration_id=:id',
            'DELETE FROM commission_rules WHERE configuration_id=:id',
        ):
            with pytest.raises(DBAPIError) as exc, db.engine.begin() as connection:
                connection.execute(text(statement), {'id': row.id})
            assert exc.value.orig.pgcode == '55000'
        assert observe(pg_app, manifest['city']) == saved


def test_two_operators_staging_same_version_create_one_complete_set(pg_app):
    from app.models import User, db
    from app.services.pilot_configuration_service import stage_configuration

    manifest, actor, category = inputs(pg_app)
    with pg_app.app_context():
        other = User(username='Other synthetic operator', email=uuid.uuid4().hex + '@example.test',
                     password='test-only', role='operator', is_active=True)
        db.session.add(other)
        db.session.commit()
        other_id = other.id
    start = threading.Barrier(2)

    def load(operator_id):
        with pg_app.app_context():
            start.wait(timeout=10)
            row, created = stage_configuration(manifest, operator_id=operator_id, supermarket_category_id=category)
            return row.id, created

    with ThreadPoolExecutor(max_workers=2) as pool:
        results = list(pool.map(load, [actor, other_id]))
    assert results[0][0] == results[1][0]
    assert sorted(created for _, created in results) == [False, True]
    rows, tariffs, commissions = observe(pg_app, manifest['city'])
    assert len(rows) == 1 and len(tariffs) == len(commissions) == 2


def test_loader_does_not_commit_or_rollback_unrelated_pending_changes(pg_app):
    from app.models import User, db
    from app.services.pilot_configuration_service import stage_configuration

    manifest, actor, category = inputs(pg_app)
    with pg_app.app_context():
        owner = db.session.get(User, actor)
        owner.username = 'Unsaved modification'
        with pytest.raises(ValueError, match='escrituras pendientes'):
            stage_configuration(manifest, operator_id=actor, supermarket_category_id=category)
        assert owner in db.session.dirty and owner.username == 'Unsaved modification'
        db.session.rollback()
    assert observe(pg_app, manifest['city']) == ([], [], [])
