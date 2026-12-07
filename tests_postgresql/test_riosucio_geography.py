"""La propuesta real debe conservar procedencia y topología, sin activar cobertura."""
import hashlib
import json
from pathlib import Path

import pytest
from sqlalchemy import create_engine, text

from scripts.marketplace.derive_riosucio_candidate import derive

pytestmark = pytest.mark.integration
ROOT = Path(__file__).resolve().parents[1]
STUDY = ROOT / 'docs/05-MARKETPLACE/datos/estudio-riosucio'


def test_real_building_candidate_is_valid_auditable_and_inactive(pg_target):
    source = (STUDY / 'source.geojson').read_bytes()
    plan = json.loads((STUDY / 'plan-moto.json').read_text(encoding='utf-8'))
    anchors = json.loads((STUDY / 'anclas-estudio.json').read_text(encoding='utf-8'))['anchors']
    engine = create_engine(pg_target.target.url)
    try:
        with engine.connect() as connection:
            candidate = derive(connection, source, plan['origin']['coordinates'], anchors)
            # Conservar el diagnóstico aunque falle un ancla: nunca ocultar exclusiones.
            output = ROOT / '.pytest_cache/riosucio-candidate.geojson'
            output.parent.mkdir(exist_ok=True)
            output.write_text(json.dumps(candidate, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
            properties = candidate['properties']
            assert candidate['geometry']['type'] == 'Polygon'
            assert properties['source_buildings'] == 5558
            assert 1000 < properties['selected_buildings'] <= 5558
            assert 100_000 < properties['area_m2'] < 20_000_000
            assert properties['vertices'] >= 4
            assert properties['source_sha256'] == hashlib.sha256(source).hexdigest()
            assert properties['anchor_coverage']['parque']
            assert properties['anchor_coverage']['hospital']
            assert properties['anchor_coverage']['terminal']
            assert all(properties['anchor_coverage'].values())
            assert not properties['operational_approval']
            assert not properties['public_traffic_enabled']
            assert connection.execute(text('''SELECT ST_IsValid(
              ST_SetSRID(ST_GeomFromGeoJSON(:geom),4326))'''),
              {'geom': json.dumps(candidate['geometry'])}).scalar_one()
            report = json.loads((STUDY / 'contraste-huella-sondeo.json').read_text(encoding='utf-8'))
            geometry_hash = hashlib.sha256(json.dumps(candidate['geometry'], sort_keys=True,
                                                     separators=(',', ':')).encode()).hexdigest()
            assert geometry_hash == report['candidate_geometry_sha256']
            # Contraste independiente del cálculo Python del informe, usando PostGIS.
            covered = connection.execute(text('''
              SELECT count(*) FILTER (WHERE ST_Covers(
                ST_SetSRID(ST_GeomFromGeoJSON(:geom),4326),
                ST_SetSRID(ST_GeomFromGeoJSON(value::text),4326)))
              FROM jsonb_array_elements(CAST(:points AS jsonb))
            '''), {'geom': json.dumps(candidate['geometry']), 'points': json.dumps([
                {'type': 'Point', 'coordinates': p['coordinates']} for p in plan['destinations']
            ])}).scalar_one()
            assert len(plan['destinations']) == report['sample_count'] == sum(report['counts'].values())
            assert covered == sum(v for k, v in report['counts'].items() if k.startswith('inside_'))
            # Rechaza un punto distante, independiente del algoritmo de contorno.
            assert connection.execute(text('''SELECT NOT ST_Covers(
              ST_SetSRID(ST_GeomFromGeoJSON(:geom),4326),
              ST_SetSRID(ST_MakePoint(-74,4),4326))'''),
              {'geom': json.dumps(candidate['geometry'])}).scalar_one()
    finally:
        engine.dispose()
