"""Explicit administration for a dedicated local/CI PostgreSQL instance."""

from dataclasses import dataclass

import psycopg
from psycopg import sql
from psycopg.conninfo import make_conninfo

from fleet_intelligence.storage.migrate import migrate


@dataclass(frozen=True, repr=False)
class DatabaseAccess:
    admin_telemetry: str
    admin_truth: str
    ingest: str
    intelligence: str
    scorer: str


def provision(
    admin_dsn: str, passwords: dict[str, str], *, runtime_host: str | None = None
) -> DatabaseAccess:
    roles = ("fleet_ingest", "fleet_intelligence", "fleet_scorer")
    if set(passwords) != set(roles) or any(len(p) < 24 for p in passwords.values()):
        raise ValueError("three_distinct_strong_role_credentials_required")
    if len(set(passwords.values())) != 3:
        raise ValueError("distinct_credentials_required")
    with psycopg.connect(admin_dsn, autocommit=True) as conn:
        for role in roles:
            if not conn.execute("SELECT 1 FROM pg_roles WHERE rolname=%s", (role,)).fetchone():
                conn.execute(
                    sql.SQL(
                        "CREATE ROLE {} LOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE "
                        "NOINHERIT NOREPLICATION NOBYPASSRLS PASSWORD {}"
                    ).format(sql.Identifier(role), sql.Literal(passwords[role]))
                )
            else:
                # Never rotate or repurpose existing accounts implicitly.
                raise ValueError("existing_role_requires_explicit_admin_review")
        for database in ("fleet_telemetry", "fleet_truth"):
            conn.execute(
                sql.SQL("CREATE DATABASE {} CONNECTION LIMIT 0").format(sql.Identifier(database))
            )
            conn.execute(
                sql.SQL("REVOKE ALL ON DATABASE {} FROM PUBLIC").format(sql.Identifier(database))
            )
            permitted = roles[:2] if database == "fleet_telemetry" else roles[2:]
            for role in permitted:
                conn.execute(
                    sql.SQL("GRANT CONNECT ON DATABASE {} TO {}").format(
                        sql.Identifier(database), sql.Identifier(role)
                    )
                )
            conn.execute(
                sql.SQL("ALTER DATABASE {} CONNECTION LIMIT -1").format(sql.Identifier(database))
            )
    admin_telemetry = make_conninfo(admin_dsn, dbname="fleet_telemetry")
    admin_truth = make_conninfo(admin_dsn, dbname="fleet_truth")
    migrate(admin_telemetry, "telemetry")
    migrate(admin_truth, "truth")

    def login(role: str, database: str) -> str:
        return make_conninfo(
            admin_dsn,
            dbname=database,
            user=role,
            password=passwords[role],
            **({"host": runtime_host} if runtime_host else {}),
        )

    return DatabaseAccess(
        admin_telemetry,
        admin_truth,
        login("fleet_ingest", "fleet_telemetry"),
        login("fleet_intelligence", "fleet_telemetry"),
        login("fleet_scorer", "fleet_truth"),
    )
