from pathlib import Path

from app.db import CITIES

ROOT = Path(__file__).resolve().parents[1]


def test_three_city_nodes_are_explicit():
    assert CITIES == ("lahore", "karachi", "islamabad")


def test_schema_migrations_are_ordered_and_include_recovery_tables():
    migrations = sorted((ROOT / "migrations").glob("*.sql"))
    assert [path.name for path in migrations] == [
        "001_initial_schema.sql",
        "002_backfill_custody_history.sql",
        "003_reference_catalog.sql",
        "004_concurrency_lab.sql",
        "005_case_assignments.sql",
        "006_case_insensitive_account_email.sql",
        "007_case_registry.sql",
    ]
    schema = migrations[0].read_text(encoding="utf-8")
    assert "distributed_transactions" in schema
    assert "evidence_custody_events" in schema
    assert "schema_migrations" not in schema


def test_legacy_custody_events_are_backfilled_idempotently():
    migration = (ROOT / "migrations" / "002_backfill_custody_history.sql").read_text(encoding="utf-8")
    assert "where not exists" in migration.lower()
    assert "custody_events old" in migration


def test_reference_catalog_is_a_separate_replicated_lookup_dataset():
    migration = (ROOT / "migrations" / "003_reference_catalog.sql").read_text(encoding="utf-8")
    assert "create table if not exists reference_catalog" in migration.lower()
    assert "code text primary key" in migration.lower()


def test_concurrency_lab_uses_an_isolated_probe_table():
    migration = (ROOT / "migrations" / "004_concurrency_lab.sql").read_text(encoding="utf-8")
    assert "create table if not exists concurrency_lab" in migration.lower()
    assert "value integer not null default 0" in migration.lower()


def test_case_assignments_are_derived_and_case_scoped():
    migration = (ROOT / "migrations" / "005_case_assignments.sql").read_text(encoding="utf-8")
    assert "references cases(id) on delete cascade" in migration.lower()
    assert "assignee_email text not null" in migration.lower()
    assert "check (status in ('active','completed'))" in migration.lower()


def test_account_email_uniqueness_is_case_insensitive():
    migration = (ROOT / "migrations" / "006_case_insensitive_account_email.sql").read_text(encoding="utf-8")
    assert "unique index" in migration.lower()
    assert "lower(email)" in migration.lower()


def test_case_registry_is_backfilled_as_an_independent_fragment_index():
    migration = (ROOT / "migrations" / "007_case_registry.sql").read_text(encoding="utf-8")
    assert "create table if not exists case_registry" in migration.lower()
    assert "from cases" in migration.lower()
    assert "on conflict(case_id) do update" in migration.lower()
