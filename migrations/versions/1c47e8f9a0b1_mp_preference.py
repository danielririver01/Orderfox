"""Preferencias: claim antes de red y snapshot inmutable del POST."""

import sqlalchemy as sa
from alembic import op

revision = "1c47e8f9a0b1"
down_revision = "0b36d7e8f9a0"
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        "mp_preference_attempts",
        sa.Column("id", sa.String(32), primary_key=True),
        sa.Column("order_id", sa.Integer(), sa.ForeignKey("orders.id"), nullable=False),
        sa.Column(
            "customer_id", sa.Integer(), sa.ForeignKey("customers.id"), nullable=False
        ),
        sa.Column(
            "binding_id",
            sa.String(32),
            sa.ForeignKey("mp_payment_bindings.id"),
            nullable=False,
        ),
        sa.Column("key_hash", sa.String(64), nullable=False),
        sa.Column("request_payload", sa.JSON(), nullable=False),
        sa.Column("request_sha256", sa.String(64), nullable=False),
        sa.Column("status", sa.String(20), nullable=False),
        sa.Column("provider_preference_id", sa.String(100), unique=True),
        sa.Column("checkout_url", sa.String(2048)),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("finished_at", sa.DateTime(timezone=True)),
        sa.UniqueConstraint(
            "customer_id", "key_hash", name="uq_mp_preference_customer_key"
        ),
        sa.CheckConstraint(
            "status IN ('processing','ready','failed','uncertain','blocked')",
            name="ck_mp_preference_status",
        ),
        sa.CheckConstraint(
            "(status='processing' AND finished_at IS NULL) OR "
            "(status<>'processing' AND finished_at IS NOT NULL)",
            name="ck_mp_preference_finished",
        ),
        sa.CheckConstraint(
            "status<>'ready' OR (provider_preference_id IS NOT NULL AND checkout_url IS NOT NULL)",
            name="ck_mp_preference_ready",
        ),
    )
    op.create_index(
        "uq_mp_preference_active_order",
        "mp_preference_attempts",
        ["order_id"],
        unique=True,
        postgresql_where=sa.text(
            "status IN ('processing','ready','uncertain','blocked')"
        ),
        sqlite_where=sa.text("status IN ('processing','ready','uncertain','blocked')"),
    )
    if op.get_bind().dialect.name == "postgresql":
        op.execute("""CREATE FUNCTION mp_preference_preserve_claim() RETURNS trigger LANGUAGE plpgsql AS $$
        BEGIN
          IF ROW(NEW.id,NEW.order_id,NEW.customer_id,NEW.binding_id,NEW.key_hash,NEW.request_sha256,
                 NEW.created_at,NEW.expires_at) IS DISTINCT FROM
             ROW(OLD.id,OLD.order_id,OLD.customer_id,OLD.binding_id,OLD.key_hash,OLD.request_sha256,
                 OLD.created_at,OLD.expires_at) OR NEW.request_payload::jsonb<>OLD.request_payload::jsonb THEN
            RAISE EXCEPTION 'Preference claim is immutable' USING ERRCODE='55000';
          END IF;
          IF OLD.status<>'processing' THEN
            RAISE EXCEPTION 'Preference result requires explicit recovery' USING ERRCODE='55000';
          END IF;
          RETURN NEW;
        END $$""")
        op.execute(
            "CREATE TRIGGER preserve_mp_preference_claim BEFORE UPDATE ON mp_preference_attempts "
            "FOR EACH ROW EXECUTE FUNCTION mp_preference_preserve_claim()"
        )
        op.execute(
            "CREATE TRIGGER no_delete_mp_preference_attempts BEFORE DELETE ON mp_preference_attempts "
            "FOR EACH ROW EXECUTE FUNCTION marketplace_operating_immutable()"
        )
        op.execute(
            "CREATE TRIGGER no_truncate_mp_preference_attempts BEFORE TRUNCATE ON mp_preference_attempts "
            "FOR EACH STATEMENT EXECUTE FUNCTION marketplace_operating_immutable()"
        )


def downgrade():
    if (
        op.get_bind()
        .execute(sa.text("SELECT count(*) FROM mp_preference_attempts"))
        .scalar()
    ):
        raise RuntimeError("No eliminar intentos de preferencia con datos")
    op.drop_table("mp_preference_attempts")
    if op.get_bind().dialect.name == "postgresql":
        op.execute("DROP FUNCTION mp_preference_preserve_claim()")
