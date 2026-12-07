"""Cola durable de cierre y auditoría inmutable, sin borrar historial de pagos."""

import sqlalchemy as sa
from alembic import op

revision = "3e69a0b1c2d3"
down_revision = "2d58f9a0b1c2"
branch_labels = None
depends_on = None
TABLES = ("mp_preference_revocations", "mp_preference_revocation_events")


def upgrade():
    op.create_table(
        TABLES[0],
        sa.Column(
            "attempt_id",
            sa.String(32),
            sa.ForeignKey("mp_preference_attempts.id"),
            primary_key=True,
        ),
        sa.Column("actor_id", sa.Integer(), sa.ForeignKey("users.id"), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("claim_id", sa.String(32)),
        sa.Column("claimed_at", sa.DateTime(timezone=True)),
    )
    op.create_table(
        TABLES[1],
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column(
            "attempt_id",
            sa.String(32),
            sa.ForeignKey("mp_preference_revocations.attempt_id"),
            nullable=False,
        ),
        sa.Column("provider_preference_id", sa.String(100)),
        sa.Column("outcome", sa.String(20), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint(
            "outcome IN ('confirmed','unavailable','invalid')",
            name="ck_mp_revocation_outcome",
        ),
    )
    op.create_index(
        "ix_mp_preference_revocation_events_attempt_id", TABLES[1], ["attempt_id"]
    )
    if op.get_bind().dialect.name == "postgresql":
        op.execute("""CREATE FUNCTION mp_revocation_intent_immutable() RETURNS trigger LANGUAGE plpgsql AS $$
        BEGIN
          IF TG_OP='DELETE' THEN
            RAISE EXCEPTION 'Revocation intent is immutable' USING ERRCODE='55000';
          END IF;
          IF NEW.attempt_id IS DISTINCT FROM OLD.attempt_id OR NEW.actor_id IS DISTINCT FROM OLD.actor_id
             OR NEW.created_at IS DISTINCT FROM OLD.created_at THEN
            RAISE EXCEPTION 'Revocation intent is immutable' USING ERRCODE='55000';
          END IF;
          RETURN NEW;
        END $$""")
        op.execute(
            "CREATE TRIGGER immutable_mp_revocation_intent BEFORE UPDATE OR DELETE ON mp_preference_revocations "
            "FOR EACH ROW EXECUTE FUNCTION mp_revocation_intent_immutable()"
        )
        op.execute(
            "CREATE TRIGGER immutable_mp_revocation_events BEFORE UPDATE OR DELETE ON mp_preference_revocation_events "
            "FOR EACH ROW EXECUTE FUNCTION marketplace_operating_immutable()"
        )
        for table in TABLES:
            op.execute(
                f"CREATE TRIGGER no_truncate_{table} BEFORE TRUNCATE ON {table} "
                "FOR EACH STATEMENT EXECUTE FUNCTION marketplace_operating_immutable()"
            )


def downgrade():
    if any(
        op.get_bind().execute(sa.text(f"SELECT count(*) FROM {t}")).scalar()
        for t in TABLES
    ):
        raise RuntimeError("No eliminar solicitudes de cierre ni auditoría con datos")
    for table in reversed(TABLES):
        op.drop_table(table)
    if op.get_bind().dialect.name == "postgresql":
        op.execute("DROP FUNCTION mp_revocation_intent_immutable()")
