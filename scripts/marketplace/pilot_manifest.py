"""VLZ-77: preflight puro de datos operativos, sin conexiones ni activación.

No reemplaza el importador transaccional, PostGIS ni la validación del mapa.
Uso: python -m scripts.marketplace.pilot_manifest ruta.json
Salida 0: preflight completo; 2: puertas de carga pendientes; 1: entrada inválida.
"""
import argparse
import hashlib
import json
import math
from pathlib import Path


class ManifestError(ValueError):
    """Datos no reconocidos o política que aún no se puede asumir."""


FIELDS = frozenset({
    'schema_version', 'city', 'version', 'currency', 'approval_reference', 'synthetic',
    'activate', 'tariffs', 'free_delivery_threshold_cop', 'free_delivery_funder',
    'minimum_products_cop', 'commissions_percent', 'incentive_percent_of_commission',
    'discount_threshold_policy', 'promise_zone',
})


def _keys(value, expected, label):
    if not isinstance(value, dict) or set(value) != set(expected):
        raise ManifestError(f'Campos incompletos o desconocidos: {label}')


def _integer(value, label, maximum=2_147_483_647, minimum=0):
    if type(value) is not int or not minimum <= value <= maximum:
        raise ManifestError(f'{label} requiere un entero entre {minimum} y {maximum}')


def _text(value, label):
    if not isinstance(value, str) or not 1 <= len(value.strip()) <= 200 or '\x00' in value:
        raise ManifestError(f'{label} requiere texto de 1 a 200 caracteres')


def _zone(zone):
    if zone is None:
        return ['Falta geometría con evidencia y validación de la zona de promesa']
    _keys(zone, {'geometry', 'map_source', 'route_evidence', 'anchors', 'local_reviews'}, 'promise_zone')
    _keys(zone['geometry'], {'type', 'coordinates'}, 'geometry')
    if zone['geometry']['type'] != 'Polygon':
        raise ManifestError('La zona requiere un Polygon GeoJSON WGS84')
    coordinates = zone['geometry']['coordinates']
    if not isinstance(coordinates, list) or len(coordinates) != 1:
        raise ManifestError('La primera zona requiere un único anillo exterior')
    ring = coordinates[0]
    if not isinstance(ring, list) or not 4 <= len(ring) <= 1000 or ring[0] != ring[-1]:
        raise ManifestError('El anillo debe estar cerrado y tener entre 4 y 1000 puntos')
    for point in ring:
        if (not isinstance(point, list) or len(point) != 2
                or any(type(v) not in (int, float) or not math.isfinite(v) for v in point)
                or not -180 <= point[0] <= 180 or not -90 <= point[1] <= 90):
            raise ManifestError('Coordenadas inválidas: usar longitud, latitud en WGS84')
    if len({tuple(p) for p in ring[:-1]}) < 3:
        raise ManifestError('El polígono necesita al menos tres vértices diferentes')
    _text(zone['map_source'], 'map_source')
    _text(zone['route_evidence'], 'route_evidence')
    anchors = {'parque', 'hospital', 'terminal', 'alcaldia', 'colegios', 'zona_comercial'}
    _keys(zone['anchors'], anchors, 'anchors')
    for anchor in zone['anchors'].values():
        _text(anchor, 'referencia de ancla')
    if not isinstance(zone['local_reviews'], list) or any(
            not isinstance(value, str) or not value.strip() for value in zone['local_reviews']):
        raise ManifestError('Las revisiones locales requieren referencias de evidencia')
    # La validación con 3–5 actores ocurre durante VLZ-75, después de la v0.
    # Exigirla aquí crearía un ciclo VLZ-77 → VLZ-75 → VLZ-77.
    return ['Falta comprobar geometría, anclas e isocrona contra PostGIS y evidencia de rutas']


def validate_manifest(manifest):
    """Comprueba estructura; no certifica aprobaciones, geometrías ni financiación."""
    _keys(manifest, FIELDS, 'manifest')
    if type(manifest['schema_version']) is not int or manifest['schema_version'] != 1:
        raise ManifestError('Versión de esquema no soportada')
    for key in ('city', 'version', 'approval_reference'):
        _text(manifest[key], key)
    if manifest['currency'] != 'COP' or manifest['free_delivery_funder'] != 'velzia':
        raise ManifestError('El piloto usa COP y Velzia financia la gratuidad')
    if manifest['synthetic'] is not False or manifest['activate'] is not False:
        raise ManifestError('Este preflight no activa tráfico ni admite datos sintéticos como operativos')
    if manifest['discount_threshold_policy'] != 'pending':
        raise ManifestError('No asumir el tratamiento de descuentos todavía no aprobado')
    _keys(manifest['tariffs'], {'promise', 'extended'}, 'tariffs')
    for name, tariff in manifest['tariffs'].items():
        _keys(tariff, {'base_cop', 'included_meters', 'per_started_km_cop'}, name)
        for field, amount in tariff.items():
            _integer(amount, field, minimum=1 if field == 'included_meters' else 0)
    for key in ('free_delivery_threshold_cop', 'minimum_products_cop'):
        _integer(manifest[key], key, minimum=1)
    _keys(manifest['commissions_percent'], {'default', 'supermarket'}, 'commissions_percent')
    for value in manifest['commissions_percent'].values():
        _integer(value, 'comisión', maximum=100)
    _integer(manifest['incentive_percent_of_commission'], 'bolsa de incentivos', maximum=100)
    blockers = _zone(manifest['promise_zone'])
    encoded = json.dumps(manifest, ensure_ascii=False, sort_keys=True, separators=(',', ':'), allow_nan=False)
    return {
        'scope': 'preflight_only', 'city': manifest['city'], 'version': manifest['version'],
        'sha256': hashlib.sha256(encoded.encode('utf-8')).hexdigest(),
        'ready_for_load': not blockers, 'blockers': blockers,
        'tariffs': json.loads(json.dumps(manifest['tariffs'])),
        'free_delivery_threshold_cop': manifest['free_delivery_threshold_cop'],
        'commissions_percent': dict(manifest['commissions_percent']),
        'incentive_percent_of_commission': manifest['incentive_percent_of_commission'],
        'discount_threshold_policy': manifest['discount_threshold_policy'],
        'database_writes': False, 'provider_calls': False,
    }


def preview_tariff(manifest, *, coverage, distance_meters, products_cop):
    """Simulación sin pedidos ni pagos; solo COP/metros enteros, sin descuentos.

    La cobertura llega de un estudio espacial, nunca se deduce de la distancia.
    No hace reservas, no liquida y no sustituye la cotización pública existente.
    """
    validate_manifest(manifest)
    if coverage not in ('promise', 'extended'):
        raise ManifestError('La cobertura debe ser promise o extended')
    _integer(distance_meters, 'distance_meters')
    _integer(products_cop, 'products_cop', minimum=manifest['minimum_products_cop'])
    tariff = manifest['tariffs'][coverage]
    extra_meters = max(0, distance_meters - tariff['included_meters'])
    started_km = (extra_meters + 999) // 1000
    offered = tariff['base_cop'] + started_km * tariff['per_started_km_cop']
    customer_fee = 0 if products_cop >= manifest['free_delivery_threshold_cop'] else offered
    return {
        'scope': 'simulation_only', 'coverage': coverage, 'distance_meters': distance_meters,
        'products_cop': products_cop, 'customer_delivery_cop': customer_fee,
        'customer_total_cop': products_cop + customer_fee, 'courier_offered_cop': offered,
        'velzia_delivery_funding_cop': offered - customer_fee,
        'manifest_sha256': validate_manifest(manifest)['sha256'],
    }


def _load(path):
    if path.stat().st_size > 1_000_000:
        raise ManifestError('El manifiesto supera 1 MB')

    def unique_pairs(pairs):
        result = {}
        for key, value in pairs:
            if key in result:
                raise ManifestError(f'Clave JSON repetida: {key}')
            result[key] = value
        return result

    return json.loads(path.read_text(encoding='utf-8-sig'), object_pairs_hook=unique_pairs)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('manifest', type=Path)
    args = parser.parse_args(argv)
    try:
        result = validate_manifest(_load(args.manifest))
    except (ManifestError, OSError, UnicodeError, ValueError) as exc:
        print(json.dumps({'error': str(exc)}, ensure_ascii=True))
        return 1
    print(json.dumps(result, ensure_ascii=True, indent=2))
    return 0 if result['ready_for_load'] else 2


if __name__ == '__main__':
    raise SystemExit(main())
