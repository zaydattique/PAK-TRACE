from psycopg import sql
from psycopg.conninfo import conninfo_to_dict

from .db import CITIES


TABLES = ("cases", "case_people", "evidence", "evidence_custody_events", "case_notes", "audit_events", "distributed_records")


def connection_parts(dsn: str) -> dict[str, str]:
    parts = conninfo_to_dict(dsn)
    required = ("host", "port", "dbname", "user", "password")
    missing = [key for key in required if not parts.get(key)]
    if missing:
        raise ValueError("Database connection URL is missing: " + ", ".join(missing))
    return {key: str(parts[key]) for key in required}


def configure_node_fdw(admin_conn, local_app_user: str, remote_urls: dict[str, str], local_city: str) -> None:
    """Configure read-only foreign schemas and source-attributed global views."""
    admin_conn.execute("create extension if not exists postgres_fdw")
    for remote_city in CITIES:
        if remote_city == local_city:
            continue
        remote = connection_parts(remote_urls[remote_city])
        server = f"paktrace_{remote_city}"
        schema = f"fdw_{remote_city}"
        admin_conn.execute(
            sql.SQL(
                "create server if not exists {} foreign data wrapper postgres_fdw "
                "options (host {}, port {}, dbname {}, connect_timeout '4')"
            ).format(
                sql.Identifier(server),
                sql.Literal(remote["host"]),
                sql.Literal(remote["port"]),
                sql.Literal(remote["dbname"]),
            )
        )
        admin_conn.execute(
            sql.SQL("alter server {} options (set host {}, set port {}, set dbname {}, set connect_timeout '4')").format(
                sql.Identifier(server),
                sql.Literal(remote["host"]),
                sql.Literal(remote["port"]),
                sql.Literal(remote["dbname"]),
            )
        )
        admin_user = admin_conn.execute("select current_user").fetchone()[0]
        for mapping_user in {local_app_user, admin_user}:
            admin_conn.execute(
                sql.SQL("grant usage on foreign server {} to {}").format(
                    sql.Identifier(server), sql.Identifier(mapping_user)
                )
            )
            admin_conn.execute(
                sql.SQL(
                    "create user mapping if not exists for {} server {} options (user {}, password {})"
                ).format(
                    sql.Identifier(mapping_user),
                    sql.Identifier(server),
                    sql.Literal(remote["user"]),
                    sql.Literal(remote["password"]),
                )
            )
            admin_conn.execute(
                sql.SQL(
                    "alter user mapping for {} server {} options (set user {}, set password {})"
                ).format(
                    sql.Identifier(mapping_user),
                    sql.Identifier(server),
                    sql.Literal(remote["user"]),
                    sql.Literal(remote["password"]),
                )
            )
        admin_conn.execute(sql.SQL("drop schema if exists {} cascade").format(sql.Identifier(schema)))
        admin_conn.execute(
            sql.SQL("create schema {} authorization {}").format(
                sql.Identifier(schema), sql.Identifier(local_app_user)
            )
        )
        table_list = sql.SQL(", ").join(sql.Identifier(name) for name in TABLES)
        admin_conn.execute(
            sql.SQL("import foreign schema public limit to ({}) from server {} into {}").format(
                table_list, sql.Identifier(server), sql.Identifier(schema)
            )
        )
        admin_conn.execute(
            sql.SQL("grant usage on schema {} to {}").format(
                sql.Identifier(schema), sql.Identifier(local_app_user)
            )
        )
        admin_conn.execute(
            sql.SQL("grant select on all tables in schema {} to {}").format(
                sql.Identifier(schema), sql.Identifier(local_app_user)
            )
        )

    sources = [(city, "public" if city == local_city else f"fdw_{city}") for city in CITIES]
    case_selects = [
        f"select '{city}'::text as source_node, id, case_number, title, status, priority, category, created_at from {schema}.cases"
        for city, schema in sources
    ]
    people_selects = [
        f"select '{city}'::text as source_node, p.id, p.case_id, p.full_name, p.relationship, p.phone, p.details, p.created_at, c.case_number, c.title as case_title from {schema}.case_people p join {schema}.cases c on c.id=p.case_id"
        for city, schema in sources
    ]
    evidence_selects = [
        f"select '{city}'::text as source_node, e.id, e.case_id, e.title, e.evidence_type, e.reference_code, e.description, e.created_at, c.case_number, c.title as case_title, latest.to_handler as current_handler from {schema}.evidence e join {schema}.cases c on c.id=e.case_id left join lateral (select to_handler from {schema}.evidence_custody_events where evidence_id=e.id order by created_at desc, id desc limit 1) latest on true"
        for city, schema in sources
    ]
    for view, selects in (
        ("distributed_global_cases", case_selects),
        ("distributed_global_people", people_selects),
        ("distributed_global_evidence", evidence_selects),
    ):
        admin_conn.execute(
            sql.SQL("create or replace view {} as ").format(sql.Identifier(view))
            + sql.SQL(" union all ").join(sql.SQL(select) for select in selects)
        )


def configure_all_fdw(admin_urls: dict[str, str], app_urls: dict[str, str]) -> None:
    import psycopg

    app_users = {city: connection_parts(app_urls[city])["user"] for city in CITIES}
    for local_city in CITIES:
        with psycopg.connect(admin_urls[local_city]) as conn:
            configure_node_fdw(conn, app_users[local_city], app_urls, local_city)
            conn.execute(
                sql.SQL("grant select on distributed_global_cases, distributed_global_people, distributed_global_evidence to {}").format(
                    sql.Identifier(app_users[local_city])
                )
            )
