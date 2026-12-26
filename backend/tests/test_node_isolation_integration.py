import pytest
from uuid import uuid4

pytestmark = pytest.mark.integration

import psycopg
from psycopg.conninfo import conninfo_to_dict, make_conninfo

from app.config import settings
from app.db import connection
from app.main import fdw_query


def test_city_database_outage_returns_partial_global_results_and_recovers():
    suffix = uuid4().hex[:10]
    case_id = str(uuid4())
    case_number = f"PT-OUTAGE-{suffix}"
    admin = conninfo_to_dict(settings.admin_databases["karachi"])
    admin["dbname"] = "postgres"
    admin_url = make_conninfo(**admin)
    try:
        with connection("lahore") as conn:
            conn.execute(
                """
                insert into cases(id,case_number,title,city,category,priority,summary,created_by)
                values(%s,%s,'Outage local autonomy','lahore','General','low','Fictional node outage test',1)
                """,
                (case_id, case_number),
            )
            conn.execute(
                "insert into case_registry(case_id,case_number,owner_city,registered_by) values(%s,%s,'lahore',1)",
                (case_id, case_number),
            )

        with psycopg.connect(admin_url, autocommit=True) as admin_conn:
            admin_conn.execute("alter database paktrace with allow_connections false")
        partial = fdw_query(
            "cases",
            None,
            case_number,
            10,
            {"id": 1, "name": "System Administrator", "role": "admin", "city": "lahore"},
        )
        assert partial["complete"] is False
        assert partial["unavailable_nodes"] == ["karachi"]
        assert any(row["case_number"] == case_number for row in partial["items"])
    finally:
        with psycopg.connect(admin_url, autocommit=True) as admin_conn:
            admin_conn.execute("alter database paktrace with allow_connections true")

    recovered = fdw_query(
        "cases",
        None,
        case_number,
        10,
        {"id": 1, "name": "System Administrator", "role": "admin", "city": "lahore"},
    )
    try:
        assert recovered["complete"] is True
        assert recovered["unavailable_nodes"] == []
        assert {row["source_node"] for row in recovered["items"]} == {"lahore"}
    finally:
        with psycopg.connect(settings.admin_databases["lahore"]) as cleanup_conn:
            cleanup_conn.execute("delete from cases where id=%s", (case_id,))
            cleanup_conn.execute("delete from case_registry where case_id=%s", (case_id,))
