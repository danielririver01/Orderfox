"""Resoluciones y consultas inmutables; nunca reescriben el POST original."""

from app.models import db
from app.models.core import AwareDateTime


class MPPreferenceRecovery(db.Model):
    __tablename__ = "mp_preference_recoveries"
    attempt_id = db.Column(
        db.String(32), db.ForeignKey("mp_preference_attempts.id"), primary_key=True
    )
    provider_preference_id = db.Column(db.String(100), nullable=False, unique=True)
    checkout_url = db.Column(db.String(2048), nullable=False)
    expired = db.Column(db.Boolean, nullable=False, default=False)
    request_sha256 = db.Column(db.String(64), nullable=False)
    actor_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)
    created_at = db.Column(AwareDateTime(), nullable=False)


class MPPreferenceRecoveryEvent(db.Model):
    __tablename__ = "mp_preference_recovery_events"
    id = db.Column(db.Integer, primary_key=True)
    attempt_id = db.Column(
        db.String(32),
        db.ForeignKey("mp_preference_attempts.id"),
        nullable=False,
        index=True,
    )
    actor_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)
    outcome = db.Column(db.String(30), nullable=False)
    candidate_ids = db.Column(db.JSON, nullable=False)
    created_at = db.Column(AwareDateTime(), nullable=False)
    __table_args__ = (
        db.CheckConstraint(
            "outcome IN ('found','not_found','ambiguous','incomplete','invalid','unavailable','already_resolved','not_required')",
            name="ck_mp_recovery_outcome",
        ),
    )
