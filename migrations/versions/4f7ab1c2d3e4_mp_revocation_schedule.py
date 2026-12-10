"""Programación durable de reintentos; no altera intención ni evidencia remota."""

import sqlalchemy as sa
from alembic import op

revision = "4f7ab1c2d3e4"
down_revision = "3e69a0b1c2d3"
branch_labels = None
depends_on = None


def upgrade():
    op.add_column(
        "mp_preference_revocations",
        sa.Column("next_attempt_at", sa.DateTime(timezone=True)),
    )
    op.add_column(
        "mp_preference_revocations",
        sa.Column("retry_count", sa.Integer(), server_default="0", nullable=False),
    )
    with op.batch_alter_table("mp_preference_revocations") as batch:
        batch.create_check_constraint(
            "ck_mp_revocation_retry_count", "retry_count >= 0"
        )
    op.create_index(
        "ix_mp_preference_revocations_next_attempt_at",
        "mp_preference_revocations",
        ["next_attempt_at"],
    )


def downgrade():
    op.drop_index(
        "ix_mp_preference_revocations_next_attempt_at",
        table_name="mp_preference_revocations",
    )
    with op.batch_alter_table("mp_preference_revocations") as batch:
        batch.drop_constraint("ck_mp_revocation_retry_count", type_="check")
        batch.drop_column("retry_count")
        batch.drop_column("next_attempt_at")
