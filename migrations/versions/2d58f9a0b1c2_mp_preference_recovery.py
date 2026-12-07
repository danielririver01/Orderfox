"""Recuperación append-only de preferencias, sin repetir POST ni editar claims."""

import sqlalchemy as sa
from alembic import op

revision = "2d58f9a0b1c2"
down_revision = "1c47e8f9a0b1"
branch_labels = None
depends_on = None
TABLES = ("mp_preference_recoveries", "mp_preference_recovery_events")


def upgrade():
    op.create_table(
        "mp_preference_recoveries",
        sa.Column(
            "attempt_id",
            sa.String(32),
            sa.ForeignKey("mp_preference_attempts.id"),
            primary_key=True,
        ),
        sa.Column(
            "provider_preference_id", sa.String(100), nullable=False, unique=True
        ),
        sa.Column("checkout_url", sa.String(2048), nullable=False),
        sa.Column("expired", sa.Boolean(), nullable=False),
        sa.Column("request_sha256", sa.String(64), nullable=False),
        sa.Column("actor_id", sa.Integer(), sa.ForeignKey("users.id"), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_table(
        "mp_preference_recovery_events",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column(
            "attempt_id",
            sa.String(32),
            sa.ForeignKey("mp_preference_attempts.id"),
            nullable=False,
        ),
        sa.Column("actor_id", sa.Integer(), sa.ForeignKey("users.id"), nullable=False),
        sa.Column("outcome", sa.String(30), nullable=False),
        sa.Column("candidate_ids", sa.JSON(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint(
            "outcome IN ('found','not_found','ambiguous','incomplete','invalid','unavailable',"
            "'already_resolved','not_required')",
            name="ck_mp_recovery_outcome",
        ),
    )
    op.create_index(
        "ix_mp_preference_recovery_events_attempt_id",
        "mp_preference_recovery_events",
        ["attempt_id"],
    )
    if op.get_bind().dialect.name == "postgresql":
        for table in TABLES:
            op.execute(
                f"CREATE TRIGGER immutable_{table} BEFORE UPDATE OR DELETE ON {table} "
                "FOR EACH ROW EXECUTE FUNCTION marketplace_operating_immutable()"
            )
            op.execute(
                f"CREATE TRIGGER no_truncate_{table} BEFORE TRUNCATE ON {table} "
                "FOR EACH STATEMENT EXECUTE FUNCTION marketplace_operating_immutable()"
            )
        op.execute("""CREATE FUNCTION mp_recovery_snapshot_match() RETURNS trigger LANGUAGE plpgsql AS $$
        BEGIN
          IF NOT EXISTS (SELECT 1 FROM mp_preference_attempts a
                         WHERE a.id=NEW.attempt_id AND a.request_sha256=NEW.request_sha256) THEN
            RAISE EXCEPTION 'Recovery does not match original request' USING ERRCODE='55000';
          END IF;
          RETURN NEW;
        END $$""")
        op.execute(
            "CREATE TRIGGER match_mp_recovery_snapshot BEFORE INSERT ON mp_preference_recoveries "
            "FOR EACH ROW EXECUTE FUNCTION mp_recovery_snapshot_match()"
        )


def downgrade():
    if any(
        op.get_bind().execute(sa.text(f"SELECT count(*) FROM {t}")).scalar()
        for t in TABLES
    ):
        raise RuntimeError("No eliminar recuperación ni auditoría con datos")
    for table in reversed(TABLES):
        op.drop_table(table)
    if op.get_bind().dialect.name == "postgresql":
        op.execute("DROP FUNCTION mp_recovery_snapshot_match()")
