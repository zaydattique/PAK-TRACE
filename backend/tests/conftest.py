import os

os.environ.setdefault("SECRET_KEY", "test-only-secret-key-that-is-at-least-32-characters")
os.environ.setdefault("DATABASE_URL_LAHORE", "postgresql://test:test@127.0.0.1:5541/test")
os.environ.setdefault("DATABASE_URL_KARACHI", "postgresql://test:test@127.0.0.1:5542/test")
os.environ.setdefault("DATABASE_URL_ISLAMABAD", "postgresql://test:test@127.0.0.1:5543/test")
os.environ.setdefault("CORS_ORIGINS", "http://localhost:5173")
