"""merge de cabezas: d1e2f3a4b5c6 (arena) + acd21a8dc37a (main)

Revision ID: f6a7b8c9d0e1
Revises: d1e2f3a4b5c6, acd21a8dc37a
Create Date: 2026-10-27

Al mergear main en la rama del rediseño, Alembic quedó con dos cabezas:
- d1e2f3a4b5c6: alineación de schema creada sobre la base vieja.
- acd21a8dc37a: cadena actual de main (is_sold_out y anteriores).

Con dos heads, `flask db upgrade` falla ("Multiple head revisions").
Esta revisión vacía las une sin tocar el contenido de ninguna: ambas
migraciones son idempotentes (preflight de NULLs e índices condicionales),
así que el orden entre ramas no afecta el resultado.
"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = 'f6a7b8c9d0e1'
down_revision = ('d1e2f3a4b5c6', 'acd21a8dc37a')
branch_labels = None
depends_on = None


def upgrade():
    pass


def downgrade():
    pass
