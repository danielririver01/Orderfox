"""Planes locales acotados de preferencias/recuperación; respaldo, sin proveedores."""

import argparse
import json
import os
import subprocess
from datetime import datetime, timezone
from pathlib import Path

from dotenv import dotenv_values
from sqlalchemy import create_engine, inspect, text

from scripts.marketplace.local_pilot import ROOT, checked_url, minimal_app, verify

SOURCE = "ef14b5c6d7e8"
TARGET = "1c47e8f9a0b1"
NEW = {
    "payments",
    "payment_events",
    "ledger_entries",
    "mp_payment_bindings",
    "mp_preference_attempts",
}
BIN = Path("C:/Program Files/PostgreSQL/18/bin")
RECEIPT = ROOT / ".pytest_cache/mp-preferences-local-migration.json"
PLANS = {
    "payment-proof": (
        "4f7ab1c2d3e4", "508bc2d3e4f5", {"mp_payment_preference_proofs"},
        ROOT / ".pytest_cache/mp-payment-proof-local-migration.json", "mp-payment-proof",
    ),
    "revocation-worker": (
        "3e69a0b1c2d3",
        "4f7ab1c2d3e4",
        set(),
        ROOT / ".pytest_cache/mp-revocation-worker-local-migration.json",
        "mp-revocation-worker",
    ),
    "revocation": (
        "2d58f9a0b1c2",
        "3e69a0b1c2d3",
        {"mp_preference_revocations", "mp_preference_revocation_events"},
        ROOT / ".pytest_cache/mp-revocation-local-migration.json",
        "mp-revocation",
    ),
    "preferences": (SOURCE, TARGET, NEW, RECEIPT, "mp-preferences"),
    "recovery": (
        "1c47e8f9a0b1",
        "2d58f9a0b1c2",
        {"mp_preference_recoveries", "mp_preference_recovery_events"},
        ROOT / ".pytest_cache/mp-recovery-local-migration.json",
        "mp-recovery",
    ),
}


def snapshots(connection, tables, *, exclude_retry=False):
    result = {}
    for name in tables:
        if name == "alembic_version":
            continue
        quoted = connection.dialect.identifier_preparer.quote(name)
        value = "to_jsonb(t)"
        if exclude_retry and name == "mp_preference_revocations":
            value = "(to_jsonb(t) - 'next_attempt_at' - 'retry_count')"
        row = connection.execute(
            text(
                f"SELECT count(*),md5(coalesce(string_agg({value}::text, "
                f"'' ORDER BY {value}::text),'')) FROM public.{quoted} t"
            )
        ).one()
        result[name] = {"rows": row[0], "digest": row[1]}
    return result


def run(apply=False, plan="preferences"):
    source_revision, target_revision, new_tables, receipt_path, backup_prefix = PLANS[
        plan
    ]
    schedule = plan == "revocation-worker"
    values = dotenv_values(ROOT / ".env")
    url = checked_url(values.get("DATABASE_URL"))
    engine = create_engine(url, connect_args={"connect_timeout": 5})
    try:
        with engine.connect() as connection:
            revision = verify(connection)
            tables = set(inspect(connection).get_table_names(schema="public"))
            already = revision == target_revision
            if revision not in (source_revision, target_revision):
                from alembic.script import ScriptDirectory

                already = bool(
                    list(
                        ScriptDirectory(str(ROOT / "migrations")).iterate_revisions(
                            revision, target_revision
                        )
                    )
                )
            if already:
                if not new_tables <= tables:
                    raise RuntimeError("Target revision without expected tables")
                if schedule and not {"retry_count", "next_attempt_at"} <= {
                    c["name"]
                    for c in inspect(connection).get_columns(
                        "mp_preference_revocations"
                    )
                }:
                    raise RuntimeError("Target revision without scheduling columns")
                return {"revision": revision, "already_applied": True}
            if revision != source_revision or new_tables & tables:
                raise RuntimeError("Unexpected source schema; do not migrate")
            before = snapshots(connection, sorted(tables), exclude_retry=schedule)
        if not apply:
            return {
                "source": source_revision,
                "target": target_revision,
                "checked_local": True,
                "applied": False,
            }
        timestamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
        backup = (
            ROOT
            / ".pytest_cache"
            / ("before-" + backup_prefix + "-" + timestamp + ".dump")
        )
        backup.parent.mkdir(parents=True, exist_ok=True)
        environment = {
            k: v for k, v in os.environ.items() if not k.upper().startswith("PG")
        }
        if url.password is not None:
            environment["PGPASSWORD"] = url.password
        common = [
            "--host",
            url.host,
            "--port",
            str(url.port or 5432),
            "--username",
            url.username,
            "--dbname",
            url.database,
            "--no-password",
        ]
        subprocess.run(
            [
                str(BIN / "pg_dump.exe"),
                *common,
                "--format=custom",
                "--file",
                str(backup),
            ],
            env=environment,
            stdin=subprocess.DEVNULL,
            capture_output=True,
            check=True,
            timeout=120,
        )
        if backup.stat().st_size < 1024:
            raise RuntimeError("Backup archive unexpectedly small")
        listing = subprocess.run(
            [str(BIN / "pg_restore.exe"), "--list", str(backup)],
            capture_output=True,
            check=True,
            timeout=30,
        )
        if not listing.stdout:
            raise RuntimeError("Backup archive not readable")
        from flask_migrate import upgrade

        from app.models import db

        application = minimal_app(url)
        with application.app_context():
            try:
                # Revalidar el destino justo antes de aplicar, no usar otra URL.
                with db.engine.connect() as connection:
                    if verify(connection) != source_revision:
                        raise RuntimeError("Source revision changed during backup")
                upgrade(directory=str(ROOT / "migrations"), revision=target_revision)
                db.session.remove()
                with db.engine.connect() as connection:
                    if verify(connection) != target_revision:
                        raise RuntimeError("Target revision not reached")
                    after_tables = set(
                        inspect(connection).get_table_names(schema="public")
                    )
                    if after_tables - tables != new_tables or tables - after_tables:
                        raise RuntimeError("Unexpected table changes")
                    if (
                        snapshots(connection, sorted(tables), exclude_retry=schedule)
                        != before
                    ):
                        raise RuntimeError(
                            "Existing data changed; inspect before claiming success"
                        )
                    if schedule:
                        if not {"retry_count", "next_attempt_at"} <= {
                            c["name"]
                            for c in inspect(connection).get_columns(
                                "mp_preference_revocations"
                            )
                        }:
                            raise RuntimeError("Missing scheduling columns")
                        if connection.execute(
                            text(
                                "SELECT count(*) FROM mp_preference_revocations WHERE retry_count<>0 OR next_attempt_at IS NOT NULL"
                            )
                        ).scalar_one():
                            raise RuntimeError("Unexpected retry metadata at migration")
                    counts = {
                        name: connection.execute(
                            text("SELECT count(*) FROM " + name)
                        ).scalar_one()
                        for name in sorted(new_tables)
                    }
                    if any(counts.values()):
                        raise RuntimeError("New tables were not empty")
                result = {
                    "environment": "loopback_orderfox_5432",
                    "source": source_revision,
                    "revision": target_revision,
                    "new_tables_empty": counts,
                    "existing_data_unchanged": True,
                    "provider_requests_started": False,
                    "backup_private": str(backup.relative_to(ROOT)),
                    "backup_bytes": backup.stat().st_size,
                }
                receipt_path.write_text(json.dumps(result, indent=2), encoding="utf-8")
                return result
            finally:
                db.session.remove()
                db.engine.dispose()
    finally:
        engine.dispose()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--apply", action="store_true")
    parser.add_argument("--plan", choices=tuple(PLANS), default="preferences")
    args = parser.parse_args()
    try:
        print(json.dumps(run(args.apply, args.plan)))
    except Exception as error:  # noqa: BLE001 -- CLI falla cerrado sin revelar credenciales del driver.
        # No imprimir URLs, claves, mensajes del driver ni salida del respaldo.
        print("LOCAL_MIGRATION_FAILED " + type(error).__name__)
        raise SystemExit(1) from None
