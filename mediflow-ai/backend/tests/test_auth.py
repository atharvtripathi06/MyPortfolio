"""Tests for staff authentication and authorization."""
from __future__ import annotations

from fastapi.testclient import TestClient
from sqlalchemy.orm import Session


def test_login_success(client: TestClient, db_session: Session):
    """Valid credentials return JWT token."""
    resp = client.post(
        "/api/auth/login",
        json={"email": "reception@mediflow.demo", "password": "MediFlow#2026"},
    )
    assert resp.status_code == 200
    data = resp.json()
    assert "access_token" in data
    assert data["token_type"] == "bearer"
    assert data["staff"]["email"] == "reception@mediflow.demo"


def test_login_failure(client: TestClient, db_session: Session):
    """Invalid credentials return 401."""
    resp = client.post(
        "/api/auth/login",
        json={"email": "reception@mediflow.demo", "password": "wrongpassword"},
    )
    assert resp.status_code == 401
    data = resp.json()
    assert "detail" in data
    assert "incorrect" in data["detail"].lower()


def test_login_nonexistent_user(client: TestClient, db_session: Session):
    """Non-existent user returns 401."""
    resp = client.post(
        "/api/auth/login",
        json={"email": "nonexistent@test.com", "password": "anypassword"},
    )
    assert resp.status_code == 401


def test_me_endpoint(client: TestClient, auth_headers: dict[str, str]):
    """GET /api/auth/me returns current user with valid token."""
    resp = client.get("/api/auth/me", headers=auth_headers)
    assert resp.status_code == 200
    data = resp.json()
    assert data["email"] == "reception@mediflow.demo"
    assert data["name"] == "Demo Receptionist"


def test_me_without_token(client: TestClient):
    """GET /api/auth/me returns 401 without token."""
    resp = client.get("/api/auth/me")
    assert resp.status_code == 401


def test_staff_endpoints_require_auth(client: TestClient):
    """Staff endpoints return 401 without authentication."""
    endpoints = [
        "/api/analytics/overview",
        "/api/appointments",
        "/api/escalations",
        "/api/conversations",
    ]
    for endpoint in endpoints:
        resp = client.get(endpoint)
        assert resp.status_code == 401, f"{endpoint} should require auth"


def test_staff_endpoints_work_with_token(client: TestClient, auth_headers: dict[str, str]):
    """Staff endpoints work with valid token."""
    endpoints = [
        "/api/analytics/overview",
        "/api/appointments",
        "/api/escalations",
        "/api/conversations",
    ]
    for endpoint in endpoints:
        resp = client.get(endpoint, headers=auth_headers)
        assert resp.status_code == 200, f"{endpoint} failed: {resp.text}"


def test_appointment_crud_requires_auth(client: TestClient):
    """Appointment CRUD endpoints require auth."""
    resp = client.get("/api/appointments/MF-DEMO01")
    assert resp.status_code == 401

    resp = client.post("/api/appointments/MF-DEMO01/cancel")
    assert resp.status_code == 401

    resp = client.post("/api/appointments/MF-DEMO01/reschedule", json={"new_slot_id": 1, "confirm": True})
    assert resp.status_code == 401