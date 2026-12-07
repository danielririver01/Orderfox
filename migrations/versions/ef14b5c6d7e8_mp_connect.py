"""Intentos OAuth, credenciales cifradas e historial Connect, sin activación."""
import sqlalchemy as sa
from alembic import op

revision = 'ef14b5c6d7e8'
down_revision = 'de03a4b5c6d7'
branch_labels = None
depends_on = None
TABLES = ('mp_credentials', 'mp_connections', 'mp_oauth_attempts', 'mp_connection_events')


def upgrade():
    op.create_table('mp_credentials',
        sa.Column('id', sa.String(32), primary_key=True),
        sa.Column('restaurant_id', sa.Integer(), sa.ForeignKey('restaurants.id'), nullable=False),
        sa.Column('seller_id', sa.BigInteger(), nullable=False),
        sa.Column('access_ciphertext', sa.LargeBinary(), nullable=False),
        sa.Column('refresh_ciphertext', sa.LargeBinary(), nullable=False),
        sa.Column('scopes', sa.String(300), nullable=False),
        sa.Column('expires_at', sa.DateTime(timezone=True), nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
        sa.Column('refresh_state', sa.String(20), nullable=False),
        sa.CheckConstraint("refresh_state IN ('ready','processing','uncertain')", name='ck_mp_credential_refresh'))
    op.create_index('ix_mp_credentials_restaurant_id', 'mp_credentials', ['restaurant_id'])
    op.create_table('mp_connections',
        sa.Column('restaurant_id', sa.Integer(), sa.ForeignKey('restaurants.id'), primary_key=True),
        sa.Column('credential_id', sa.String(32), sa.ForeignKey('mp_credentials.id')),
        sa.Column('generation', sa.Integer(), nullable=False),
        sa.Column('status', sa.String(20), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint("status IN ('connected','disconnected') AND generation>=0", name='ck_mp_connection_status'))
    op.create_table('mp_oauth_attempts',
        sa.Column('id', sa.String(32), primary_key=True),
        sa.Column('restaurant_id', sa.Integer(), sa.ForeignKey('restaurants.id'), nullable=False),
        sa.Column('actor_id', sa.Integer(), sa.ForeignKey('users.id'), nullable=False),
        sa.Column('generation', sa.Integer(), nullable=False),
        sa.Column('state_hash', sa.String(64), nullable=False, unique=True),
        sa.Column('ticket_hash', sa.String(64), nullable=False, unique=True),
        sa.Column('state_ciphertext', sa.LargeBinary()),
        sa.Column('verifier_ciphertext', sa.LargeBinary()),
        sa.Column('nonce_hash', sa.String(64)),
        sa.Column('status', sa.String(20), nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
        sa.Column('expires_at', sa.DateTime(timezone=True), nullable=False),
        sa.Column('bound_at', sa.DateTime(timezone=True)),
        sa.Column('consumed_at', sa.DateTime(timezone=True)),
        sa.CheckConstraint("status IN ('pending','processing','connected','denied','failed','uncertain','cancelled','superseded')",
                           name='ck_mp_attempt_status'))
    op.create_index('ix_mp_oauth_attempts_restaurant_id', 'mp_oauth_attempts', ['restaurant_id'])
    op.create_table('mp_connection_events',
        sa.Column('id', sa.Integer(), primary_key=True),
        sa.Column('restaurant_id', sa.Integer(), sa.ForeignKey('restaurants.id'), nullable=False),
        sa.Column('actor_id', sa.Integer(), sa.ForeignKey('users.id'), nullable=False),
        sa.Column('attempt_id', sa.String(32), sa.ForeignKey('mp_oauth_attempts.id')),
        sa.Column('kind', sa.String(30), nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False))
    op.create_index('ix_mp_connection_events_restaurant_id', 'mp_connection_events', ['restaurant_id'])
    if op.get_bind().dialect.name == 'postgresql':
        op.execute('CREATE TRIGGER immutable_mp_connection_events BEFORE UPDATE OR DELETE ON mp_connection_events '
                   'FOR EACH ROW EXECUTE FUNCTION marketplace_operating_immutable()')


def downgrade():
    if any(op.get_bind().execute(sa.text(f'SELECT count(*) FROM {table}')).scalar() for table in TABLES):
        raise RuntimeError('No eliminar credenciales ni auditoría Connect con datos')
    for table in reversed(TABLES):
        op.drop_table(table)
