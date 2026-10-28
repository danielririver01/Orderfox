"""crear copilot_memories si falta (fix: base sellada a cadena de verduras nunca aplico b8c9d0e1f2a3)

La base quedó sellada a la cadena de feature/verduras, por lo que la
migración b8c9d0e1f2a3 (add copilot_memories) nunca se aplicó físicamente
a esta base aunque el re-sello la marcó como aplicada. Esto recrea la
tabla de forma idempotente.

Revision ID: 7a1c2d3e4f5b
Revises: 61315b92d566
Create Date: 2026-10-28

"""
from alembic import op

# revision identifiers, used by Alembic.
revision = '7a1c2d3e4f5b'
down_revision = '61315b92d566'
branch_labels = None
depends_on = None

_CREATE_SQL = """
CREATE TABLE IF NOT EXISTS copilot_memories (
    id SERIAL NOT NULL PRIMARY KEY,
    user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    restaurant_id INTEGER NOT NULL REFERENCES restaurants(id) ON DELETE CASCADE,
    content VARCHAR(300) NOT NULL,
    kind VARCHAR(20) NOT NULL,
    source VARCHAR(20) NOT NULL,
    status VARCHAR(20) NOT NULL,
    created_at TIMESTAMP WITH TIME ZONE,
    updated_at TIMESTAMP WITH TIME ZONE
)
"""

_INDEXES = [
    ('ix_copilot_memories_user_id', 'user_id'),
    ('ix_copilot_memories_restaurant_id', 'restaurant_id'),
    ('ix_copilot_memories_status', 'status'),
]


def upgrade():
    op.execute(_CREATE_SQL)
    for name, col in _INDEXES:
        op.execute(
            f'CREATE INDEX IF NOT EXISTS "{name}" ON copilot_memories ("{col}")'
        )


def downgrade():
    op.execute('DROP TABLE IF EXISTS copilot_memories CASCADE')