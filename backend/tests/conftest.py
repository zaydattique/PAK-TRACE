import os
import sys
from pathlib import Path

import pytest

BACKEND = Path(__file__).resolve().parents[1]
if str(BACKEND) not in sys.path:
    sys.path.insert(0, str(BACKEND))

os.environ.setdefault("SECRET_KEY", "test-only-secret-key-that-is-at-least-32-characters")
os.environ.setdefault("DATABASE_URL_LAHORE", "postgresql://test:test@127.0.0.1:5541/test")
os.environ.setdefault("DATABASE_URL_KARACHI", "postgresql://test:test@127.0.0.1:5542/test")
os.environ.setdefault("DATABASE_URL_ISLAMABAD", "postgresql://test:test@127.0.0.1:5543/test")
os.environ.setdefault("DATABASE_MONITOR_URL_LAHORE", "postgresql://monitor:test@127.0.0.1:5541/test")
os.environ.setdefault("DATABASE_MONITOR_URL_KARACHI", "postgresql://monitor:test@127.0.0.1:5542/test")
os.environ.setdefault("DATABASE_MONITOR_URL_ISLAMABAD", "postgresql://monitor:test@127.0.0.1:5543/test")
os.environ.setdefault("CORS_ORIGINS", "http://localhost:5173")


def pytest_collection_modifyitems(config, items):
    if os.getenv("PAKTRACE_INTEGRATION_TESTS") == "YES":
        return
    skip_integration = pytest.mark.skip(
        reason="Set PAKTRACE_INTEGRATION_TESTS=YES and configure three PostgreSQL 16 nodes to run integration tests"
    )
    for item in items:
        if "integration" in item.keywords:
            item.add_marker(skip_integration)
