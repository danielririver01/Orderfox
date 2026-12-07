"""Construye estudio OSM y plan de 50 puntos; no consulta APIs ni define cobertura."""
import argparse
import hashlib
import html
import json
import math
from pathlib import Path

BOUNDS = (-75.720, 5.405, -75.685, 5.438)  # ventana de consulta, NO zona de promesa
ORIGIN_PARK = 508263502  # Plaza de la Candelaria en el extracto OSM, no puerta de acceso
MOTOR_ROADS = frozenset({'primary', 'secondary', 'tertiary', 'residential', 'unclassified',
                         'living_street', 'service', 'primary_link', 'secondary_link', 'tertiary_link'})
ATTRIBUTION = '© OpenStreetMap contributors · ODbL 1.0 · https://www.openstreetmap.org/copyright'


def _center(element):
    if 'lon' in element:
        return [element['lon'], element['lat']]
    points = element.get('geometry', [])
    if points and points[0] == points[-1]:
        points = points[:-1]
    if not points:
        return None
    return [sum(p['lon'] for p in points) / len(points), sum(p['lat'] for p in points) / len(points)]


def _distance(a, b):
    # Aproximación local solo para distribuir muestras; NUNCA mide rutas ni fija tarifas.
    x = (a[0] - b[0]) * math.cos(math.radians((a[1] + b[1]) / 2))
    y = a[1] - b[1]
    return (x * x + y * y) * 111_320 ** 2


def _inside(point):
    west, south, east, north = BOUNDS
    return west <= point[0] <= east and south <= point[1] <= north


def _points(roads):
    nodes = {}
    for element in roads:
        tags = element.get('tags', {})
        if tags.get('highway') not in MOTOR_ROADS:
            continue
        if any(tags.get(key) in ('no', 'private') for key in ('access', 'motor_vehicle', 'motorcycle')):
            continue
        if tags.get('service') == 'parking_aisle':
            continue
        for node_id, value in zip(element.get('nodes', []), element.get('geometry', []), strict=True):
            point = [value['lon'], value['lat']]
            if _inside(point):
                nodes[node_id] = point
    return nodes


def build_plan(roads, count=50):
    if type(count) is not int or not 1 <= count <= 50:
        raise ValueError('El estudio está limitado a entre 1 y 50 destinos')
    park = next((e for e in roads if e['type'] == 'way' and e['id'] == ORIGIN_PARK), None)
    if park is None:
        raise ValueError('Falta el parque de referencia del extracto OSM')
    nodes = _points(roads)
    if len(nodes) <= count:
        raise ValueError('No hay suficientes nodos viales distintos para la muestra')
    origin_id = min(nodes, key=lambda key: (_distance(nodes[key], _center(park)), key))
    origin = {'osm_node_id': origin_id, 'coordinates': nodes.pop(origin_id)}
    # Máxima separación sucesiva: estudiar bordes y centro, sin inventar una isocrona.
    selected = []
    reference = [origin['coordinates']]
    for _ in range(count):
        node_id = max(nodes, key=lambda key: (min(_distance(nodes[key], point) for point in reference), -key))
        point = nodes.pop(node_id)
        selected.append({'osm_node_id': node_id, 'coordinates': point})
        reference.append(point)
    return {
        'status': 'proposal_not_executed', 'public_traffic_enabled': False,
        'origin_reference': f'https://www.openstreetmap.org/way/{ORIGIN_PARK}',
        'origin': origin, 'destinations': selected, 'max_requests': count,
        'proposed_provider': 'Google Routes Compute Routes', 'proposed_travel_mode': 'TWO_WHEELER',
        'billing_sku': 'Compute Routes Enterprise', 'approval_required': True,
        'estimated_usd_without_free_allowance_before_taxes': count * 15 / 1000,
        'pricing_reference': 'https://developers.google.com/maps/billing-and-pricing/pricing',
        'provider_calls_made': 0, 'attribution': ATTRIBUTION,
        'limitations': ['Muestreo inicial; 50 puntos no certifican por sí solos una isocrona.',
                        'Etiquetas OSM no garantizan acceso legal ni transitabilidad actual.',
                        'Origen aproximado: nodo vial próximo al centro geométrico del parque.'],
    }


def _feature(element, building=False):
    tags = element.get('tags', {})
    geometry = element.get('geometry')
    if geometry:
        coordinates = [[p['lon'], p['lat']] for p in geometry]
        shape = {'type': 'Polygon', 'coordinates': [coordinates]} if building and coordinates[0] == coordinates[-1] else {
            'type': 'LineString', 'coordinates': coordinates}
    else:
        point = _center(element)
        if point is None:
            return None
        shape = {'type': 'Point', 'coordinates': point}
    return {'type': 'Feature', 'geometry': shape, 'properties': {
        'osm_type': element['type'], 'osm_id': element['id'], 'tags': tags,
        'osm_node_ids': element.get('nodes', []), 'kind': 'building' if building else 'road_or_poi',
    }}


def _map(features, plan):
    west, south, east, north = BOUNDS
    width = 940

    def project(point):
        return (40 + (point[0] - west) / (east - west) * 850,
                130 + (north - point[1]) / (north - south) * 800)

    parts = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="1060" viewBox="0 0 {width} 1060">',
             '<rect width="100%" height="100%" fill="#f5f7fa"/>',
             '<style>text{font-family:Arial,sans-serif;fill:#18222e}.small{font-size:13px}</style>',
             '<text x="40" y="42" font-size="25" font-weight="bold">Riosucio · estudio de datos públicos</text>',
             '<text x="40" y="72" font-size="16">Edificaciones, calles y 50 puntos propuestos para contrastar tiempos.</text>',
             '<text x="40" y="99" font-size="15" fill="#9b3f22">PUNTOS DE SONDEO · NO ES ZONA OPERATIVA NI ISOCRONA</text>',
             '<defs><clipPath id="study"><rect x="40" y="130" width="850" height="800"/></clipPath></defs>',
             '<g clip-path="url(#study)">']
    for feature in features:
        shape, properties = feature['geometry'], feature['properties']
        if properties['kind'] == 'building':
            coordinates = shape['coordinates'][0] if shape['type'] == 'Polygon' else shape['coordinates']
            points = ' '.join(f'{x:.2f},{y:.2f}' for x, y in map(project, coordinates))
            parts.append(f'<polygon points="{points}" fill="#d3dbe5" stroke="#b7c4d4" stroke-width=".3"/>')
        elif properties['tags'].get('highway') and shape['type'] == 'LineString':
            points = ' '.join(f'{x:.2f},{y:.2f}' for x, y in map(project, shape['coordinates']))
            parts.append(f'<polyline points="{points}" fill="none" stroke="#728396" stroke-width="1.2"/>')
    for index, point in enumerate(plan['destinations'], 1):
        x, y = project(point['coordinates'])
        parts.append(f'<circle cx="{x:.2f}" cy="{y:.2f}" r="6" fill="#2563eb" stroke="white"/>')
        label_x, label_y = min(max(x+8, 48), 865), min(max(y+4, 146), 917)
        parts.append(f'<text x="{label_x:.2f}" y="{label_y:.2f}" class="small">{index}</text>')
    x, y = project(plan['origin']['coordinates'])
    parts.extend([f'<circle cx="{x:.2f}" cy="{y:.2f}" r="9" fill="#d04f2a" stroke="white"/>',
                  f'<text x="{x+12:.2f}" y="{y-10:.2f}" class="small">Origen del estudio</text>', '</g>',
                  '<text x="40" y="963" class="small">Azul: destinos de muestra · Naranja: nodo vial próximo a Plaza de la Candelaria</text>',
                  '<text x="40" y="988" class="small">El rectángulo delimita la consulta de datos; no delimita ventas ni zona de promesa.</text>',
                  f'<text x="40" y="1015" class="small">{html.escape(ATTRIBUTION)}</text>',
                  '<text x="40" y="1040" class="small">No incluye datos Google ni representa una isocrona. Nombres y accesos pendientes de contraste.</text>',
                  '</svg>'])
    return '\n'.join(parts)


def _png(features, plan, target):
    # Pillow ya es dependencia de pruebas del repositorio. No descarga imágenes.
    from PIL import Image, ImageDraw, ImageFont

    canvas = Image.new('RGB', (940, 1060), '#f5f7fa')
    draw = ImageDraw.Draw(canvas)
    font_path = Path(__file__).resolve().parents[2] / 'mobile/packages/ui/assets/operations/PlusJakartaSans-Regular.ttf'

    def font(size):
        return ImageFont.truetype(str(font_path), size)

    def project(point):
        return (40 + (point[0] - BOUNDS[0]) / (BOUNDS[2] - BOUNDS[0]) * 850,
                130 + (BOUNDS[3] - point[1]) / (BOUNDS[3] - BOUNDS[1]) * 800)

    for feature in features:
        shape, properties = feature['geometry'], feature['properties']
        if properties['kind'] == 'building':
            coordinates = shape['coordinates'][0] if shape['type'] == 'Polygon' else shape['coordinates']
            draw.polygon([project(point) for point in coordinates], fill='#d3dbe5', outline='#b7c4d4')
        elif properties['tags'].get('highway') and shape['type'] == 'LineString':
            draw.line([project(point) for point in shape['coordinates']], fill='#728396', width=1)
    for index, point in enumerate(plan['destinations'], 1):
        x, y = project(point['coordinates'])
        draw.ellipse((x-6, y-6, x+6, y+6), fill='#2563eb', outline='white')
        draw.text((min(max(x+8, 48), 865), min(max(y-5, 133), 913)),
                  str(index), fill='#18222e', font=font(12))
    x, y = project(plan['origin']['coordinates'])
    draw.ellipse((x-9, y-9, x+9, y+9), fill='#d04f2a', outline='white')
    draw.text((x+12, y-20), 'Origen del estudio', fill='#18222e', font=font(13))
    # Recortar la ventana de estudio sin dejar geometrías sobre encabezado/leyenda.
    draw.rectangle((0, 0, 940, 129), fill='#f5f7fa')
    draw.rectangle((0, 931, 940, 1060), fill='#f5f7fa')
    draw.rectangle((0, 130, 39, 930), fill='#f5f7fa')
    draw.rectangle((891, 130, 940, 930), fill='#f5f7fa')
    for position, value, size, color in [
        ((40, 17), 'Riosucio · estudio de datos públicos', 25, '#18222e'),
        ((40, 54), 'Edificaciones, calles y 50 puntos propuestos para contrastar tiempos.', 16, '#18222e'),
        ((40, 84), 'PUNTOS DE SONDEO · NO ES ZONA OPERATIVA NI ISOCRONA', 15, '#9b3f22'),
        ((40, 947), 'Azul: destinos de muestra · Naranja: nodo próximo a Plaza de la Candelaria', 13, '#18222e'),
        ((40, 976), 'El rectángulo es una ventana de consulta; no delimita ventas ni zona de promesa.', 13, '#18222e'),
        ((40, 1003), ATTRIBUTION, 12, '#18222e'),
        ((40, 1030), 'Sin datos Google. No es una isocrona; nombres y accesos pendientes de contraste.', 12, '#18222e'),
    ]:
        draw.text(position, value, fill=color, font=font(size))
    canvas.save(target)


def build(roads_path, buildings_path, output):
    roads_raw, buildings_raw = roads_path.read_bytes(), buildings_path.read_bytes()
    roads_data, buildings_data = json.loads(roads_raw), json.loads(buildings_raw)
    if roads_data.get('remark') or buildings_data.get('remark'):
        raise ValueError('Overpass devolvió advertencias: no presentar el extracto como completo')
    roads, buildings = roads_data['elements'], buildings_data['elements']
    plan = build_plan(roads)
    features = [item for item in [*(_feature(e) for e in roads), *(_feature(e, True) for e in buildings)] if item]
    collection = {'type': 'FeatureCollection', 'name': 'Riosucio research only', 'attribution': ATTRIBUTION,
                  'license': 'https://opendatacommons.org/licenses/odbl/1-0/',
                  'operational_coverage': False, 'features': features}
    provenance = {'source': 'https://ovp.dresel.systems/api-sa/interpreter', 'bounds': list(BOUNDS),
                  'osm_timestamp_roads': roads_data['osm3s']['timestamp_osm_base'],
                  'osm_timestamp_buildings': buildings_data['osm3s']['timestamp_osm_base'],
                  'sha256_roads_response': hashlib.sha256(roads_raw).hexdigest(),
                  'sha256_buildings_response': hashlib.sha256(buildings_raw).hexdigest(),
                  'road_and_poi_elements': len(roads), 'building_elements': len(buildings),
                  'roads_query': 'way[highway]; nwr[amenity~hospital|townhall|bus_station|school|marketplace]; nwr[leisure=park]',
                  'buildings_query': 'way[building]; out geom', 'attribution': ATTRIBUTION,
                  'operational_coverage': False}
    output.mkdir(parents=True, exist_ok=True)
    for name, data in [('source.geojson', collection), ('plan-moto.json', plan), ('provenance.json', provenance)]:
        (output / name).write_text(json.dumps(data, ensure_ascii=False, separators=(',', ':')), encoding='utf-8')
    (output / 'mapa-estudio.svg').write_text(_map(features, plan), encoding='utf-8')
    _png(features, plan, output / 'mapa-estudio.png')
    return provenance


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('roads', type=Path)
    parser.add_argument('buildings', type=Path)
    parser.add_argument('output', type=Path)
    args = parser.parse_args()
    print(json.dumps(build(args.roads, args.buildings, args.output), ensure_ascii=True, indent=2))


if __name__ == '__main__':
    main()
