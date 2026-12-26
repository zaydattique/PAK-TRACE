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
    ]
    schema = migrations[0].read_text(encoding="utf-8")
    assert "distributed_transactions" in schema
    assert "evidence_custody_events" in schema
    assert "schema_migrations" not in schema


def test_legacy_custody_events_are_backfilled_idempotently():
    migration = (ROOT / "migrations" / "002_backfill_custody_history.sql").read_text(encoding="utf-8")
    assert "where not exists" in migration.lower()
    assert "custody_events old" in migration
