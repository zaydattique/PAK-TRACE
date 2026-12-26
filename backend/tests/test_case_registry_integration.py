import pytest
from uuid import uuid4

pytestmark = pytest.mark.integration

import psycopg

from app.config import settings
from app.db import connection
from app.main import verify_fragmentation


def test_case_registry_detects_a_case_fragment_missing_from_its_owner_node():
    case_id = str(uuid4())
    case_number = "PT-REGISTRY-" + uuid4().hex[:12]
    with connection("lahore") as conn:
        conn.execute(
            """
            insert into cases(id,case_number,title,city,category,priority,summary,created_by)
            values(%s,%s,'Registry test','lahore','General','low','Fictional registry test',1)
            """,
            (case_id, case_number),
        )
        conn.execute(
            "insert into case_registry(case_id,case_number,owner_city,registered_by) values(%s,%s,'lahore',1)",
            (case_id, case_number),
        )
    with psycopg.connect(settings.admin_databases["lahore"]) as admin_conn:
        admin_conn.execute("delete from cases where id=%s", (case_id,))
    try:
        result = verify_fragmentation({
            "id": 1,
            "name": "System Administrator",
            "email": "admin@paktrace.local",
            "role": "admin",
            "city": "lahore",
        })
        assert result["checks"]["registry_matches_case_fragments"] is False
        assert case_id in result["missing_from_fragments"]
    finally:
        with psycopg.connect(settings.admin_databases["lahore"]) as admin_conn:
            admin_conn.execute("delete from case_registry where case_id=%s", (case_id,))
