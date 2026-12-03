"""Checksummed SQL migrations; admin-only, outside application runtime."""

import hashlib
from importlib.resources import files

import psycopg


def migrate(dsn: str, domain: str) -> None:
    if domain not in {"telemetry", "truth"}:
        raise ValueError("invalid_migration_domain")
    resource = files("fleet_intelligence.storage").joinpath("migrations")
    migrations = sorted(
        (item for item in resource.iterdir() if item.name.endswith(f"_{domain}.sql")),
        key=lambda item: item.name,
    )
    with psycopg.connect(dsn) as conn:
        conn.execute("SELECT pg_advisory_xact_lock(840202)")
        conn.execute("CREATE SCHEMA IF NOT EXISTS migrations")
        conn.execute("REVOKE ALL ON SCHEMA migrations FROM PUBLIC")
        conn.execute("""CREATE TABLE IF NOT EXISTS migrations.versions
                     (name text PRIMARY KEY, checksum text NOT NULL)""")
        for item in migrations:
            statement = item.read_text()
            checksum = hashlib.sha256(statement.encode()).hexdigest()
            row = conn.execute(
                "SELECT checksum FROM migrations.versions WHERE name=%s", (item.name,)
            ).fetchone()
            if row:
                if row[0] != checksum:
                    raise ValueError("migration_checksum_mismatch")
                continue
            conn.execute(statement)
            conn.execute("INSERT INTO migrations.versions VALUES (%s,%s)", (item.name, checksum))
