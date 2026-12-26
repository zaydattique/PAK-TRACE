import os
from dataclasses import dataclass
from pathlib import Path
from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parents[2]
load_dotenv(ROOT / ".env")

@dataclass(frozen=True)
class Settings:
    app_name: str = os.getenv("APP_NAME", "PAK-TRACE")
    secret_key: str = os.getenv("SECRET_KEY", "")
    token_minutes: int = int(os.getenv("ACCESS_TOKEN_MINUTES", "480"))
    cors_origins: tuple[str, ...] = tuple(x.strip() for x in os.getenv("CORS_ORIGINS", "http://localhost:5173").split(",") if x.strip())
    databases: dict = None
    admin_databases: dict = None
    monitor_databases: dict = None

settings = Settings(databases={
    "lahore": os.getenv("DATABASE_URL_LAHORE", ""),
    "karachi": os.getenv("DATABASE_URL_KARACHI", ""),
    "islamabad": os.getenv("DATABASE_URL_ISLAMABAD", ""),
}, admin_databases={
    "lahore": os.getenv("DATABASE_ADMIN_URL_LAHORE", ""),
    "karachi": os.getenv("DATABASE_ADMIN_URL_KARACHI", ""),
    "islamabad": os.getenv("DATABASE_ADMIN_URL_ISLAMABAD", ""),
}, monitor_databases={
    "lahore": os.getenv("DATABASE_MONITOR_URL_LAHORE", ""),
    "karachi": os.getenv("DATABASE_MONITOR_URL_KARACHI", ""),
    "islamabad": os.getenv("DATABASE_MONITOR_URL_ISLAMABAD", ""),
})
if len(settings.secret_key) < 32:
    raise RuntimeError("SECRET_KEY must contain at least 32 characters")
if settings.token_minutes < 1 or settings.token_minutes > 1440:
    raise RuntimeError("ACCESS_TOKEN_MINUTES must be between 1 and 1440")
if not settings.cors_origins or "*" in settings.cors_origins:
    raise RuntimeError("CORS_ORIGINS must list explicit trusted origins")
if any(not value.startswith(("postgresql://", "postgres://")) for value in settings.databases.values()):
    raise RuntimeError("All three city database URLs must use PostgreSQL connection URLs")
if any(not value.startswith(("postgresql://", "postgres://")) for value in settings.monitor_databases.values()):
    raise RuntimeError("All three city monitoring URLs must use PostgreSQL connection URLs")
