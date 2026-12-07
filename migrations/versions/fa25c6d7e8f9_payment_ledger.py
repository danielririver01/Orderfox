"""Libro inmutable y trazable, sin mover dinero ni crear pagos externos."""

import sqlalchemy as sa
from alembic import op

revision = "fa25c6d7e8f9"
down_revision = "ef14b5c6d7e8"
branch_labels = None
depends_on = None
TABLES = ("payments", "payment_events", "ledger_entries")


def upgrade():
    op.create_table(
        "payments",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("order_id", sa.Integer(), sa.ForeignKey("orders.id"), nullable=False),
        sa.Column(
            "restaurant_id",
            sa.Integer(),
            sa.ForeignKey("restaurants.id"),
            nullable=False,
        ),
        sa.Column(
            "credential_id",
            sa.String(32),
            sa.ForeignKey("mp_credentials.id"),
            nullable=False,
        ),
        sa.Column("provider", sa.String(20), nullable=False),
        sa.Column("provider_payment_id", sa.String(80), nullable=False),
        sa.Column("provider_preference_id", sa.String(100)),
        sa.Column("status", sa.String(30), nullable=False),
        sa.Column("currency", sa.String(3), nullable=False),
        sa.Column("amount", sa.Integer(), nullable=False),
        sa.Column("marketplace_fee", sa.Integer(), nullable=False),
        sa.Column("commission_amount", sa.Integer(), nullable=False),
        sa.Column("delivery_amount", sa.Integer(), nullable=False),
        sa.Column("provider_updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("approved_at", sa.DateTime(timezone=True)),
        sa.UniqueConstraint(
            "provider", "provider_payment_id", name="uq_payment_provider_id"
        ),
        sa.CheckConstraint(
            "provider='mercadopago' AND currency='COP' AND amount>0 AND "
            "commission_amount>0 AND delivery_amount>=0 AND "
            "marketplace_fee=commission_amount+delivery_amount AND marketplace_fee<amount",
            name="ck_payment_amounts",
        ),
        sa.CheckConstraint(
            "status IN ('pending','in_process','authorized','approved','rejected',"
            "'cancelled','refunded','charged_back','in_mediation')",
            name="ck_payment_status",
        ),
    )
    op.create_index("ix_payments_order_id", "payments", ["order_id"])
    op.create_index(
        "uq_payment_order_approval",
        "payments",
        ["order_id"],
        unique=True,
        postgresql_where=sa.text("approved_at IS NOT NULL"),
        sqlite_where=sa.text("approved_at IS NOT NULL"),
    )
    op.create_table(
        "payment_events",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("order_id", sa.Integer(), sa.ForeignKey("orders.id"), nullable=False),
        sa.Column(
            "payment_id", sa.Integer(), sa.ForeignKey("payments.id"), nullable=False
        ),
        sa.Column("provider", sa.String(20), nullable=False),
        sa.Column("provider_event_id", sa.String(100), nullable=False),
        sa.Column("payload", sa.JSON(), nullable=False),
        sa.Column("payload_sha256", sa.String(64), nullable=False),
        sa.Column("outcome", sa.String(20), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.UniqueConstraint(
            "provider", "provider_event_id", name="uq_payment_event_provider"
        ),
    )
    op.create_index("ix_payment_events_order_id", "payment_events", ["order_id"])
    op.create_table(
        "ledger_entries",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("order_id", sa.Integer(), sa.ForeignKey("orders.id"), nullable=False),
        sa.Column(
            "payment_id", sa.Integer(), sa.ForeignKey("payments.id"), nullable=False
        ),
        sa.Column(
            "event_id", sa.Integer(), sa.ForeignKey("payment_events.id"), nullable=False
        ),
        sa.Column("actor", sa.String(20), nullable=False),
        sa.Column("actor_id", sa.Integer()),
        sa.Column("kind", sa.String(30), nullable=False),
        sa.Column("amount", sa.Integer(), nullable=False),
        sa.Column(
            "reversal_of", sa.Integer(), sa.ForeignKey("ledger_entries.id"), unique=True
        ),
        sa.Column("note", sa.String(250), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint(
            "actor IN ('merchant','platform','courier') AND amount<>0",
            name="ck_ledger_actor_amount",
        ),
        sa.UniqueConstraint(
            "payment_id", "kind", "reversal_of", name="uq_ledger_payment_kind_reversal"
        ),
    )
    op.create_index("ix_ledger_entries_order_id", "ledger_entries", ["order_id"])
    op.create_index(
        "uq_ledger_original_kind",
        "ledger_entries",
        ["payment_id", "kind"],
        unique=True,
        postgresql_where=sa.text("reversal_of IS NULL"),
        sqlite_where=sa.text("reversal_of IS NULL"),
    )
    if op.get_bind().dialect.name == "postgresql":
        for table in ("payment_events", "ledger_entries"):
            op.execute(
                f"CREATE TRIGGER immutable_{table} BEFORE UPDATE OR DELETE ON {table} "
                "FOR EACH ROW EXECUTE FUNCTION marketplace_operating_immutable()"
            )
            op.execute(
                f"CREATE TRIGGER no_truncate_{table} BEFORE TRUNCATE ON {table} "
                "FOR EACH STATEMENT EXECUTE FUNCTION marketplace_operating_immutable()"
            )
        op.execute("""CREATE FUNCTION marketplace_ledger_validate() RETURNS trigger LANGUAGE plpgsql AS $$
        DECLARE original ledger_entries%ROWTYPE;
        BEGIN
          IF NOT EXISTS (SELECT 1 FROM payment_events e JOIN payments p ON p.id=e.payment_id
                         WHERE e.id=NEW.event_id AND e.payment_id=NEW.payment_id
                         AND e.order_id=NEW.order_id AND p.order_id=NEW.order_id) THEN
            RAISE EXCEPTION 'Ledger source does not match payment and order';
          END IF;
          IF NEW.reversal_of IS NOT NULL THEN
            SELECT * INTO original FROM ledger_entries WHERE id=NEW.reversal_of;
            IF NOT FOUND OR original.reversal_of IS NOT NULL OR original.payment_id<>NEW.payment_id
               OR original.order_id<>NEW.order_id OR original.actor<>NEW.actor
               OR original.actor_id IS DISTINCT FROM NEW.actor_id OR NEW.amount<>-original.amount
               OR NEW.kind<>'refund' THEN
              RAISE EXCEPTION 'Invalid reversal';
            END IF;
          END IF;
          RETURN NEW;
        END $$""")
        op.execute(
            "CREATE TRIGGER validate_ledger_source BEFORE INSERT ON ledger_entries "
            "FOR EACH ROW EXECUTE FUNCTION marketplace_ledger_validate()"
        )


def downgrade():
    if any(
        op.get_bind().execute(sa.text(f"SELECT count(*) FROM {t}")).scalar()
        for t in TABLES
    ):
        raise RuntimeError("No eliminar pagos ni su historial con datos")
    for table in reversed(TABLES):
        op.drop_table(table)
    if op.get_bind().dialect.name == "postgresql":
        op.execute("DROP FUNCTION marketplace_ledger_validate()")
