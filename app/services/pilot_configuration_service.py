"""Carga interna de versiones completas. Sin endpoint público ni activación.

La sesión debe estar libre de escrituras ajenas: el servicio posee su transacción.
La preparación se puede hacer sin mapa; con mapa crea una zona INACTIVA y valida
su geometría en PostGIS. No certifica isocronas ni testimonios por recibir texto.
"""
import hashlib
import json
from datetime import datetime, timezone

from geoalchemy2.elements import WKBElement
from sqlalchemy import func, text

from app.models import DeliveryZone, MarketplaceCategory, User, db
from app.models.pilot_configuration import (
    CommissionRule,
    DeliveryTariffRule,
    MarketplaceOperatingVersion,
)
from scripts.marketplace.pilot_manifest import preview_tariff, validate_manifest


def _zone(manifest):
    zone = manifest['promise_zone']
    if zone is None:
        return None
    geometry = json.dumps(zone['geometry'], allow_nan=False)
    result = db.session.execute(text(
        'WITH g AS (SELECT ST_SetSRID(ST_GeomFromGeoJSON(:geometry),4326) AS shape) '
        'SELECT ST_IsValid(shape),NOT ST_IsEmpty(shape),ST_Area(shape)>0,ST_AsEWKB(shape) FROM g'
    ), {'geometry': geometry}).one()
    if not all(result[:3]):
        raise ValueError('La geometría no es un polígono válido y no vacío')
    row = DeliveryZone(city=manifest['city'], name='Preparación ' + manifest['version'],
                       polygon=WKBElement(bytes(result[3]), srid=4326, extended=True),
                       base_fee=manifest['tariffs']['promise']['base_cop'],
                       min_order=manifest['minimum_products_cop'], is_active=False)
    db.session.add(row)
    db.session.flush()
    return row.id


def stage_configuration(manifest, *, operator_id, supermarket_category_id):
    """Idempotente por ciudad/versión/hash y categoría; cambiar requiere nueva versión."""
    if db.session.new or db.session.dirty or db.session.deleted:
        raise ValueError('La carga requiere una sesión sin escrituras pendientes')
    if db.engine.dialect.name != 'postgresql':
        raise ValueError('La carga operativa requiere PostgreSQL/PostGIS')
    checked = validate_manifest(manifest)
    if len(manifest['city']) > 120 or len(manifest['version']) > 80:
        raise ValueError('Ciudad o versión demasiado larga para la carga')
    try:
        operator = db.session.get(User, operator_id) if type(operator_id) is int else None
        if operator is None or operator.role != 'operator' or not operator.is_active:
            raise ValueError('Se requiere un operador activo')
        category = db.session.get(MarketplaceCategory, supermarket_category_id) if type(supermarket_category_id) is int else None
        if category is None:
            raise ValueError('Selecciona la categoría real de supermercado')
        # Serializa operadores distintos de una misma ciudad, incluso antes de INSERT.
        lock = int.from_bytes(hashlib.sha256(manifest['city'].encode()).digest()[:8], 'big') & ((1 << 63) - 1)
        db.session.execute(text('SELECT pg_advisory_xact_lock(:key)'), {'key': lock})
        existing = MarketplaceOperatingVersion.query.filter_by(city=manifest['city'], version=manifest['version']).first()
        if existing:
            if existing.manifest_sha256 != checked['sha256'] or existing.supermarket_category_id != category.id:
                raise ValueError('La versión ya existe con otros datos; crea una versión nueva')
            read_configuration(existing.id)
            db.session.commit()
            return existing, False
        sequence = db.session.query(func.coalesce(func.max(CommissionRule.version), 0)).join(
            MarketplaceOperatingVersion, CommissionRule.configuration_id == MarketplaceOperatingVersion.id
        ).filter(MarketplaceOperatingVersion.city == manifest['city']).scalar() + 1
        row = MarketplaceOperatingVersion(
            city=manifest['city'], version=manifest['version'], manifest_sha256=checked['sha256'],
            manifest=json.dumps(manifest, ensure_ascii=False, sort_keys=True, separators=(',', ':')),
            zone_id=_zone(manifest), supermarket_category_id=category.id,
            free_delivery_threshold_cop=manifest['free_delivery_threshold_cop'],
            minimum_products_cop=manifest['minimum_products_cop'],
            incentive_percent_of_commission=manifest['incentive_percent_of_commission'],
            staged_by=operator.id, staged_at=datetime.now(timezone.utc))
        db.session.add(row)
        db.session.flush()
        for coverage, tariff in manifest['tariffs'].items():
            db.session.add(DeliveryTariffRule(configuration_id=row.id, coverage=coverage, **tariff))
        for scope, scope_id, key in [('global', None, 'default'), ('marketplace_category', category.id, 'supermarket')]:
            db.session.add(CommissionRule(configuration_id=row.id, scope=scope, scope_id=scope_id,
                                          percent=manifest['commissions_percent'][key], version=sequence))
        db.session.flush()
        read_configuration(row.id)
        db.session.commit()
        return row, True
    except Exception:
        db.session.rollback()
        raise


def read_configuration(configuration_id):
    """Lee las tablas de datos y contrasta la instantánea que acredita su origen."""
    row = db.session.get(MarketplaceOperatingVersion, configuration_id)
    if row is None:
        raise ValueError('Configuración no encontrada')
    manifest = json.loads(row.manifest)
    checked = validate_manifest(manifest)
    tariffs = {rule.coverage: {'base_cop': rule.base_cop, 'included_meters': rule.included_meters,
                               'per_started_km_cop': rule.per_started_km_cop}
               for rule in DeliveryTariffRule.query.filter_by(configuration_id=row.id).all()}
    commissions = CommissionRule.query.filter_by(configuration_id=row.id).all()
    actual = {(rule.scope, rule.scope_id): rule.percent for rule in commissions}
    expected = {('global', None): manifest['commissions_percent']['default'],
                ('marketplace_category', row.supermarket_category_id): manifest['commissions_percent']['supermarket']}
    if (checked['sha256'] != row.manifest_sha256 or tariffs != manifest['tariffs'] or actual != expected
            or len(commissions) != 2 or row.city != manifest['city'] or row.version != manifest['version']
            or row.free_delivery_threshold_cop != manifest['free_delivery_threshold_cop']
            or row.minimum_products_cop != manifest['minimum_products_cop']
            or row.incentive_percent_of_commission != manifest['incentive_percent_of_commission']):
        raise ValueError('La configuración no coincide con su evidencia de origen')
    from app.services.pilot_publication_service import publication_state
    status, enabled = publication_state(row.id)
    return {'id': row.id, 'status': status, 'public_traffic_enabled': enabled, 'manifest': manifest,
            'manifest_sha256': row.manifest_sha256, 'zone_id': row.zone_id, 'tariffs': tariffs,
            'free_delivery_threshold_cop': row.free_delivery_threshold_cop,
            'incentive_percent_of_commission': row.incentive_percent_of_commission,
            'blockers': checked['blockers']}


def preview_configuration(configuration_id, *, coverage, distance_meters, products_cop):
    """Consumo explícito de la versión persistida para ensayo; jamás habilita ventas."""
    saved = read_configuration(configuration_id)
    result = preview_tariff(saved['manifest'], coverage=coverage, distance_meters=distance_meters,
                            products_cop=products_cop)
    return {**result, 'configuration_id': configuration_id, 'configuration_status': saved['status']}
