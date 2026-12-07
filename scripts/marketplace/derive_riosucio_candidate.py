"""Derivar una propuesta de huella urbana con PostGIS; sin APIs ni publicación."""
import hashlib
import json

from sqlalchemy import text


def derive(connection, source_bytes, origin, anchors):
    """El llamador suministra conexión aislada; nunca se lee DATABASE_URL."""
    source = json.loads(source_bytes)
    buildings = [feature['geometry'] for feature in source['features']
                 if feature['properties'].get('kind') == 'building'
                 and feature['geometry']['type'] == 'Polygon']
    if not buildings:
        raise ValueError('Faltan edificaciones poligonales')
    # Hospitales y parques pueden estar mapeados como predios, sin building=*.
    # Incluir sus áreas OSM evita tratar sus patios como suelo ajeno a la ciudad.
    facilities = []
    for feature in source['features']:
        tags = feature['properties'].get('tags', {})
        geometry = feature['geometry']
        if ((tags.get('amenity') in {'hospital', 'townhall', 'bus_station'}
                or tags.get('leisure') == 'park')
                and geometry['type'] == 'LineString'
                and geometry['coordinates'][0] == geometry['coordinates'][-1]):
            facilities.append({'type': 'Polygon', 'coordinates': [geometry['coordinates']]})
    # EPSG:32618 (UTM 18N, WGS84) permite expresar separación y margen en metros.
    # Son parámetros de investigación, no una promesa de tiempo de entrega.
    result = connection.execute(text('''
        WITH buildings AS (
          SELECT ordinality AS id, ST_Transform(ST_CollectionExtract(ST_MakeValid(
            ST_SetSRID(ST_GeomFromGeoJSON(value::text),4326)),3),32618) AS geom
          FROM jsonb_array_elements(CAST(:buildings AS jsonb)) WITH ORDINALITY
        ), clusters AS (
          SELECT *, ST_ClusterDBSCAN(geom, eps := 50, minpoints := 1)
            OVER (ORDER BY id) AS cluster FROM buildings
        ), chosen AS (
          SELECT cluster FROM clusters ORDER BY ST_Distance(geom,
            ST_Transform(ST_SetSRID(ST_MakePoint(:lon,:lat),4326),32618)),id LIMIT 1
        ), footprint AS (
          SELECT ST_UnaryUnion(ST_Collect(ST_Buffer(geom,30,'quad_segs=2'))) AS geom,
            count(*) FILTER (WHERE id <= :building_count) AS count,
            count(*) FILTER (WHERE id > :building_count) AS facilities
          FROM clusters WHERE cluster=(SELECT cluster FROM chosen)
        ), candidate AS (
          SELECT ST_SimplifyPreserveTopology(
            ST_MakePolygon(ST_ExteriorRing(geom)),20) AS geom,count,facilities FROM footprint
        )
        SELECT ST_AsGeoJSON(ST_Transform(geom,4326),7) AS geometry,
          ST_Area(geom) AS area, ST_NPoints(geom) AS vertices,
          ST_IsValid(geom) AS valid, ST_GeometryType(geom) AS kind,count,facilities
        FROM candidate
    '''), {'buildings': json.dumps(buildings + facilities), 'building_count': len(buildings),
           'lon': origin[0], 'lat': origin[1]}).mappings().one()
    if not result['valid'] or result['kind'] != 'ST_Polygon':
        raise ValueError('La derivación no produjo un polígono válido único')
    geometry = json.loads(result['geometry'])
    checks = {}
    for name, anchor in anchors.items():
        checks[name] = bool(connection.execute(text('''
          SELECT ST_Covers(ST_SetSRID(ST_GeomFromGeoJSON(:geometry),4326),
            ST_SetSRID(ST_MakePoint(:lon,:lat),4326))
        '''), {'geometry': json.dumps(geometry), 'lon': anchor['coordinates'][0],
               'lat': anchor['coordinates'][1]}).scalar_one())
    return {'type': 'Feature', 'geometry': geometry, 'properties': {
        'status': 'proposal_requires_operational_review', 'operational_approval': False,
        'public_traffic_enabled': False, 'source_sha256': hashlib.sha256(source_bytes).hexdigest(),
        'source_buildings': len(buildings), 'selected_buildings': result['count'],
        'selected_facility_areas': result['facilities'],
        'area_m2': round(result['area'], 2), 'vertices': result['vertices'],
        'parameters': {'metric_crs': 'EPSG:32618', 'cluster_gap_m': 50,
                       'method': 'connected_buffer_union_exterior',
                       'buffer_m': 30, 'simplify_m': 20, 'fill_interior_holes': True},
        'anchor_coverage': checks,
        'attribution': '© OpenStreetMap contributors · ODbL 1.0',
        'limitations': ['Huella de edificaciones; no es isocrona ni límite municipal.',
                        'No acredita acceso vial ni tiempos desde cada comercio.',
                        'Anclas aproximadas; requiere contraste operativo antes de publicar.'],
    }}
