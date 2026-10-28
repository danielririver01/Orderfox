"""limpiar residuos de feature/verduras (inventario POS v2)

Migración QUIRÚRGICA: elimina únicamente los objetos que la rama
feature/verduras dejó en la base (tablas verduras_*, tabla auxiliar
alembic_version_verduras y 3 columnas en businesses). Nada más.

NOTA: el autogenerate detectó diffs adicionales (copilot_memories sin
aplicar, columnas legacy de users/cash_registers). Esos NO se tocan aquí:
pertenecen a otra desalineación entre base y modelos que se debe
revisar por separado.

Revision ID: 61315b92d566
Revises: b8c9d0e1f2a3
Create Date: 2026-10-28 10:25:52.387297

"""
from alembic import op

# revision identifiers, used by Alembic.
revision = '61315b92d566'
down_revision = 'b8c9d0e1f2a3'
branch_labels = None
depends_on = None

# Orden respetando FKs: hijos primero (abonos→clientes, sale_items→sales,
# todo lo que referencia a products antes de products, etc.).
_VERDURAS_TABLES = [
    'verduras_abonos',
    'verduras_sale_items',
    'verduras_sales',
    'verduras_ajustes',
    'verduras_movimientos_caja',
    'verduras_price_history',
    'verduras_merma',
    'verduras_lots',
    'verduras_sale_counters',
    'verduras_cierres',
    'verduras_business_settings',
    'verduras_products',
    'verduras_categories',
    'verduras_clientes',
    'alembic_version_verduras',
]

# Columnas de businesses creadas por la rama verduras (SSO desde Mundos
# y WhatsApp configurable).
_BUSINESSES_COLUMNS = [
    'pos_sso_token',
    'pos_sso_expires_at',
    'whatsapp_phone',
]


def upgrade():
    for table in _VERDURAS_TABLES:
        op.execute(f'DROP TABLE IF EXISTS "{table}" CASCADE')

    op.execute(
        'ALTER TABLE "businesses" '
        + ', '.join(f'DROP COLUMN IF EXISTS "{col}"' for col in _BUSINESSES_COLUMNS)
    )


def downgrade():
    # No se puede restaurar sin la migración original de verduras
    # (eliminada junto con la rama). Los datos de verduras se pierden
    # por diseño: era el objetivo de esta limpieza.
    pass
