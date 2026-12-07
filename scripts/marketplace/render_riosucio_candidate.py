"""Mapa de propuesta OSM reproducible, sin mapas remotos ni resultados Google."""
import argparse
import json
import math
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

from scripts.marketplace.build_riosucio_study import ATTRIBUTION, BOUNDS


def render(study, candidate, target):
    features = json.loads((study / 'source.geojson').read_text(encoding='utf-8'))['features']
    anchors = json.loads((study / 'anclas-estudio.json').read_text(encoding='utf-8'))['anchors']
    canvas = Image.new('RGB', (1100, 1120), '#f5f7fa')
    draw = ImageDraw.Draw(canvas)
    font_path = Path(__file__).resolve().parents[2] / 'mobile/packages/ui/assets/operations/PlusJakartaSans-Regular.ttf'
    ring_coordinates = candidate['geometry']['coordinates'][0]
    # La consulta OSM puede devolver predios que cruzan la ventana original.
    bounds = (min(BOUNDS[0], min(p[0] for p in ring_coordinates)-0.001),
              min(BOUNDS[1], min(p[1] for p in ring_coordinates)-0.001),
              max(BOUNDS[2], max(p[0] for p in ring_coordinates)+0.001),
              max(BOUNDS[3], max(p[1] for p in ring_coordinates)+0.001))
    longitude_factor = math.cos(math.radians((bounds[1]+bounds[3])/2))
    scale = min(1000 / ((bounds[2]-bounds[0])*longitude_factor),
                790 / (bounds[3]-bounds[1]))
    center = ((bounds[0]+bounds[2])/2, (bounds[1]+bounds[3])/2)

    def font(size):
        return ImageFont.truetype(str(font_path), size)

    def project(point):
        return (540 + (point[0]-center[0])*longitude_factor*scale,
                535 - (point[1]-center[1])*scale)

    ring = [project(p) for p in candidate['geometry']['coordinates'][0]]
    draw.polygon(ring, fill='#deedbd')
    for feature in features:
        shape, properties = feature['geometry'], feature['properties']
        if properties['kind'] == 'building' and shape['type'] == 'Polygon':
            draw.polygon([project(p) for p in shape['coordinates'][0]], fill='#bdc7cf')
        elif properties['tags'].get('highway') and shape['type'] == 'LineString':
            draw.line([project(p) for p in shape['coordinates']], fill='#7b8b9a', width=1)
    draw.line(ring, fill='#518300', width=3)
    for index, anchor in enumerate(anchors.values(), 1):
        if anchor.get('location_scope') == 'representative_square_point_not_stall_or_verified_access':
            continue  # Comparte ubicación con el marcador 1; no fingir otro acceso.
        x, y = project(anchor['coordinates'])
        offset_x, offset_y = {1: (-25, 12), 4: (22, 3)}.get(index, (0, 0))
        if offset_x or offset_y:
            draw.line((x, y, x+offset_x, y+offset_y), fill='#17212e', width=1)
            draw.ellipse((x-2, y-2, x+2, y+2), fill='#17212e')
            x, y = x+offset_x, y+offset_y
        draw.ellipse((x-9, y-9, x+9, y+9), fill='#17212e', outline='white', width=2)
        draw.text((x-4, y-8), str(index), fill='white', font=font(11))
    # Recortar la ventana: las vías fuente pueden extenderse fuera de la consulta.
    for box in [(0, 0, 1100, 139), (0, 931, 1100, 1120),
                (0, 140, 39, 930), (1041, 140, 1100, 930)]:
        draw.rectangle(box, fill='#f5f7fa')
    draw.text((998, 160), 'N ↑', fill='#18222e', font=font(20))
    bar = 500 / 111_320 * scale  # Escala local aproximada para lectura del estudio.
    draw.line((70, 890, 70+bar, 890), fill='#18222e', width=4)
    draw.text((70, 898), '≈ 500 m', fill='#18222e', font=font(13))
    properties = candidate['properties']
    lines = [
        ((40, 24), 'Riosucio · propuesta de huella urbana v0', 27),
        ((40, 66), 'Borde verde: agrupación de edificios OSM. Requiere revisión operativa.', 18),
        ((40, 100), 'NO ACTIVADA · NO ES ISOCRONA · sin resultados Google superpuestos', 15),
        ((40, 947), (f"Área aproximada: {properties['area_m2']/1e6:.2f} km² · "
         f"{properties['selected_buildings']} edificios · {properties['vertices']} vértices"), 16),
        ((40, 980), '1 Candelaria / comercio temporal* · 2 Hospital · 3 Terminal · 4 Alcaldía', 16),
        ((40, 1008), '5 Normal Superior* · 6 Fundadores*   (*esquinas aproximadas, no entradas)', 15),
        ((40, 1040), '*Revalidar reubicación comercial. Entradas y accesos sin comprobar en campo.', 14),
        ((40, 1074), ATTRIBUTION, 13),
    ]
    for position, value, size in lines:
        draw.text(position, value, fill='#18222e', font=font(size))
    canvas.save(target)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('study', type=Path)
    parser.add_argument('candidate', type=Path)
    parser.add_argument('output', type=Path)
    args = parser.parse_args()
    render(args.study, json.loads(args.candidate.read_text(encoding='utf-8')), args.output)
