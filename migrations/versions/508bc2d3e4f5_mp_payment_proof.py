"""Evidencia inmutable de pago → merchant order → preferencia propia."""

import sqlalchemy as sa
from alembic import op

revision = "508bc2d3e4f5"
down_revision = "4f7ab1c2d3e4"
branch_labels = None
depends_on = None
TABLE = "mp_payment_preference_proofs"


def upgrade():
    op.create_table(
        TABLE,
        sa.Column(
            "payment_id", sa.Integer(), sa.ForeignKey("payments.id"), primary_key=True
        ),
        sa.Column(
            "binding_id",
            sa.String(32),
            sa.ForeignKey("mp_payment_bindings.id"),
            nullable=False,
        ),
        sa.Column(
            "attempt_id",
            sa.String(32),
            sa.ForeignKey("mp_preference_attempts.id"),
            nullable=False,
        ),
        sa.Column("provider_preference_id", sa.String(100), nullable=False),
        sa.Column("provider_merchant_order_id", sa.String(80), nullable=False),
        sa.Column("request_sha256", sa.String(64), nullable=False),
        sa.Column("source_sha256", sa.String(64), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )
    if op.get_bind().dialect.name == "postgresql":
        op.execute(
            f"CREATE TRIGGER immutable_{TABLE} BEFORE UPDATE OR DELETE ON {TABLE} "
            "FOR EACH ROW EXECUTE FUNCTION marketplace_operating_immutable()"
        )
        op.execute(
            f"CREATE TRIGGER no_truncate_{TABLE} BEFORE TRUNCATE ON {TABLE} "
            "FOR EACH STATEMENT EXECUTE FUNCTION marketplace_operating_immutable()"
        )
        op.execute("""CREATE FUNCTION mp_payment_proof_matches() RETURNS trigger LANGUAGE plpgsql AS $$
        BEGIN
          IF NOT EXISTS (SELECT 1 FROM payments p
            JOIN mp_payment_bindings b ON b.order_id=p.order_id AND b.credential_id=p.credential_id
              AND b.restaurant_id=p.restaurant_id
            JOIN mp_preference_attempts a ON a.binding_id=b.id
            WHERE p.id=NEW.payment_id AND b.id=NEW.binding_id AND a.id=NEW.attempt_id
              AND p.provider_preference_id=NEW.provider_preference_id
              AND a.request_sha256=NEW.request_sha256) THEN
            RAISE EXCEPTION 'Payment proof does not match frozen checkout' USING ERRCODE='55000';
          END IF;
          RETURN NEW;
        END $$""")
        op.execute(
            f"CREATE TRIGGER match_{TABLE} BEFORE INSERT ON {TABLE} "
            "FOR EACH ROW EXECUTE FUNCTION mp_payment_proof_matches()"
        )


def downgrade():
    if op.get_bind().execute(sa.text(f"SELECT count(*) FROM {TABLE}")).scalar():
        raise RuntimeError("No borrar pruebas de origen con datos")
    op.drop_table(TABLE)
    if op.get_bind().dialect.name == "postgresql":
        op.execute("DROP FUNCTION mp_payment_proof_matches()")
