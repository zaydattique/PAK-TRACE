from psycopg import sql
from psycopg.conninfo import conninfo_to_dict, make_conninfo
from psycopg.rows import dict_row

from .db import CITIES


PUBLICATION = "paktrace_reference_pub"
REPLICATION_ROLE = "paktrace_repl"
REFERENCE_ROWS = (
    ("CASE-OPEN", "Open", "case_status"),
    ("CASE-INVESTIGATING", "Investigating", "case_status"),
    ("CASE-PENDING", "Pending", "case_status"),
    ("CASE-CLOSED", "Closed", "case_status"),
    ("EVIDENCE-DOCUMENT", "Document", "evidence_type"),
    ("EVIDENCE-DIGITAL", "Digital", "evidence_type"),
    ("EVIDENCE-PHYSICAL", "Physical", "evidence_type"),
    ("PERSON-WITNESS", "Witness", "person_relationship"),
    ("PERSON-SUSPECT", "Suspect", "person_relationship"),
    ("PERSON-VICTIM", "Victim", "person_relationship"),
)


def validate_cluster_settings(conn, publisher: bool = False) -> dict[str, str]:
    rows = conn.execute(
        """
        select name, setting
        from pg_settings
        where name in ('wal_level','max_replication_slots','max_wal_senders','max_prepared_transactions')
        """
    ).fetchall()
    values = {row["name"]: row["setting"] for row in rows}
    if values.get("wal_level") != "logical":
        raise RuntimeError("All PAK-TRACE PostgreSQL clusters require wal_level=logical")
    if int(values.get("max_prepared_transactions", "0")) < 1:
        raise RuntimeError("All PAK-TRACE PostgreSQL clusters require max_prepared_transactions greater than zero")
    if publisher and (int(values.get("max_replication_slots", "0")) < 2 or int(values.get("max_wal_senders", "0")) < 2):
        raise RuntimeError("Lahore publisher requires at least two replication slots and WAL senders")
    return values


def configure_replication(admin_urls: dict[str, str], app_urls: dict[str, str], password: str) -> None:
    import psycopg

    if len(password) < 20:
        raise RuntimeError("PAKTRACE_REPLICATION_PASSWORD must contain at least 20 characters")
    source = conninfo_to_dict(app_urls["lahore"])
    conninfo = make_conninfo(
        host=source.get("host", "127.0.0.1"),
        port=source.get("port", "5541"),
        dbname=source.get("dbname", "paktrace"),
        user=REPLICATION_ROLE,
        password=password,
        connect_timeout=4,
        application_name="paktrace_reference_subscriber",
    )

    with psycopg.connect(admin_urls["lahore"], row_factory=dict_row) as publisher:
        validate_cluster_settings(publisher, publisher=True)
        role_id = sql.Identifier(REPLICATION_ROLE)
        publisher.execute(
            sql.SQL(
                "do $body$ begin "
                "if not exists (select 1 from pg_roles where rolname = {}) then "
                "create role {} login replication password {}; "
                "else alter role {} with login replication password {}; "
                "end if; end $body$"
            ).format(
                sql.Literal(REPLICATION_ROLE),
                role_id,
                sql.Literal(password),
                role_id,
                sql.Literal(password),
            )
        )
        publisher.execute("grant select on reference_catalog to paktrace_repl")
        for row in REFERENCE_ROWS:
            publisher.execute(
                """
                insert into reference_catalog(code, label, category)
                values (%s, %s, %s)
                on conflict(code) do update
                set label=excluded.label, category=excluded.category, active=true, updated_at=now()
                """,
                row,
            )
        publication = publisher.execute(
            "select 1 from pg_publication where pubname=%s",
            (PUBLICATION,),
        ).fetchone()
        if not publication:
            publisher.execute(
                sql.SQL("create publication {} for table reference_catalog").format(
                    sql.Identifier(PUBLICATION)
                )
            )
        else:
            published = publisher.execute(
                "select 1 from pg_publication_tables where pubname=%s and schemaname='public' and tablename='reference_catalog'",
                (PUBLICATION,),
            ).fetchone()
            if not published:
                publisher.execute(
                    sql.SQL("alter publication {} add table reference_catalog").format(
                        sql.Identifier(PUBLICATION)
                    )
                )

    for city in ("karachi", "islamabad"):
        with psycopg.connect(admin_urls[city], autocommit=True, row_factory=dict_row) as subscriber:
            validate_cluster_settings(subscriber)
            name = f"paktrace_reference_{city}"
            exists = subscriber.execute(
                "select 1 from pg_subscription where subname=%s",
                (name,),
            ).fetchone()
            if exists:
                subscriber.execute(
                    sql.SQL("alter subscription {} connection {}").format(
                        sql.Identifier(name), sql.Literal(conninfo)
                    )
                )
                subscriber.execute(
                    sql.SQL("alter subscription {} enable").format(sql.Identifier(name))
                )
            else:
                subscriber.execute(
                    sql.SQL(
                        "create subscription {} connection {} publication {} "
                        "with (copy_data = true, create_slot = true, enabled = true)"
                    ).format(
                        sql.Identifier(name),
                        sql.Literal(conninfo),
                        sql.Identifier(PUBLICATION),
                    )
                )
