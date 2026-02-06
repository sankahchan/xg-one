from datetime import UTC, datetime, timedelta

from conftest import TestingSessionLocal
from app.core.config import get_settings
from app.core.security import decode_token
from app.models.entities import AdminSession


def test_login_success(client):
    response = client.post(
        "/api/v1/auth/login",
        json={"username": "admin", "password": "admin123"},
    )
    assert response.status_code == 200
    data = response.json()
    assert "access_token" in data
    assert "refresh_token" in data


def test_refresh_token(client):
    login = client.post(
        "/api/v1/auth/login",
        json={"username": "admin", "password": "admin123"},
    )
    refresh_token_value = login.json()["refresh_token"]
    response = client.post("/api/v1/auth/refresh", json={"refresh_token": refresh_token_value})
    assert response.status_code == 200
    data = response.json()
    assert data["access_token"]
    assert data["refresh_token"] != refresh_token_value


def test_refresh_token_replay_is_blocked(client):
    login = client.post(
        "/api/v1/auth/login",
        json={"username": "admin", "password": "admin123"},
    )
    original_refresh = login.json()["refresh_token"]
    refreshed = client.post("/api/v1/auth/refresh", json={"refresh_token": original_refresh})
    assert refreshed.status_code == 200

    replay = client.post("/api/v1/auth/refresh", json={"refresh_token": original_refresh})
    assert replay.status_code == 401


def test_sessions_list_and_revoke_blocks_refresh(client):
    login = client.post(
        "/api/v1/auth/login",
        json={"username": "admin", "password": "admin123"},
    )
    tokens = login.json()
    access_payload = decode_token(tokens["access_token"], expected_type="access")
    session_id = access_payload["sid"]

    headers = {"Authorization": f"Bearer {tokens['access_token']}"}
    sessions = client.get("/api/v1/auth/sessions", headers=headers)
    assert sessions.status_code == 200
    assert any(item["id"] == session_id for item in sessions.json())

    revoked = client.post(f"/api/v1/auth/sessions/{session_id}/revoke", headers=headers)
    assert revoked.status_code == 200

    me_after_revoke = client.get("/api/v1/auth/me", headers=headers)
    assert me_after_revoke.status_code == 401

    response = client.post("/api/v1/auth/refresh", json={"refresh_token": tokens["refresh_token"]})
    assert response.status_code == 401


def test_logout_revokes_refresh_token(client):
    login = client.post(
        "/api/v1/auth/login",
        json={"username": "admin", "password": "admin123"},
    )
    refresh_token_value = login.json()["refresh_token"]
    logout = client.post("/api/v1/auth/logout", json={"refresh_token": refresh_token_value})
    assert logout.status_code == 200

    refresh_attempt = client.post("/api/v1/auth/refresh", json={"refresh_token": refresh_token_value})
    assert refresh_attempt.status_code == 401


def test_revoke_all_keeps_current_session(client):
    first = client.post("/api/v1/auth/login", json={"username": "admin", "password": "admin123"})
    second = client.post("/api/v1/auth/login", json={"username": "admin", "password": "admin123"})
    assert first.status_code == 200
    assert second.status_code == 200
    tokens = second.json()
    headers = {"Authorization": f"Bearer {tokens['access_token']}"}

    before = client.get("/api/v1/auth/sessions?include_revoked=false", headers=headers)
    assert before.status_code == 200
    assert len(before.json()) >= 2

    revoke_all = client.post("/api/v1/auth/sessions/revoke-all", headers=headers, json={"keep_current": True})
    assert revoke_all.status_code == 200
    assert revoke_all.json()["revoked_count"] >= 1

    after = client.get("/api/v1/auth/sessions?include_revoked=false", headers=headers)
    assert after.status_code == 200
    sessions = after.json()
    assert len(sessions) == 1
    assert sessions[0]["is_current"] is True


def test_revoke_all_can_revoke_current_session(client):
    login = client.post("/api/v1/auth/login", json={"username": "admin", "password": "admin123"})
    assert login.status_code == 200
    tokens = login.json()
    headers = {"Authorization": f"Bearer {tokens['access_token']}"}

    revoke_all = client.post("/api/v1/auth/sessions/revoke-all", headers=headers, json={"keep_current": False})
    assert revoke_all.status_code == 200
    assert revoke_all.json()["revoked_count"] >= 1

    me = client.get("/api/v1/auth/me", headers=headers)
    assert me.status_code == 401


def test_session_inactivity_timeout_invalidates_session(client):
    settings = get_settings()
    previous_timeout = settings.session_inactivity_timeout_minutes
    settings.session_inactivity_timeout_minutes = 1
    try:
        login = client.post("/api/v1/auth/login", json={"username": "admin", "password": "admin123"})
        assert login.status_code == 200
        tokens = login.json()
        session_id = decode_token(tokens["access_token"], expected_type="access")["sid"]
        db = TestingSessionLocal()
        try:
            session = db.get(AdminSession, session_id)
            assert session is not None
            session.last_seen_at = datetime.now(UTC) - timedelta(minutes=5)
            db.commit()
        finally:
            db.close()
        headers = {"Authorization": f"Bearer {tokens['access_token']}"}

        me = client.get("/api/v1/auth/me", headers=headers)
        assert me.status_code == 401

        refresh = client.post("/api/v1/auth/refresh", json={"refresh_token": tokens["refresh_token"]})
        assert refresh.status_code == 401
    finally:
        settings.session_inactivity_timeout_minutes = previous_timeout


def test_auth_me_requires_auth(client):
    response = client.get("/api/v1/auth/me")
    assert response.status_code == 401


def test_auth_me_returns_roles_and_permissions(client, auth_headers):
    response = client.get("/api/v1/auth/me", headers=auth_headers)
    assert response.status_code == 200
    data = response.json()
    assert data["username"] == "admin"
    assert data["is_active"] is True
    assert "owner" in data["roles"]
    assert "users:read" in data["permissions"]


def test_auth_session_events_are_audited(client):
    login = client.post("/api/v1/auth/login", json={"username": "admin", "password": "admin123"})
    assert login.status_code == 200
    token = login.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    revoke_all = client.post("/api/v1/auth/sessions/revoke-all", headers=headers, json={"keep_current": True})
    assert revoke_all.status_code == 200

    audit = client.get("/api/v1/audit", headers=headers)
    assert audit.status_code == 200
    actions = {entry["action"] for entry in audit.json()}
    assert "auth.session.login" in actions
    assert "auth.session.revoke_all" in actions
