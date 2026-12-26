import pytest

from app.db import prepared_transaction_command


@pytest.mark.parametrize(
    ("city", "command", "gid"),
    [
        ("lahore;drop database", "COMMIT PREPARED", "pt_safe"),
        ("lahore", "COMMIT PREPARED; DROP TABLE cases", "pt_safe"),
        ("lahore", "COMMIT PREPARED", ""),
        ("lahore", "COMMIT PREPARED", "x" * 201),
    ],
)
def test_prepared_command_rejects_invalid_inputs(monkeypatch, city, command, gid):
    def unexpected_connect(*_args, **_kwargs):
        raise AssertionError("Database connection must not be opened for invalid input")

    monkeypatch.setattr("app.db.psycopg.connect", unexpected_connect)
    with pytest.raises(ValueError):
        prepared_transaction_command(city, command, gid)
