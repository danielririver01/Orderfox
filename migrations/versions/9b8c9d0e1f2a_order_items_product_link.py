"""Vincula cada ítem del pedido con su producto del catálogo.

Añade `order_items.product_id` (nullable, ON DELETE SET NULL) y rellena los
pedidos históricos cuando el nombre del producto identifica una única fila del
catálogo del mismo comercio. Ese vínculo aporta la imagen del producto en el
historial de pedidos; si no existe (o el producto fue eliminado) la API responde
`image_url: null`.
"""

import sqlalchemy as sa
from alembic import op

revision = '9b8c9d0e1f2a'
down_revision = '8f6a7b8c9d0e'
branch_labels = None
depends_on = None


def upgrade():
    with op.batch_alter_table('order_items') as batch:
        batch.add_column(sa.Column('product_id', sa.Integer(), nullable=True))
        batch.create_foreign_key('fk_order_items_product_id', 'products', ['product_id'], ['id'],
                                 ondelete='SET NULL')
        batch.create_index('ix_order_items_product_id', ['product_id'])

    # Relleno determinista: solo cuando el nombre coincide con un único producto
    # del mismo comercio. Los pedidos sin coincidencia quedan con image_url null.
    op.execute("""
        UPDATE order_items
        SET product_id = (
            SELECT p.id FROM products p
            WHERE p.restaurant_id = order_items.restaurant_id
              AND p.name = order_items.product_name
            LIMIT 1
        )
        WHERE product_id IS NULL
          AND (
            SELECT COUNT(*) FROM products p
            WHERE p.restaurant_id = order_items.restaurant_id
              AND p.name = order_items.product_name
          ) = 1
    """)


def downgrade():
    with op.batch_alter_table('order_items') as batch:
        batch.drop_index('ix_order_items_product_id')
        batch.drop_constraint('fk_order_items_product_id', type_='foreignkey')
        batch.drop_column('product_id')
