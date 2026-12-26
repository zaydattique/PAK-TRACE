import pytest
from fastapi import HTTPException

pytestmark = pytest.mark.integration

from app.main import DistributedWrite, recover_prepared, two_phase_commit
from app.db import connection
from app.config import settings
import psycopg
from psycopg import sql
from psycopg.types.json import Jsonb
from uuid import uuid4


ADMIN = {
    "id": 1,
    "name": "System Administrator",
    "email": "admin@paktrace.local",
    "role": "admin",
    "city": "lahore",
}


def test_prepare_failure_rolls_back_already_prepared_participants():
    gid = None
    with psycopg.connect(settings.admin_databases["karachi"]) as admin:
        admin.execute(
            """
            create or replace function public.ci_reject_2pc_insert()
            returns trigger language plpgsql as $$
            begin
                raise exception 'intentional CI participant prepare failure';
            end
            $$
            """
        )
        admin.execute(
            "create trigger ci_reject_2pc before insert on distributed_records for each row execute function ci_reject_2pc_insert()"
        )
    try:
        with pytest.raises(HTTPException) as raised:
            two_phase_commit(
                DistributedWrite(
                    label="Fictional rollback test",
                    value="This write must not survive",
                    participants=["lahore", "karachi"],
                ),
                ADMIN,
            )
        gid = raised.value.detail["gid"]
        for city in ("lahore", "karachi"):
            with connection(city) as conn:
                journal = conn.execute(
                    "select decision,state from distributed_transactions where gid=%s",
                    (gid,),
                ).fetchone()
                record = conn.execute(
                    "select gid from distributed_records where gid=%s",
                    (gid,),
                ).fetchone()
            assert journal["decision"] == "rollback"
            assert journal["state"] == "rolled_back"
            assert record is None
    finally:
        with psycopg.connect(settings.admin_databases["karachi"]) as admin:
            admin.execute("drop trigger if exists ci_reject_2pc on distributed_records")
            admin.execute("drop function if exists public.ci_reject_2pc_insert()")
        if gid:
            for city in ("lahore", "karachi"):
                with psycopg.connect(settings.admin_databases[city]) as admin:
                    admin.execute("delete from distributed_records where gid=%s", (gid,))
                    admin.execute("delete from distributed_transactions where gid=%s", (gid,))


def test_recovery_rolls_back_prepared_participants_when_no_decision_was_written():
    gid = "pt_" + uuid4().hex
    participants = ["lahore", "karachi"]
    try:
        for city in participants:
            with connection(city) as conn:
                conn.execute(
                    """
                    insert into distributed_transactions
                        (gid,coordinator,participants,decision,state,created_by)
                    values(%s,'lahore',%s,'preparing','preparing',1)
                    """,
                    (gid, Jsonb(participants)),
                )
            with psycopg.connect(settings.databases[city], autocommit=True) as conn:
                conn.execute("begin")
                conn.execute(
                    "insert into distributed_records(gid,label,value,coordinator,created_by) values(%s,'Recovery rollback test','fictional','lahore',1)",
                    (gid,),
                )
                conn.execute(sql.SQL("prepare transaction {}").format(sql.Literal(f"{gid}_{city}")))
        result = recover_prepared("lahore", gid, "rollback", ADMIN)
        assert result["state"] == "rolled_back"
        assert result["unresolved"] == []
        for city in participants:
            with connection(city) as conn:
                assert conn.execute(
                    "select gid from distributed_records where gid=%s",
                    (gid,),
                ).fetchone() is None
    finally:
        for city in participants:
            with psycopg.connect(settings.admin_databases[city]) as admin:
                admin.execute("delete from distributed_records where gid=%s", (gid,))
                admin.execute("delete from distributed_transactions where gid=%s", (gid,))

def test_participant_journal_recovers_commit_after_original_coordinator_outage():
    from psycopg.conninfo import conninfo_to_dict, make_conninfo

    gid = "pt_" + uuid4().hex
    participants = ["lahore", "karachi"]
    admin = conninfo_to_dict(settings.admin_databases["lahore"])
    admin["dbname"] = "postgres"
    publisher_admin_url = make_conninfo(**admin)
    try:
        for city in participants:
            with connection(city) as conn:
                conn.execute(
                    """
                    insert into distributed_transactions
                        (gid,coordinator,participants,decision,state,created_by)
                    values(%s,'lahore',%s,'commit','in_doubt',1)
                    """,
                    (gid, Jsonb(participants)),
                )
            with psycopg.connect(settings.databases[city], autocommit=True) as conn:
                conn.execute("begin")
                conn.execute(
                    "insert into distributed_records(gid,label,value,coordinator,created_by) values(%s,'Coordinator outage recovery','fictional','lahore',1)",
                    (gid,),
                )
                conn.execute(sql.SQL("prepare transaction {}").format(sql.Literal(f"{gid}_{city}")))

        with psycopg.connect(publisher_admin_url, autocommit=True) as admin_conn:
            admin_conn.execute("alter database paktrace with allow_connections false")
        first = recover_prepared("karachi", gid, "commit", ADMIN)
        assert first["state"] == "in_doubt"
        assert "lahore" in first["unresolved"]
    finally:
        with psycopg.connect(publisher_admin_url, autocommit=True) as admin_conn:
            admin_conn.execute("alter database paktrace with allow_connections true")

    try:
        recovered = recover_prepared("karachi", gid, "commit", ADMIN)
        assert recovered["state"] == "committed"
        assert recovered["unresolved"] == []
    finally:
        for city in participants:
            with psycopg.connect(settings.admin_databases[city]) as admin_conn:
                admin_conn.execute("delete from distributed_records where gid=%s", (gid,))
                admin_conn.execute("delete from distributed_transactions where gid=%s", (gid,))
