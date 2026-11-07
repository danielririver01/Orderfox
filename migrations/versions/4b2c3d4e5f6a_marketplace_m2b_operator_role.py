"""marketplace M2b: rol operator en users (VLZ-49, T7)

Check constraint aditivo que admite los roles legacy (owner/cashier/waiter)
y agrega 'operator'. El operador VELZIA lleva restaurant_id NULL.

revision identifiers, used by Alembic.
"""
import sqlalchemy as sa
from alembic import op

revision = '4b2c3d4e5f6a'
down_revision = '3a1b2c3d4e5f'
branch_labels = None
depends_on = None


def upgrade():
    op.create_check_constraint(
        'ck_users_role_valid',
        'users',
        "role IN ('owner', 'cashier', 'waiter', 'operator')",
    )


def downgrade():
    op.drop_constraint('ck_users_role_valid', 'users', type_='check')
