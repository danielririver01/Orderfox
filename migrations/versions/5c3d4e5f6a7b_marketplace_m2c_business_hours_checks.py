"""marketplace M2c: edge cases de business_hours (VLZ-49, T5)

Reglas resueltas:
- weekday entre 0 (lunes) y 6 (domingo).
- opens_at == closes_at significa abierto 24h (caso borde explícito).
- opens_at != closes_at es el horario normal; no se exige opens < closes
  para no romper cerraduras que cruzan medianoche (ej. 20:00-02:00).

revision identifiers, used by Alembic.
"""
from alembic import op

revision = '5c3d4e5f6a7b'
down_revision = '4b2c3d4e5f6a'
branch_labels = None
depends_on = None


def upgrade():
    op.create_check_constraint(
        'ck_business_hours_weekday', 'business_hours', 'weekday BETWEEN 0 AND 6')


def downgrade():
    op.drop_constraint('ck_business_hours_weekday', 'business_hours', type_='check')
