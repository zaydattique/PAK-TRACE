from fastapi.testclient import TestClient

from app.main import app
from app.security import current_user


def test_read_only_reviewer_cannot_provision_users():
    app.dependency_overrides[current_user] = lambda: {
        "id": 7,
        "name": "Read Only",
        "email": "reviewer@paktrace.local",
        "role": "reviewer",
        "city": "lahore",
    }
    try:
        response = TestClient(app).post(
            "/api/users",
            json={
                "name": "Demo Investigator",
                "email": "investigator@paktrace.local",
                "password": "Fictional-Demo-Password-2026",
                "role": "investigator",
                "city": "lahore",
            },
        )
    finally:
        app.dependency_overrides.clear()
    assert response.status_code == 403


def test_read_only_reviewer_cannot_run_distributed_commit():
    app.dependency_overrides[current_user] = lambda: {
        "id": 7,
        "name": "Read Only",
        "email": "reviewer@paktrace.local",
        "role": "reviewer",
        "city": "lahore",
    }
    try:
        response = TestClient(app).post(
            "/api/distributed/two-phase-commit",
            json={
                "label": "Fictional test",
                "value": "No real record",
                "participants": ["lahore", "karachi"],
            },
        )
    finally:
        app.dependency_overrides.clear()
    assert response.status_code == 403
