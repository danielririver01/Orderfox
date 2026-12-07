"""Vínculo persistido de notificaciones; no crea preferencias ni cobros."""

import sqlalchemy as sa
from alembic import op

revision = "0b36d7e8f9a0"
down_revision = "fa25c6d7e8f9"
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        "mp_payment_bindings",
        sa.Column("id", sa.String(32), primary_key=True),
        sa.Column("order_id", sa.Integer(), sa.ForeignKey("orders.id"), nullable=False),
        sa.Column(
            "restaurant_id",
            sa.Integer(),
            sa.ForeignKey("restaurants.id"),
            nullable=False,
        ),
        sa.Column(
            "customer_id", sa.Integer(), sa.ForeignKey("customers.id"), nullable=False
        ),
        sa.Column(
            "credential_id",
            sa.String(32),
            sa.ForeignKey("mp_credentials.id"),
            nullable=False,
        ),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.UniqueConstraint(
            "order_id", "credential_id", name="uq_mp_binding_order_credential"
        ),
    )
    if op.get_bind().dialect.name == "postgresql":
        op.execute(
            "CREATE TRIGGER immutable_mp_payment_bindings BEFORE UPDATE OR DELETE ON mp_payment_bindings "
            "FOR EACH ROW EXECUTE FUNCTION marketplace_operating_immutable()"
        )
        op.execute(
            "CREATE TRIGGER no_truncate_mp_payment_bindings BEFORE TRUNCATE ON mp_payment_bindings "
            "FOR EACH STATEMENT EXECUTE FUNCTION marketplace_operating_immutable()"
        )


def downgrade():
    if (
        op.get_bind()
        .execute(sa.text("SELECT count(*) FROM mp_payment_bindings"))
        .scalar()
    ):
        raise RuntimeError("No eliminar vínculos de checkout con datos")
    op.drop_table("mp_payment_bindings")
