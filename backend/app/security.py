from datetime import datetime, timedelta, timezone
from jose import jwt, JWTError
import bcrypt
from fastapi import Depends, HTTPException
from fastapi.security import OAuth2PasswordBearer
from .config import settings
from .db import CITIES, connection

oauth = OAuth2PasswordBearer(tokenUrl="/api/auth/login")


def hash_password(value: str) -> str:
    encoded = value.encode("utf-8")
    if len(encoded) > 72:
        raise ValueError("Password exceeds bcrypt's 72-byte limit")
    return bcrypt.hashpw(encoded, bcrypt.gensalt(rounds=12)).decode("ascii")


def verify_password(value: str, hashed: str) -> bool:
    try:
        return bcrypt.checkpw(value.encode("utf-8"), hashed.encode("ascii"))
    except (ValueError, TypeError, UnicodeError):
        return False


def issue_token(user: dict, city: str) -> str:
    payload = {
        "sub": str(user["id"]),
        "role": user["role"],
        "city": city,
        "exp": datetime.now(timezone.utc) + timedelta(minutes=settings.token_minutes),
    }
    return jwt.encode(payload, settings.secret_key, algorithm="HS256")


def current_user(token: str = Depends(oauth)):
    try:
        payload = jwt.decode(token, settings.secret_key, algorithms=["HS256"])
        uid = int(payload["sub"])
        city = payload["city"]
        if city not in CITIES:
            raise ValueError("Invalid account node")
    except (JWTError, ValueError, KeyError, TypeError):
        raise HTTPException(401, "Session expired. Sign in again.")

    try:
        with connection(city) as conn:
            row = conn.execute(
                "select id, name, email, role, active from app_users where id=%s",
                (uid,),
            ).fetchone()
    except Exception:
        raise HTTPException(503, "Your account node is temporarily unavailable.")

    if row and row["active"]:
        return {**row, "city": city}
    raise HTTPException(401, "Account is unavailable")


def require_roles(*roles):
    def guard(user=Depends(current_user)):
        if user["role"] not in roles:
            raise HTTPException(403, "You do not have permission for this action")
        return user
    return guard
