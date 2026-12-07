"""Publicación explícita y auditada. Sin endpoint, UI ni aprobación implícita."""
import json
from datetime import datetime, timedelta, timezone

from sqlalchemy import or_, text

from app.models import DeliveryZone, User, db
from app.models.pilot_configuration import (
    MarketplaceOperatingVersion,
    OperatingPublication,
)
from app.services.pilot_configuration_service import read_configuration


def _geometry_matches(configuration):
    geometry = json.loads(configuration.manifest)['promise_zone']
    if geometry is None or configuration.zone_id is None:
        raise ValueError('No se publica una configuración sin geometría')
    matches = db.session.execute(text(
        'SELECT ST_Equals(polygon,ST_SetSRID(ST_GeomFromGeoJSON(:geometry),4326)) '
        'FROM delivery_zones WHERE id=:id'
    ), {'geometry': json.dumps(geometry['geometry']), 'id': configuration.zone_id}).scalar()
    if not matches:
        raise ValueError('La geometría cambió respecto de la versión revisada')


def publish_configuration(configuration_id, *, root_zone_id, operator_id, approval_reference,
                          announced_at=None, effective_at=None, set_as_unassigned_default=False):
    """La referencia registra una aprobación real; el código no certifica su contenido.

    La raíz se selecciona explícitamente, nunca por nombre parecido de ciudad.
    Repetir una publicación antigua devuelve su registro; no la reactiva.
    """
    if db.session.new or db.session.dirty or db.session.deleted:
        raise ValueError('La publicación requiere una sesión sin escrituras pendientes')
    if db.engine.dialect.name != 'postgresql':
        raise ValueError('La publicación requiere PostgreSQL/PostGIS')
    if (not isinstance(approval_reference, str) or not 1 <= len(approval_reference.strip()) <= 500):
        raise ValueError('Se requiere la referencia de aprobación de la zona y sus reglas')
    if type(set_as_unassigned_default) is not bool:
        raise ValueError('La designación de tarifa predeterminada requiere un booleano explícito')
    try:
        actor = db.session.get(User, operator_id) if type(operator_id) is int else None
        if actor is None or actor.role != 'operator' or not actor.is_active:
            raise ValueError('Se requiere un operador activo')
        if set_as_unassigned_default:
            db.session.execute(text('SELECT pg_advisory_xact_lock(770077)'))
        root = DeliveryZone.query.filter_by(id=root_zone_id).with_for_update().first()
        configuration = db.session.get(MarketplaceOperatingVersion, configuration_id)
        if root is None or configuration is None:
            raise ValueError('Zona o configuración inexistente')
        if root.city != configuration.city:
            raise ValueError('La raíz y la configuración deben pertenecer a la misma ciudad explícita')
        read_configuration(configuration_id)
        _geometry_matches(configuration)
        existing = OperatingPublication.query.filter_by(configuration_id=configuration_id).first()
        if existing:
            if (existing.root_zone_id != root_zone_id
                    or existing.set_as_unassigned_default != set_as_unassigned_default
                    or existing.approval_reference != approval_reference.strip()
                    or (effective_at is not None and existing.effective_at != effective_at)
                    or (announced_at is not None and existing.announced_at != announced_at)):
                raise ValueError('La publicación existente tiene otro alcance; crea una nueva versión')
            db.session.commit()
            return existing
        # Un origen importado ya ligado a otra familia no se reutiliza como raíz.
        foreign_family = db.session.query(OperatingPublication).join(
            MarketplaceOperatingVersion, MarketplaceOperatingVersion.id == OperatingPublication.configuration_id
        ).filter(MarketplaceOperatingVersion.zone_id == root_zone_id,
                 OperatingPublication.root_zone_id != root_zone_id).first()
        if foreign_family:
            raise ValueError('Selecciona la raíz original de esta familia de zonas')
        latest = OperatingPublication.query.filter_by(root_zone_id=root_zone_id).order_by(OperatingPublication.id.desc()).first()
        if latest and configuration_id <= latest.configuration_id:
            raise ValueError('Publicar una corrección requiere una versión nueva')
        now = datetime.now(timezone.utc)
        effective_at = now if effective_at is None else effective_at
        if (not isinstance(effective_at, datetime) or effective_at.utcoffset() is None
                or (announced_at is not None and (not isinstance(announced_at, datetime) or announced_at.utcoffset() is None))):
            raise ValueError('Las fechas de vigencia y anuncio requieren zona horaria UTC')
        previous_default = (OperatingPublication.query.filter_by(set_as_unassigned_default=True)
                            .order_by(OperatingPublication.effective_at.desc(), OperatingPublication.id.desc()).first()
                            if set_as_unassigned_default else None)
        if (latest or previous_default) and (announced_at is None or announced_at > now
                                            or effective_at < announced_at + timedelta(days=15)):
            raise ValueError('Los cambios requieren aviso previo de al menos 15 días')
        if latest and effective_at < latest.effective_at:
            raise ValueError('La vigencia no puede anteceder la versión ya programada')
        if previous_default and effective_at < previous_default.effective_at:
            raise ValueError('La vigencia no puede anteceder la tarifa predeterminada programada')
        source_zone = db.session.get(DeliveryZone, configuration.zone_id)
        root.is_active = True
        source_zone.is_active = True
        publication = OperatingPublication(configuration_id=configuration_id, root_zone_id=root_zone_id,
                                           approved_by=actor.id, approved_at=now,
                                           announced_at=announced_at, effective_at=effective_at,
                                           set_as_unassigned_default=set_as_unassigned_default,
                                           approval_reference=approval_reference.strip())
        db.session.add(publication)
        db.session.commit()
        return publication
    except Exception:
        db.session.rollback()
        raise


def published_pricing(zone_id):
    """None solo para zonas heredadas; datos importados sin publicación fallan cerrados."""
    if zone_id is None:
        default = OperatingPublication.query.filter(
            OperatingPublication.set_as_unassigned_default.is_(True),
            OperatingPublication.effective_at <= datetime.now(timezone.utc),
        ).order_by(OperatingPublication.effective_at.desc(), OperatingPublication.id.desc()).first()
        if default is None:
            return None
        families = [(default.root_zone_id,)]
    else:
        families = db.session.query(OperatingPublication.root_zone_id).join(
            MarketplaceOperatingVersion, MarketplaceOperatingVersion.id == OperatingPublication.configuration_id
        ).filter(or_(OperatingPublication.root_zone_id == zone_id, MarketplaceOperatingVersion.zone_id == zone_id)).distinct().all()
    if not families:
        if MarketplaceOperatingVersion.query.filter_by(zone_id=zone_id).first():
            raise ValueError('La configuración está preparada pero no publicada')
        return None
    if len(families) != 1:
        raise ValueError('La zona pertenece a más de una familia de precios')
    root_id = families[0][0]
    latest = OperatingPublication.query.filter(
        OperatingPublication.root_zone_id == root_id,
        OperatingPublication.effective_at <= datetime.now(timezone.utc),
    ).order_by(OperatingPublication.effective_at.desc(), OperatingPublication.id.desc()).first()
    if latest is None:
        raise ValueError('La primera publicación aún no está vigente')
    configuration = db.session.get(MarketplaceOperatingVersion, latest.configuration_id)
    root = db.session.get(DeliveryZone, root_id)
    source = db.session.get(DeliveryZone, configuration.zone_id)
    if root is None or source is None or not root.is_active or not source.is_active:
        raise ValueError('La zona publicada no está activa')
    _geometry_matches(configuration)
    saved = read_configuration(configuration.id)
    return {'zone_id': source.id, 'force_extended': zone_id is None, 'tariffs': saved['tariffs'],
            'minimum_products_cop': configuration.minimum_products_cop,
            'free_delivery_threshold_cop': configuration.free_delivery_threshold_cop,
            'pricing_version': {'configuration_id': configuration.id, 'publication_id': latest.id,
                                'version': configuration.version, 'manifest_sha256': configuration.manifest_sha256,
                                'zone_id': source.id}}


def publication_state(configuration_id):
    publication = OperatingPublication.query.filter_by(configuration_id=configuration_id).first()
    if publication is None:
        return 'staged', False
    now = datetime.now(timezone.utc)
    if publication.effective_at > now:
        return 'scheduled', False
    latest = OperatingPublication.query.filter(
        OperatingPublication.root_zone_id == publication.root_zone_id,
        OperatingPublication.effective_at <= now,
    ).order_by(OperatingPublication.effective_at.desc(), OperatingPublication.id.desc()).first()
    if latest.id != publication.id:
        return 'superseded', False
    configuration = db.session.get(MarketplaceOperatingVersion, configuration_id)
    active = (db.session.get(DeliveryZone, publication.root_zone_id).is_active
              and db.session.get(DeliveryZone, configuration.zone_id).is_active)
    return ('published' if active else 'inactive'), bool(active)
