from datetime import datetime, timezone
from contextlib import contextmanager, nullcontext

from fastapi.testclient import TestClient

from app.db import CITIES
from app.fdw import connection_parts
from app.main import app
from app.security import current_user


def test_connection_parts_parses_postgres_uri():
    parts = connection_parts("postgresql://reader:secret@127.0.0.1:5542/paktrace")
    assert parts == {
        "host": "127.0.0.1",
        "port": "5542",
        "dbname": "paktrace",
        "user": "reader",
        "password": "secret",
    }


def test_connection_parts_rejects_incomplete_uri():
    import pytest
    with pytest.raises(ValueError):
        connection_parts("postgresql://reader@127.0.0.1/paktrace")


def test_fdw_endpoint_returns_source_attributed_rows_and_partial_state(monkeypatch):
    class Cursor:
        def __init__(self, rows):
            self.rows = rows

        def fetchall(self):
            return self.rows

        def fetchone(self):
            return self.rows[0] if self.rows else None

    class FakeConnection:
        def __enter__(self):
            return self

        def __exit__(self, *_args):
            return False

        def transaction(self):
            return nullcontext()

        def execute(self, statement, params=()):
            query = str(statement)
            if "fdw_karachi.cases" in query:
                raise OSError("remote node unavailable")
            if "from public.cases" in query or "fdw_islamabad.cases" in query:
                return Cursor([{
                    "id": "00000000-0000-0000-0000-000000000001",
                    "case_number": "PT-DEMO-001",
                    "title": "Fictional case",
                    "status": "open",
                    "priority": "low",
                    "category": "General",
                    "created_at": datetime(2026, 1, 1, tzinfo=timezone.utc),
                    "source_node": "fake",
                }])
            return Cursor([{"ok": 1}])

    @contextmanager
    def fake_connection(_city):
        yield FakeConnection()

    monkeypatch.setattr("app.main.connection", fake_connection)
    app.dependency_overrides[current_user] = lambda: {"id": 1, "name": "Tester", "role": "admin", "city": "lahore"}
    try:
        response = TestClient(app).get("/api/database/fdw?kind=cases")
    finally:
        app.dependency_overrides.clear()

    assert response.status_code == 200
    payload = response.json()
    assert payload["coordinator"] == "lahore"
    assert payload["complete"] is False
    assert payload["unavailable_nodes"] == ["karachi"]
    assert len(payload["items"]) == 2
