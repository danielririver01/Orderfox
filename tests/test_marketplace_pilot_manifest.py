"""VLZ-77: reglas aprobadas y puertas de datos antes de cargar el piloto."""
import copy
import json
from pathlib import Path

import pytest

from scripts.marketplace.pilot_manifest import (
    ManifestError,
    main,
    preview_tariff,
    validate_manifest,
)

PATH = Path(__file__).resolve().parents[1] / 'docs/05-MARKETPLACE/datos/riosucio-piloto-v1.json'


@pytest.fixture
def manifest():
    return json.loads(PATH.read_text(encoding='utf-8'))


def test_approved_prices_remain_explicit_and_map_does_not_become_ready(manifest):
    result = validate_manifest(manifest)
    assert result['ready_for_load'] is False
    assert result['blockers'] == ['Falta geometría con evidencia y validación de la zona de promesa']
    assert result['tariffs']['promise'] == {'base_cop': 5000, 'included_meters': 2000, 'per_started_km_cop': 700}
    assert result['tariffs']['extended'] == {'base_cop': 6500, 'included_meters': 2000, 'per_started_km_cop': 900}
    assert result['free_delivery_threshold_cop'] == 40000
    assert result['commissions_percent'] == {'default': 12, 'supermarket': 10}
    assert result['incentive_percent_of_commission'] == 10
    assert result['discount_threshold_policy'] == 'pending'


def test_preflight_is_deterministic_and_does_not_mutate_source(manifest):
    original = copy.deepcopy(manifest)
    result = validate_manifest(manifest)
    assert validate_manifest(manifest) == result
    assert manifest == original
    assert len(result['sha256']) == 64
    manifest['version'] = 'v2'
    assert validate_manifest(manifest)['sha256'] != result['sha256']


@pytest.mark.parametrize('field,value', [
    ('free_delivery_threshold_cop', True), ('free_delivery_threshold_cop', -1),
    ('minimum_products_cop', 1.5), ('incentive_percent_of_commission', 101),
    ('incentive_percent_of_commission', '10'), ('currency', 'USD'),
    ('discount_threshold_policy', 'before_discounts'), ('synthetic', True),
])
def test_rejects_invalid_or_unapproved_policy(manifest, field, value):
    manifest[field] = value
    with pytest.raises(ManifestError):
        validate_manifest(manifest)


def test_no_hidden_tariff_or_unknown_field_is_accepted(manifest):
    manifest['tariffs']['extended']['surcharge_percent'] = 40
    with pytest.raises(ManifestError):
        validate_manifest(manifest)


@pytest.mark.parametrize('value', [-1, True, float('nan'), 700.5, '700'])
def test_tariff_amounts_are_whole_nonnegative_cop(manifest, value):
    manifest['tariffs']['promise']['per_started_km_cop'] = value
    with pytest.raises(ManifestError):
        validate_manifest(manifest)


def test_a_polygon_alone_does_not_prove_the_zone(manifest):
    manifest['promise_zone'] = {'geometry': {'type': 'Polygon', 'coordinates': [
        [[-75.71, 5.41], [-75.69, 5.41], [-75.69, 5.43], [-75.71, 5.41]],
    ]}}
    with pytest.raises(ManifestError):
        validate_manifest(manifest)


def test_pilot_has_no_authorization_to_enable_real_traffic(manifest):
    manifest['activate'] = True
    with pytest.raises(ManifestError):
        validate_manifest(manifest)


def test_separate_checks_do_not_equate_approved_prices_with_complete_pilot(manifest):
    result = validate_manifest(manifest)
    assert result['scope'] == 'preflight_only'
    assert result['database_writes'] is False
    assert result['provider_calls'] is False


def test_cli_signals_pending_load_with_nonzero_exit(capsys):
    assert main([str(PATH)]) == 2
    assert json.loads(capsys.readouterr().out)['ready_for_load'] is False


def test_cli_rejects_duplicate_keys_before_validation(tmp_path, capsys):
    source = tmp_path / 'duplicate.json'
    source.write_text('{"activate": false, "activate": true}', encoding='utf-8')
    assert main([str(source)]) == 1
    assert 'repetida' in json.loads(capsys.readouterr().out)['error']


def test_complete_shape_still_requires_spatial_and_field_checks(manifest):
    manifest['promise_zone'] = {
        'geometry': {'type': 'Polygon', 'coordinates': [
            [[-75.71, 5.41], [-75.69, 5.41], [-75.69, 5.43], [-75.71, 5.41]],
        ]},
        'map_source': 'Referencia sintética de cartografía, no operativa',
        'route_evidence': 'Referencia sintética de rutas, no operativa',
        'anchors': dict.fromkeys(('parque', 'hospital', 'terminal', 'alcaldia', 'colegios', 'zona_comercial'),
                                'Referencia sintética de ancla'),
        'local_reviews': [],
    }
    result = validate_manifest(manifest)
    assert result['ready_for_load'] is False
    assert len(result['blockers']) == 1
    manifest['promise_zone']['local_reviews'] = ['acta-sintetica-1', 'acta-sintetica-2', 'acta-sintetica-3']
    # No introducir el ciclo 77→75→77: las entrevistas refinan la v0 durante reclutamiento.
    assert len(validate_manifest(manifest)['blockers']) == 1


@pytest.mark.parametrize('point', [[True, 5], [-190, 5], [-75, 95], [-75, float('inf')]])
def test_invalid_geojson_coordinates_do_not_get_a_spatial_certificate(manifest, point):
    manifest['promise_zone'] = {
        'geometry': {'type': 'Polygon', 'coordinates': [[point, [1, 2], [2, 3], point]]},
        'map_source': 'Muestra', 'route_evidence': 'Muestra', 'anchors': {}, 'local_reviews': [],
    }
    with pytest.raises(ManifestError, match='Coordenadas'):
        validate_manifest(manifest)


@pytest.mark.parametrize('coverage,meters,products,customer,courier', [
    ('promise', 2000, 39999, 5000, 5000),
    ('promise', 2001, 39999, 5700, 5700),
    ('promise', 3000, 39300, 5700, 5700),
    ('promise', 3001, 39300, 6400, 6400),
    ('promise', 2500, 39300, 5700, 5700),
    ('promise', 3200, 40000, 0, 6400),
    ('extended', 1500, 30000, 6500, 6500),
    ('extended', 3200, 30000, 8300, 8300),
    ('extended', 3200, 40000, 0, 8300),
    ('extended', 25000, 40000, 0, 27200),
])
def test_approved_business_examples_and_boundaries(manifest, coverage, meters, products, customer, courier):
    result = preview_tariff(manifest, coverage=coverage, distance_meters=meters, products_cop=products)
    assert result['customer_delivery_cop'] == customer
    assert result['courier_offered_cop'] == courier
    assert result['customer_total_cop'] == products + customer
    assert result['velzia_delivery_funding_cop'] == courier - customer
    assert result['scope'] == 'simulation_only'


def test_data_change_changes_simulation_without_changing_code(manifest):
    manifest['tariffs']['promise']['base_cop'] = 5100
    result = preview_tariff(manifest, coverage='promise', distance_meters=1000, products_cop=10000)
    assert result['customer_delivery_cop'] == result['courier_offered_cop'] == 5100


@pytest.mark.parametrize('coverage,meters,products', [
    ('unknown', 1000, 30000), ('promise', -1, 30000),
    ('promise', 1000.5, 30000), ('promise', True, 30000), ('promise', 1000, 9999),
])
def test_simulation_rejects_undefined_coverage_or_invalid_amounts(manifest, coverage, meters, products):
    with pytest.raises(ManifestError):
        preview_tariff(manifest, coverage=coverage, distance_meters=meters, products_cop=products)
