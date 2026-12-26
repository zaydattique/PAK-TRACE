from jose import jwt
from fastapi import HTTPException
import pytest

from app.config import settings
from app.security import hash_password, issue_token, verify_password, current_user


def test_password_hash_verifies_without_storing_plaintext():
    raw = "Fictional-Demo-Password-2026"
    hashed = hash_password(raw)
    assert hashed != raw
    assert verify_password(raw, hashed)
    assert not verify_password("wrong-password", hashed)


def test_access_token_is_bound_to_city_node():
    token = issue_token({"id": 42, "role": "investigator"}, "karachi")
    payload = jwt.decode(token, settings.secret_key, algorithms=["HS256"])
    assert payload["sub"] == "42"
    assert payload["role"] == "investigator"
    assert payload["city"] == "karachi"


def test_access_token_rejects_unknown_city():
    token = jwt.encode(
        {"sub": "42", "role": "admin", "city": "unknown"},
        settings.secret_key,
        algorithm="HS256",
    )
    with pytest.raises(HTTPException) as exc:
        current_user(token)
    assert exc.value.status_code == 401


def test_account_node_outage_returns_503(monkeypatch):
    token = issue_token({"id": 42, "role": "investigator"}, "lahore")

    class BrokenConnection:
        def __enter__(self):
            raise OSError("database unavailable")

        def __exit__(self, *_args):
            return False

    monkeypatch.setattr("app.security.connection", lambda _city: BrokenConnection())
    with pytest.raises(HTTPException) as exc:
        current_user(token)
    assert exc.value.status_code == 503


def test_bcrypt_password_byte_limit_is_enforced():
    with pytest.raises(ValueError, match="72-byte"):
        hash_password("x" * 73)
