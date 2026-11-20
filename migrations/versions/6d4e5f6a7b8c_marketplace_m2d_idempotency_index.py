"""marketplace M2d: índice de idempotencia del canal marketplace (VLZ-49, T4)

Resuelve el conflicto anotado en ARRANQUE-M2: ya existe
`uq_orders_restaurant_idempotency` sobre (restaurant_id, idempotency_key)
para el canal QR. El canal marketplace usa actores distintos (customer_id),
así que su idempotencia Vive en un índice parcial separado y con nombre
distinto — nunca compite con el constraint legacy (regla D6).

revision identifiers, used by Alembic.
"""
import sqlalchemy as sa
from alembic import op

revision = '6d4e5f6a7b8c'
down_revision = '5c3d4e5f6a7b'
branch_labels = None
depends_on = None


def upgrade():
    op.create_index(
        'uq_orders_marketplace_idempotency',
        'orders',
        ['customer_id', 'idempotency_key'],
        unique=True,
        postgresql_where=sa.text("channel = 'marketplace'"),
    )


def downgrade():
    op.drop_index('uq_orders_marketplace_idempotency', table_name='orders')
