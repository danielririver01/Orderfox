"""VLZ-77: versiones operativas inmutables, todavía sin publicación automática."""
from app.models import db
from app.models.core import AwareDateTime


class MarketplaceOperatingVersion(db.Model):
    __tablename__ = 'marketplace_operating_versions'
    id = db.Column(db.Integer, primary_key=True)
    city = db.Column(db.String(120), nullable=False)
    version = db.Column(db.String(80), nullable=False)
    manifest_sha256 = db.Column(db.String(64), nullable=False)
    manifest = db.Column(db.Text, nullable=False)
    zone_id = db.Column(db.Integer, db.ForeignKey('delivery_zones.id'), nullable=True)
    supermarket_category_id = db.Column(db.Integer, db.ForeignKey('marketplace_categories.id'), nullable=False)
    free_delivery_threshold_cop = db.Column(db.Integer, nullable=False)
    minimum_products_cop = db.Column(db.Integer, nullable=False)
    incentive_percent_of_commission = db.Column(db.Integer, nullable=False)
    staged_by = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    staged_at = db.Column(AwareDateTime(), nullable=False)
    __table_args__ = (
        db.UniqueConstraint('city', 'version', name='uq_operating_city_version'),
        db.CheckConstraint('free_delivery_threshold_cop > 0 AND minimum_products_cop > 0',
                           name='ck_operating_positive_amounts'),
        db.CheckConstraint('incentive_percent_of_commission BETWEEN 0 AND 100', name='ck_operating_incentive'),
    )


class DeliveryTariffRule(db.Model):
    __tablename__ = 'delivery_tariff_rules'
    id = db.Column(db.Integer, primary_key=True)
    configuration_id = db.Column(db.Integer, db.ForeignKey('marketplace_operating_versions.id'), nullable=False)
    coverage = db.Column(db.String(20), nullable=False)
    base_cop = db.Column(db.Integer, nullable=False)
    included_meters = db.Column(db.Integer, nullable=False)
    per_started_km_cop = db.Column(db.Integer, nullable=False)
    __table_args__ = (
        db.UniqueConstraint('configuration_id', 'coverage', name='uq_delivery_tariff_coverage'),
        db.CheckConstraint("coverage IN ('promise','extended')", name='ck_delivery_tariff_coverage'),
        db.CheckConstraint('base_cop >= 0 AND included_meters > 0 AND per_started_km_cop >= 0',
                           name='ck_delivery_tariff_amounts'),
    )


class CommissionRule(db.Model):
    __tablename__ = 'commission_rules'
    id = db.Column(db.Integer, primary_key=True)
    configuration_id = db.Column(db.Integer, db.ForeignKey('marketplace_operating_versions.id'), nullable=False)
    scope = db.Column(db.String(30), nullable=False)
    scope_id = db.Column(db.Integer, nullable=True)
    percent = db.Column(db.Numeric(5, 2), nullable=False)
    min_fee = db.Column(db.Integer, nullable=True)
    version = db.Column(db.Integer, nullable=False)
    # NULL mientras es preparación: cargar datos no los pone en vigencia.
    valid_from = db.Column(AwareDateTime(), nullable=True)
    valid_to = db.Column(AwareDateTime(), nullable=True)
    __table_args__ = (
        db.CheckConstraint("(scope = 'global' AND scope_id IS NULL) OR "
                           "(scope IN ('marketplace_category','restaurant') AND scope_id IS NOT NULL AND scope_id > 0)",
                           name='ck_commission_scope'),
        db.CheckConstraint('percent BETWEEN 0 AND 100 AND (min_fee IS NULL OR min_fee >= 0) AND version > 0',
                           name='ck_commission_amounts'),
        db.CheckConstraint('valid_to IS NULL OR (valid_from IS NOT NULL AND valid_to > valid_from)',
                           name='ck_commission_dates'),
        db.Index('uq_commission_configuration_scope', 'configuration_id', 'scope',
                 db.func.coalesce(scope_id, 0), unique=True),
    )


class OperatingPublication(db.Model):
    __tablename__ = 'operating_publications'
    id = db.Column(db.Integer, primary_key=True)
    configuration_id = db.Column(db.Integer, db.ForeignKey('marketplace_operating_versions.id'), nullable=False, unique=True)
    root_zone_id = db.Column(db.Integer, db.ForeignKey('delivery_zones.id'), nullable=False, index=True)
    approved_by = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    approved_at = db.Column(AwareDateTime(), nullable=False)
    announced_at = db.Column(AwareDateTime(), nullable=True)
    effective_at = db.Column(AwareDateTime(), nullable=False)
    set_as_unassigned_default = db.Column(db.Boolean, nullable=False, server_default=db.false())
    approval_reference = db.Column(db.String(500), nullable=False)
    __table_args__ = (
        db.CheckConstraint('length(trim(approval_reference)) > 0', name='ck_operating_publication_reference'),
        db.CheckConstraint('announced_at IS NULL OR effective_at >= announced_at', name='ck_operating_publication_dates'),
    )
