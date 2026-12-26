import sys
from pathlib import Path

BACKEND = Path(__file__).resolve().parents[1] / "backend"
sys.path.insert(0, str(BACKEND))

import psycopg
from psycopg import sql
from psycopg.conninfo import conninfo_to_dict
from app.config import settings
from app.db import CITIES


def provision() -> None:
    for city in CITIES:
        admin_url = settings.admin_databases.get(city)
        app_url = settings.databases.get(city)
        monitor_url = settings.monitor_databases.get(city)
        if not admin_url or not app_url or not monitor_url:
            raise SystemExit(f"Configure admin, application and monitoring database URLs for {city}")
        app = conninfo_to_dict(app_url)
        monitor = conninfo_to_dict(monitor_url)
        role = app.get("user")
        password = app.get("password")
        database = app.get("dbname")
        monitor_role = monitor.get("user")
        monitor_password = monitor.get("password")
        if not role or not password or not database:
            raise SystemExit(f"Application URL for {city} must include username, password and database")
        if not monitor_role or not monitor_password or monitor.get("dbname") != database:
            raise SystemExit(f"Monitoring URL for {city} must include a login and target the same database")
        role_id = sql.Identifier(role)
        monitor_role_id = sql.Identifier(monitor_role)
        with psycopg.connect(admin_url) as conn:
            conn.execute(
                sql.SQL(
                    "do $body$ begin "
                    "if not exists (select 1 from pg_roles where rolname = {}) then "
                    "create role {} login password {}; "
                    "else alter role {} with login password {}; "
                    "end if; end $body$"
                ).format(
                    sql.Literal(role),
                    role_id,
                    sql.Literal(password),
                    role_id,
                    sql.Literal(password),
                )
            )
            conn.execute(
                sql.SQL("alter role {} with login nosuperuser nocreatedb nocreaterole noreplication nobypassrls").format(
                    role_id
                )
            )
            conn.execute(
                sql.SQL("grant connect on database {} to {}").format(
                    sql.Identifier(database), role_id
                )
            )
            conn.execute(
                sql.SQL(
                    "do $body$ begin "
                    "if not exists (select 1 from pg_roles where rolname = {}) then "
                    "create role {} login password {}; "
                    "else alter role {} with login password {}; "
                    "end if; end $body$"
                ).format(
                    sql.Literal(monitor_role),
                    monitor_role_id,
                    sql.Literal(monitor_password),
                    monitor_role_id,
                    sql.Literal(monitor_password),
                )
            )
            conn.execute(
                sql.SQL("alter role {} with login nosuperuser nocreatedb nocreaterole noreplication nobypassrls").format(
                    monitor_role_id
                )
            )
            conn.execute(sql.SQL("grant pg_monitor to {}").format(monitor_role_id))
            conn.execute(
                sql.SQL("grant connect on database {} to {}").format(
                    sql.Identifier(database), monitor_role_id
                )
            )
            conn.execute("revoke create on schema public from public")
            conn.execute(
                sql.SQL("grant usage on schema public to {}").format(role_id)
            )
            conn.execute(
                sql.SQL("grant usage on schema public to {}").format(monitor_role_id)
            )
        print(f"{city}: application and monitoring logins provisioned")


if __name__ == "__main__":
    provision()
