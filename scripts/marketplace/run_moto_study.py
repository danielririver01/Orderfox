"""Estudio autorizado por Daniel: un lote, hasta 50 consultas, sin reintentos.

No importa Flask/settings, no conecta BD, no modifica GO ni activa APIs.
El journal fijo de CLI impide repetir un lote, incluso si una respuesta se pierde.
"""
import argparse
import hashlib
import json
import math
import os
from datetime import datetime, timezone
from pathlib import Path

import requests

ROOT = Path(__file__).resolve().parents[2]
PLAN = ROOT / 'docs/05-MARKETPLACE/datos/estudio-riosucio/plan-moto.json'
JOURNAL = ROOT / '.pytest_cache/riosucio-moto-authorized-20261204.jsonl'
EXPECTED_SHA256 = 'eacb74c877a4c37622cb2db9a265a437136a88b4f67e2076900bca8e851df3ed'
URL = 'https://routes.googleapis.com/directions/v2:computeRoutes'


class StudyError(RuntimeError):
    pass


def _append(stream, record):
    record = {**record, 'at_utc': datetime.now(timezone.utc).isoformat()}
    stream.write(json.dumps(record, ensure_ascii=True) + '\n')
    stream.flush()
    os.fsync(stream.fileno())


def _route(response):
    payload = response.json()
    routes = payload.get('routes') if isinstance(payload, dict) else None
    if not isinstance(routes, list) or not routes or not isinstance(routes[0], dict):
        raise ValueError('Resultado sin ruta verificable')
    route = routes[0]
    meters, duration = route.get('distanceMeters'), route.get('duration')
    if type(meters) is not int or meters < 0 or not isinstance(duration, str) or not duration.endswith('s'):
        raise ValueError('Unidades no reconocidas')
    seconds = float(duration[:-1])
    if not math.isfinite(seconds) or seconds < 0:
        raise ValueError('Duración inválida')
    return {'distance_meters': meters, 'duration_seconds': seconds}


def run_study(plan_path, journal, *, api_key, approved=False, http_post=None):
    if approved is not True or not isinstance(api_key, str) or not api_key:
        raise StudyError('Se requiere autorización explícita y clave server-side configurada')
    raw = plan_path.read_bytes()
    if hashlib.sha256(raw).hexdigest() != EXPECTED_SHA256:
        raise StudyError('El archivo no coincide con el plan aprobado; no se ejecutó ninguna consulta')
    plan = json.loads(raw)
    if plan['max_requests'] != 50 or len(plan['destinations']) != 50:
        raise StudyError('El plan excede el alcance autorizado')
    journal.parent.mkdir(parents=True, exist_ok=True)
    lock = journal.with_suffix('.lock')
    try:
        descriptor = os.open(lock, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
    except FileExistsError:
        raise StudyError('Hay un bloqueo existente; verifica el proceso antes de continuar') from None
    os.close(descriptor)
    successful = []
    try:
        if journal.exists():
            raise StudyError('Hay un journal existente: no se repite ni reintenta el lote')
        with journal.open('x', encoding='utf-8') as stream:
            _append(stream, {'event': 'authorization', 'reference': 'Daniel, chat 2026-12-04: Autorizar el estudio acotado',
                             'max_requests': 50, 'plan_sha256': EXPECTED_SHA256,
                             'mode': 'TWO_WHEELER', 'estimated_usd_before_taxes_without_allowance': 0.75})
            for index, destination in enumerate(plan['destinations'], 1):
                def waypoint(point):
                    longitude, latitude = point['coordinates']
                    return {'location': {'latLng': {'latitude': latitude, 'longitude': longitude}}}

                body = {'origin': waypoint(plan['origin']), 'destination': waypoint(destination),
                        'travelMode': 'TWO_WHEELER', 'computeAlternativeRoutes': False,
                        'languageCode': 'es-CO', 'units': 'METRIC'}
                # Persistir ANTES de enviar: un timeout consume conservadoramente un intento.
                _append(stream, {'event': 'attempt', 'index': index, 'destination_osm_node_id': destination['osm_node_id']})
                try:
                    response = (http_post or requests.post)(URL, json=body,
                        headers={'X-Goog-Api-Key': api_key, 'X-Goog-FieldMask': 'routes.distanceMeters,routes.duration'},
                        timeout=10, allow_redirects=False)
                except requests.RequestException:
                    _append(stream, {'event': 'result', 'index': index, 'outcome': 'network_unknown'})
                    raise StudyError('Resultado de red incierto; lote detenido sin reintentos') from None
                if response.status_code != 200:
                    _append(stream, {'event': 'result', 'index': index, 'outcome': 'http_error',
                                     'http_status': response.status_code})
                    raise StudyError(f'HTTP {response.status_code}; lote detenido sin reintentos')
                try:
                    result = _route(response)
                except (ValueError, TypeError, KeyError):
                    _append(stream, {'event': 'result', 'index': index, 'outcome': 'invalid_result', 'http_status': 200})
                    raise StudyError('Respuesta no verificable; lote detenido sin reintentos') from None
                _append(stream, {'event': 'result', 'index': index, 'outcome': 'ok', 'http_status': 200, **result})
                successful.append(result)
        return {'attempts': len(successful), 'successful_routes': len(successful),
                'within_12_minutes': sum(row['duration_seconds'] <= 720 for row in successful),
                'min_duration_seconds': min(row['duration_seconds'] for row in successful),
                'max_duration_seconds': max(row['duration_seconds'] for row in successful),
                'estimated_usd_before_taxes_without_allowance': len(successful) * 15 / 1000,
                'source': 'Google Maps - Routes API', 'mode': 'TWO_WHEELER',
                'warning': 'Rutas de moto beta: no certifican accesos seguros ni tiempos reales de reparto.'}
    finally:
        lock.unlink()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--approved-up-to-50', action='store_true')
    args = parser.parse_args()
    if not args.approved_up_to_50:
        raise SystemExit('No se ejecuta sin la autorización explícita --approved-up-to-50')
    from dotenv import dotenv_values

    key = os.environ.get('GOOGLE_ROUTES_API_KEY') or dotenv_values(ROOT / '.env').get('GOOGLE_ROUTES_API_KEY')
    try:
        result = run_study(PLAN, JOURNAL, api_key=key, approved=True)
    except StudyError as exc:
        raise SystemExit(str(exc)) from None
    print(json.dumps(result, ensure_ascii=True, indent=2))


if __name__ == '__main__':
    main()
