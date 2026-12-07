"""Credenciales históricas e intentos OAuth; nunca datos de tarjeta o fondos."""
from app.models import db
from app.models.core import AwareDateTime


class MPCredential(db.Model):
    __tablename__ = 'mp_credentials'
    id = db.Column(db.String(32), primary_key=True)
    restaurant_id = db.Column(db.Integer, db.ForeignKey('restaurants.id'), nullable=False, index=True)
    seller_id = db.Column(db.BigInteger, nullable=False)
    access_ciphertext = db.Column(db.LargeBinary, nullable=False)
    refresh_ciphertext = db.Column(db.LargeBinary, nullable=False)
    scopes = db.Column(db.String(300), nullable=False)
    expires_at = db.Column(AwareDateTime(), nullable=False)
    created_at = db.Column(AwareDateTime(), nullable=False)
    refresh_state = db.Column(db.String(20), nullable=False, default='ready')
    __table_args__ = (db.CheckConstraint("refresh_state IN ('ready','processing','uncertain')",
                                       name='ck_mp_credential_refresh'),)


class MPConnection(db.Model):
    __tablename__ = 'mp_connections'
    restaurant_id = db.Column(db.Integer, db.ForeignKey('restaurants.id'), primary_key=True)
    credential_id = db.Column(db.String(32), db.ForeignKey('mp_credentials.id'))
    generation = db.Column(db.Integer, nullable=False, default=0)
    status = db.Column(db.String(20), nullable=False, default='disconnected')
    updated_at = db.Column(AwareDateTime(), nullable=False)
    __table_args__ = (db.CheckConstraint("status IN ('connected','disconnected') AND generation>=0",
                                       name='ck_mp_connection_status'),)


class MPOAuthAttempt(db.Model):
    __tablename__ = 'mp_oauth_attempts'
    id = db.Column(db.String(32), primary_key=True)
    restaurant_id = db.Column(db.Integer, db.ForeignKey('restaurants.id'), nullable=False, index=True)
    actor_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    generation = db.Column(db.Integer, nullable=False)
    state_hash = db.Column(db.String(64), nullable=False, unique=True)
    ticket_hash = db.Column(db.String(64), nullable=False, unique=True)
    state_ciphertext = db.Column(db.LargeBinary)
    verifier_ciphertext = db.Column(db.LargeBinary)
    nonce_hash = db.Column(db.String(64))
    status = db.Column(db.String(20), nullable=False)
    created_at = db.Column(AwareDateTime(), nullable=False)
    expires_at = db.Column(AwareDateTime(), nullable=False)
    bound_at = db.Column(AwareDateTime())
    consumed_at = db.Column(AwareDateTime())
    __table_args__ = (db.CheckConstraint(
        "status IN ('pending','processing','connected','denied','failed','uncertain','cancelled','superseded')",
        name='ck_mp_attempt_status'),)


class MPConnectionEvent(db.Model):
    __tablename__ = 'mp_connection_events'
    id = db.Column(db.Integer, primary_key=True)
    restaurant_id = db.Column(db.Integer, db.ForeignKey('restaurants.id'), nullable=False, index=True)
    actor_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    attempt_id = db.Column(db.String(32), db.ForeignKey('mp_oauth_attempts.id'))
    kind = db.Column(db.String(30), nullable=False)
    created_at = db.Column(AwareDateTime(), nullable=False)
