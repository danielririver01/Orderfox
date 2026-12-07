"""El sondeo debe ser trazable a OSM, acotado y separado de cobertura real."""
import json
from pathlib import Path

import pytest

from scripts.marketplace.build_riosucio_study import BOUNDS, ORIGIN_PARK, build_plan

ROOT = Path(__file__).resolve().parents[1] / 'docs/05-MARKETPLACE/datos/estudio-riosucio'


def roads():
    source = json.loads((ROOT / 'source.geojson').read_text(encoding='utf-8'))
    result = []
    for feature in source['features']:
        props, geometry = feature['properties'], feature['geometry']
        if props['kind'] != 'road_or_poi':
            continue
        element = {'type': props['osm_type'], 'id': props['osm_id'], 'tags': props['tags']}
        if geometry['type'] == 'Point':
            element.update(lon=geometry['coordinates'][0], lat=geometry['coordinates'][1])
        else:
            element.update(nodes=props['osm_node_ids'], geometry=[{'lon': p[0], 'lat': p[1]} for p in geometry['coordinates']])
        result.append(element)
    return result


def test_plan_contains_fifty_real_distinct_road_nodes_without_claiming_execution():
    source = roads()
    plan = build_plan(source)
    real = {node_id: [point['lon'], point['lat']] for element in source
            for node_id, point in zip(element.get('nodes', []), element.get('geometry', []), strict=True)}
    assert len(plan['destinations']) == len({p['osm_node_id'] for p in plan['destinations']}) == 50
    assert plan['origin']['osm_node_id'] not in {p['osm_node_id'] for p in plan['destinations']}
    for point in [plan['origin'], *plan['destinations']]:
        assert real[point['osm_node_id']] == point['coordinates']
        assert BOUNDS[0] <= point['coordinates'][0] <= BOUNDS[2]
        assert BOUNDS[1] <= point['coordinates'][1] <= BOUNDS[3]
    assert plan['max_requests'] == 50
    assert plan['estimated_usd_without_free_allowance_before_taxes'] == 0.75
    assert plan['status'] == 'proposal_not_executed'
    assert plan['approval_required'] is True
    assert plan['provider_calls_made'] == 0
    assert plan['public_traffic_enabled'] is False


@pytest.mark.parametrize('count', [0, 51, True, 1.5])
def test_proposal_cannot_silently_expand_billable_scope(count):
    with pytest.raises(ValueError, match='limitado'):
        build_plan([], count=count)


def test_missing_origin_is_not_replaced_with_a_fictitious_center():
    with pytest.raises(ValueError, match='Falta el parque'):
        build_plan([p for p in roads() if p['id'] != ORIGIN_PARK])


def test_generated_plan_matches_versioned_public_source():
    saved = json.loads((ROOT / 'plan-moto.json').read_text(encoding='utf-8'))
    assert build_plan(roads()) == saved
    source = json.loads((ROOT / 'source.geojson').read_text(encoding='utf-8'))
    assert source['operational_coverage'] is False
    assert 'odbl' in source['license']
    assert sum(f['properties']['kind'] == 'building' for f in source['features']) == 5558
