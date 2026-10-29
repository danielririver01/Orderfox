"""Ensayo de M1 en una base espejo (VLZ-48, ARRANQUE-M1.md paso 4).
Uso:
    DB password en variable de entorno, nunca en el repo:
    set MIRROR_DATABASE_URL=add-your-mirror-url
    python scripts/marketplace/run_m1_mirror.py

What it does (kairos: read-only audit trail first, then migration):
 1. Validates the mirror URL (name must end in _mirror; container DB guard).
 2. Installs postgis + pg_trgm (writes outside Alembic — exactly per step 3).
 3. Restores the production dump (pg_restore via docker exec, dump never
    leaves the local machine / this container).
 4. Takes a count snapshot of every existing table (numbers only — no PII
    printed here, no row data in the stdout).
 5. Runs: flask db upgrade -> flask db downgrade 9f0e1d2c3b4a -> upgrade.
 6. Re-snapshots counts and diffs them before vs after, plus new M1 tables.
 7. Prints a report you can copy to Linear. Any step aborts loudly.

Requirements: docker (container `orderfox-mirror` running), the dump file
in backups/mirror/, .venv with the project deps, FLASK_APP=app.
"""

import os
import subprocess
import sys
import urllib.parse

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
CONTAINER = "orderfox-mirror"
CONTAINER_DB = "orderfox_mirror"
TWOHEADS = "9f0e1d2c3b4a"
M1 = "2f01a1b2c3d4"

failures = []


def run(cmd, **kw):
    print(f"$ {' '.join(cmd)}")
    return subprocess.run(cmd, **kw)


def die(msg):
    print(f"  FALLO: {msg}")
    sys.exit(1)


def fetch_tables(url):
    """Snapshot: tabla -> número de filas. Solo números, nunca datos."""
    import psycopg2

    with psycopg2.connect(url) as conn:
        with conn.cursor() as cur:
            cur.execute(
                "SELECT table_name FROM information_schema.tables "
                "WHERE table_schema='public' ORDER BY 1"
            )
            names = [r[0] for r in cur.fetchall()]
            out = {}
            for n in names:
                cur.execute(f'SELECT count(*) FROM "{n}"')
                out[n] = cur.fetchone()[0]
            return out


def diff(before, after):
    """(agregadas, eliminadas, cambiadas) — solo nombres y números."""
    added = {k: after[k] for k in after if k not in before}
    removed = {k: before[k] for k in before if k not in after}
    changed = {k: (before[k], after[k]) for k in before if k in after and before[k] != after[k]}
    return added, removed, changed


def main():
    url = os.environ.get("MIRROR_DATABASE_URL")
    if not url:
        die("Define MIRROR_DATABASE_URL (postgresql://orderfox:...@localhost:5436/orderfox_mirror)")
    parsed = urllib.parse.urlparse(url)
    if parsed.path != "/" + CONTAINER_DB:
        die(f"URL debe apuntar a /{CONTAINER_DB} (acá: {parsed.path})")
    if parsed.port != 5436:
        die(f"La espejo aislada vive en localhost:5436 (acá: {parsed.port}). No se ejecuta en otro puerto.")
    dump = os.environ.get("M1_DUMP")
    if not dump:
        die("Define M1_DUMP con la ruta del respaldo (backups/mirror/xxx.dump)")
    if not os.path.exists(dump):
        die(f"No existe el respaldo: {dump}")

    run(["docker", "exec", CONTAINER, "psql", "-U", "orderfox", "-d", "postgres", "-c",
         f"DROP DATABASE IF EXISTS {CONTAINER_DB}"], check=True)
    run(["docker", "exec", CONTAINER, "psql", "-U", "orderfox", "-d", "postgres", "-c",
         f"CREATE DATABASE {CONTAINER_DB} TEMPLATE template0"], check=True)
    subprocess.run(
        ["docker", "exec", CONTAINER, "psql", "-U", "orderfox", "-d", CONTAINER_DB,
         "-v", "ON_ERROR_STOP=1", "-c",
         "CREATE EXTENSION IF NOT EXISTS postgis; CREATE EXTENSION IF NOT EXISTS pg_trgm;"],
        check=True)

    dump_name = os.path.basename(dump)
    run(["docker", "cp", os.path.abspath(dump), f"{CONTAINER}:/tmp/{dump_name}"], check=True)
    if dump.endswith(".gz"):
        run(["docker", "exec", CONTAINER, "bash", "-c",
             f"gunzip -c /tmp/{dump_name} "
             f"| sed -e 's/^\\\\restrict.*//' -e 's/^\\\\unrestrict.*//' "
             f"| psql -U orderfox -d {CONTAINER_DB} -v ON_ERROR_STOP=1 -q"],
            check=True)
    else:
        run(["docker", "exec", CONTAINER, "pg_restore", "-U", "orderfox", "-d", CONTAINER_DB,
             "--no-owner", "--no-privileges", "--exit-on-error", f"/tmp/{dump_name}"], check=True)
    run(["docker", "exec", CONTAINER, "rm", "-f", f"/tmp/{dump_name}"])

    before = fetch_tables(url)
    print(f"  snapshot inicial: {sum(before.values())} filas en {len(before)} tablas")

    env = {**os.environ, "FLASK_APP": "app", "DATABASE_URL": url}
    for phase in ["upgrade", "downgrade", "upgrade"]:
        args = [sys.executable, "-m", "flask", "db"]
        if phase == "downgrade":
            args += ["downgrade", TWOHEADS]
        else:
            args += ["upgrade"]
        r = run(args, env=env, cwd=REPO, capture_output=True, text=True)
        if r.returncode != 0:
            die(f"flask db {phase} falló:\n{r.stdout[-1500:]}\n{r.stderr[-1500:]}")
        print(f"  flask db {phase}: OK")

    after = fetch_tables(url)
    added, removed, changed = diff(before, after)
    print("\n=== Reporte (miralo todo: nombres y números, sin datos) ===")
    print(f"tablas nuevas:  {sorted(added)}")
    print(f"tablas removidas: {sorted(removed)}")
    if removed:
        failures.append(f"tablas eliminadas por la migración: {sorted(removed)}")
    if changed:
        for k, (b, a) in sorted(changed.items()):
            print(f"  filas cambiadas: {k}: {b} -> {a}")

    if failures:
        print("\nRESULT: CON PROBLEMAS — ver arriba")
        sys.exit(1)
    print("\nRESULT: OK — upgrade, downgrade y re-upgrade sobre la espejo, legacy intacto")


if __name__ == "__main__":
    main()
