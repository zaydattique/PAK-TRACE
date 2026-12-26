from app.replication import REFERENCE_ROWS, validate_cluster_settings


class Result:
    def fetchall(self):
        return [
            {"name": "wal_level", "setting": "logical"},
            {"name": "max_replication_slots", "setting": "10"},
            {"name": "max_wal_senders", "setting": "10"},
            {"name": "max_prepared_transactions", "setting": "20"},
        ]


class ValidConnection:
    def execute(self, _query):
        return Result()


def test_replication_reference_catalog_has_unique_stable_codes():
    codes = [row[0] for row in REFERENCE_ROWS]
    assert len(codes) == len(set(codes))
    assert "CASE-OPEN" in codes
    assert "EVIDENCE-DIGITAL" in codes


def test_cluster_settings_accept_logical_replication_and_prepared_transactions():
    values = validate_cluster_settings(ValidConnection(), publisher=True)
    assert values["wal_level"] == "logical"


def test_cluster_settings_reject_non_logical_wal():
    import pytest

    class InvalidConnection:
        def execute(self, _query):
            class InvalidResult:
                def fetchall(self):
                    return [
                        {"name": "wal_level", "setting": "replica"},
                        {"name": "max_replication_slots", "setting": "10"},
                        {"name": "max_wal_senders", "setting": "10"},
                        {"name": "max_prepared_transactions", "setting": "20"},
                    ]
            return InvalidResult()

    with pytest.raises(RuntimeError, match="wal_level=logical"):
        validate_cluster_settings(InvalidConnection(), publisher=True)
