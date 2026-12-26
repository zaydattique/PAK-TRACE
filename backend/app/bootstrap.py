import os
import sys
from pathlib import Path

BACKEND = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BACKEND))

from app.config import settings
from app.db import connection
from app.fdw import configure_all_fdw
import psycopg
from psycopg.rows import dict_row
from app.replication import configure_replication
from app.security import hash_password

MIGRATIONS = BACKEND / "migrations"


def apply_migrations(city: str) -> None:
    if not settings.admin_databases.get(city):
        raise RuntimeError(f"DATABASE_ADMIN_URL_{city.upper()} is required for schema migrations")
    with psycopg.connect(settings.admin_databases[city], row_factory=dict_row) as conn:
        conn.execute("""
            create table if not exists schema_migrations (
                version text primary key,
                checksum text not null,
                applied_at timestamptz not null default now()
            )
        """)
        for path in sorted(MIGRATIONS.glob("*.sql")):
            sql = path.read_text(encoding="utf-8")
            import hashlib
            checksum = hashlib.sha256(sql.encode("utf-8")).hexdigest()
            existing = conn.execute(
                "select checksum from schema_migrations where version=%s",
                (path.name,),
            ).fetchone()
            if existing:
                if existing["checksum"] != checksum:
                    raise RuntimeError(f"Applied migration was modified: {path.name}")
                continue
            with conn.transaction():
                for statement in sql.split(";"):
                    if statement.strip():
                        conn.execute(statement)
                conn.execute(
                    "insert into schema_migrations(version, checksum) values (%s, %s)",
                    (path.name, checksum),
                )
        from app.fdw import connection_parts
        from psycopg import sql
        app_user = connection_parts(settings.databases[city])["user"]
        monitor_user = connection_parts(settings.monitor_databases[city])["user"]
        conn.execute(
            sql.SQL("grant select, insert, update on all tables in schema public to {}").format(
                sql.Identifier(app_user)
            )
        )
        conn.execute(
            sql.SQL("grant delete on table concurrency_lab to {}").format(sql.Identifier(app_user))
        )
        conn.execute(
            sql.SQL("grant select on table reference_catalog, distributed_records to {}").format(
                sql.Identifier(monitor_user)
            )
        )
        conn.execute(
            sql.SQL("grant usage on schema public to {}").format(sql.Identifier(monitor_user))
        )
        conn.execute(
            sql.SQL("grant usage, select on all sequences in schema public to {}").format(
                sql.Identifier(app_user)
            )
        )
        conn.execute(
            sql.SQL("revoke update, delete on table audit_events, evidence_custody_events from {}").format(
                sql.Identifier(app_user)
            )
        )
        conn.execute(
            sql.SQL("alter default privileges in schema public grant select, insert, update on tables to {}").format(
                sql.Identifier(app_user)
            )
        )
        conn.execute(
            sql.SQL("alter default privileges in schema public grant usage, select on sequences to {}").format(
                sql.Identifier(app_user)
            )
        )


def ensure_admin() -> None:
    missing_admin_urls = [city for city, url in settings.admin_databases.items() if not url]
    if missing_admin_urls:
        raise SystemExit("Configure DATABASE_ADMIN_URL for: " + ", ".join(missing_admin_urls))
    email = os.getenv("DEFAULT_ADMIN_EMAIL", "admin@paktrace.local").strip().lower()
    password = os.getenv("DEFAULT_ADMIN_PASSWORD", "")
    if len(password) < 14:
        raise SystemExit("Set DEFAULT_ADMIN_PASSWORD to at least 14 characters before bootstrap")
    password_hash = hash_password(password)
    identities = []
    for city in ("lahore", "karachi", "islamabad"):
        apply_migrations(city)
        with connection(city) as conn:
            user = conn.execute(
                """
                insert into app_users(name,email,password_hash,role)
                values(%s,%s,%s,'admin')
                on conflict(email) do update
                set email=excluded.email
                returning id,email
                """,
                ("System Administrator", email, password_hash),
            ).fetchone()
            identities.append((city, user["id"], user["email"]))
        print(f"{city}: migrations ready")
    ids = {row[1] for row in identities}
    if len(ids) != 1:
        raise RuntimeError(
            "Administrator identity differs between city databases. "
            "Stop here and reconcile account IDs before enabling sign-in."
        )
    configure_all_fdw(settings.admin_databases, settings.databases)
    print("postgres_fdw: cross-city foreign schemas and global views configured")
    configure_replication(
        settings.admin_databases,
        settings.databases,
        os.getenv("PAKTRACE_REPLICATION_PASSWORD", ""),
    )
    print("logical replication: Lahore reference catalog published to Karachi and Islamabad")


if __name__ == "__main__":
    ensure_admin()
