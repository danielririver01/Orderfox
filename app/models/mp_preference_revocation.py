"""Intención de cierre persistida y evidencia remota append-only."""

from app.models import db
from app.models.core import AwareDateTime


class MPPreferenceRevocation(db.Model):
    __tablename__ = "mp_preference_revocations"
    attempt_id = db.Column(
        db.String(32), db.ForeignKey("mp_preference_attempts.id"), primary_key=True
    )
    actor_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)
    created_at = db.Column(AwareDateTime(), nullable=False)
    claim_id = db.Column(db.String(32))
    claimed_at = db.Column(AwareDateTime())


class MPPreferenceRevocationEvent(db.Model):
    __tablename__ = "mp_preference_revocation_events"
    id = db.Column(db.Integer, primary_key=True)
    attempt_id = db.Column(
        db.String(32),
        db.ForeignKey("mp_preference_revocations.attempt_id"),
        nullable=False,
        index=True,
    )
    provider_preference_id = db.Column(db.String(100))
    outcome = db.Column(db.String(20), nullable=False)
    created_at = db.Column(AwareDateTime(), nullable=False)
    __table_args__ = (
        db.CheckConstraint(
            "outcome IN ('confirmed','unavailable','invalid')",
            name="ck_mp_revocation_outcome",
        ),
    )
