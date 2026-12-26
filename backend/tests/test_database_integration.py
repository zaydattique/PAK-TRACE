import pytest
import time
from uuid import uuid4

pytestmark = pytest.mark.integration

import psycopg
from psycopg import sql
from psycopg.types.json import Jsonb

from app.config import settings
from app.db import CITIES, connection
from app.main import (
    AssignmentCreate,
    DistributedWrite,
    UserCreate,
    assign_case,
    concurrency_demo,
    create_user,
    fdw_query,
    prepared_transactions,
    replication_state,
    recover_prepared,
    two_phase_commit,
    update_assignment_status,
    verify_fragmentation,
    verify_replication,
)
from app.security import hash_password


def admin_db(city):
    return psycopg.connect(settings.admin_databases[city])


ADMIN = {
    "id": 1,
    "name": "System Administrator",
    "email": "admin@paktrace.local",
    "role": "admin",
    "city": "lahore",
}


def test_bootstrapped_fdw_views_return_rows_from_all_city_databases():
    suffix = uuid4().hex[:10]
    case_ids = {}
    try:
        for city in CITIES:
            case_id = str(uuid4())
            case_ids[city] = case_id
            with connection(city) as conn:
                conn.execute(
                    """
                    insert into cases(id,case_number,title,city,category,priority,summary,created_by)
                    values(%s,%s,%s,%s,'General','low','Fictional integration record',1)
                    """,
                    (case_id, f"PT-CI-{suffix}-{city}", f"FDW {city}", city),
                )
                conn.execute(
                    "insert into case_registry(case_id,case_number,owner_city,registered_by) values(%s,%s,%s,1)",
                    (case_id, f"PT-CI-{suffix}-{city}", city),
                )
        result = fdw_query("cases", None, f"PT-CI-{suffix}", 20, ADMIN)
        assert result["complete"] is True
        assert {row["source_node"] for row in result["items"]} == set(CITIES)
        verification = verify_fragmentation(ADMIN)
        assert verification["checks"]["registry_matches_case_fragments"] is True
        assert verification["checks"]["fragments_are_disjoint"] is True
        assert verification["checks"]["derived_records_have_local_parent"] is True
    finally:
        for city, case_id in case_ids.items():
            with admin_db(city) as conn:
                conn.execute("delete from cases where id=%s", (case_id,))
                conn.execute("delete from case_registry where case_id=%s", (case_id,))


def test_reference_catalog_logical_replication_matches_all_subscribers():
    deadline = time.time() + 20
    result = None
    while time.time() < deadline:
        result = verify_replication(ADMIN)
        if result["synchronized"]:
            break
        time.sleep(0.5)
    assert result is not None
    assert result["complete"] is True
    assert result["synchronized"] is True
    assert result["comparisons"]["karachi"]["publisher_rows"] > 0
    assert result["comparisons"]["islamabad"]["publisher_rows"] > 0


def test_two_phase_commit_writes_and_journals_on_each_participant():
    result = two_phase_commit(
        DistributedWrite(
            label="Fictional CI commit",
            value="Temporary integration-only value",
            participants=["lahore", "karachi", "islamabad"],
        ),
        ADMIN,
    )
    gid = result["gid"]
    try:
        assert result["state"] == "committed"
        for city in CITIES:
            with connection(city) as conn:
                record = conn.execute(
                    "select gid from distributed_records where gid=%s",
                    (gid,),
                ).fetchone()
                journal = conn.execute(
                    "select decision,state from distributed_transactions where gid=%s",
                    (gid,),
                ).fetchone()
            assert record is not None
            assert journal["decision"] == "commit"
            assert journal["state"] == "committed"
    finally:
        for city in CITIES:
            with admin_db(city) as conn:
                conn.execute("delete from distributed_records where gid=%s", (gid,))
                conn.execute("delete from distributed_transactions where gid=%s", (gid,))


def test_recovery_commits_prepared_participants_using_replicated_journal():
    gid = "pt_" + uuid4().hex
    participants = ["lahore", "karachi"]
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
                    "insert into distributed_records(gid,label,value,coordinator,created_by) values(%s,'Recovery test','fictional','lahore',1)",
                    (gid,),
                )
                conn.execute(
                    sql.SQL("prepare transaction {}").format(sql.Literal(f"{gid}_{city}"))
                )
        result = recover_prepared("lahore", gid, "commit", ADMIN)
        assert result["state"] == "committed"
        assert result["unresolved"] == []
        for city in participants:
            with connection(city) as conn:
                assert conn.execute(
                    "select gid from distributed_records where gid=%s",
                    (gid,),
                ).fetchone()
    finally:
        for city in participants:
            with admin_db(city) as conn:
                conn.execute("delete from distributed_records where gid=%s", (gid,))
                conn.execute("delete from distributed_transactions where gid=%s", (gid,))


def test_mvcc_and_row_lock_demo_uses_real_database_sessions():
    result = concurrency_demo("lahore", ADMIN)
    assert result["mvcc_snapshot_preserved"] is True
    assert result["row_lock_conflict_observed"] is True
    assert result["probe_cleaned_up"] is True


def test_user_provisioning_and_case_assignment_workflows():
    suffix = uuid4().hex[:10]
    email = f"ci-investigator-{suffix}@example.com"
    case_id = str(uuid4())
    assignment_id = None
    try:
        created = create_user(
            UserCreate(
                name="CI Investigator",
                email=email,
                password="Fictional-CI-Password-2026",
                role="investigator",
                city="karachi",
            ),
            ADMIN,
        )
        assert created["city"] == "karachi"
        with connection("lahore") as conn:
            conn.execute(
                """
                insert into cases(id,case_number,title,city,category,priority,summary,created_by)
                values(%s,%s,'Assignment test','lahore','General','low','Fictional assignment test',1)
                """,
                (case_id, f"PT-ASSIGN-{suffix}"),
            )
            conn.execute(
                "insert into case_registry(case_id,case_number,owner_city,registered_by) values(%s,%s,'lahore',1)",
                (case_id, f"PT-ASSIGN-{suffix}"),
            )
        assignment = assign_case(
            case_id,
            "lahore",
            AssignmentCreate(assignee_email=email, notes="Fictional integration assignment"),
            ADMIN,
        )
        assignment_id = assignment["id"]
        completed = update_assignment_status(assignment_id, "lahore", "completed", ADMIN)
        assert completed["status"] == "completed"
    finally:
        with admin_db("lahore") as conn:
            conn.execute("delete from cases where id=%s", (case_id,))
            conn.execute("delete from case_registry where case_id=%s", (case_id,))
        with admin_db("karachi") as conn:
            conn.execute("delete from app_users where lower(email)=lower(%s)", (email,))


def test_application_role_cannot_mutate_audit_or_custody_history():
    with admin_db("lahore") as conn:
        privileges = conn.execute(
            """
            select
                has_table_privilege('paktrace_app','audit_events','INSERT'),
                has_table_privilege('paktrace_app','audit_events','UPDATE'),
                has_table_privilege('paktrace_app','audit_events','DELETE'),
                has_table_privilege('paktrace_app','evidence_custody_events','INSERT'),
                has_table_privilege('paktrace_app','evidence_custody_events','UPDATE'),
                has_table_privilege('paktrace_app','evidence_custody_events','DELETE')
            """
        ).fetchone()
    assert privileges == (True, False, False, True, False, False)


def test_monitor_role_can_inspect_system_catalogs_without_write_privileges():
    replication = replication_state(ADMIN)
    prepared = prepared_transactions(ADMIN)
    assert replication["complete"] is True
    assert prepared["complete"] is True
    with admin_db("lahore") as conn:
        privileges = conn.execute(
            """
            select r.rolsuper, r.rolcreatedb, r.rolcreaterole, r.rolreplication,
                   pg_has_role(r.oid, 'pg_monitor', 'member'),
                   has_table_privilege(r.rolname,'reference_catalog','SELECT'),
                   has_table_privilege(r.rolname,'reference_catalog','INSERT'),
                   has_table_privilege(r.rolname,'distributed_records','SELECT')
            from pg_roles r where r.rolname='paktrace_monitor'
            """
        ).fetchone()
    assert privileges == (False, False, False, False, True, True, False, True)
