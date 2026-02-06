from datetime import UTC, datetime

from app.core.security import get_password_hash
from app.models.entities import Admin

from conftest import TestingSessionLocal


def _suffix() -> str:
    return str(int(datetime.now(UTC).timestamp() * 1000))


def _create_admin(username: str, password: str = "admin123") -> str:
    db = TestingSessionLocal()
    try:
        admin = Admin(
            username=username,
            password_hash=get_password_hash(password),
            totp_secret=None,
            is_active=True,
        )
        db.add(admin)
        db.commit()
        db.refresh(admin)
        return admin.id
    finally:
        db.close()


def _login(client, username: str, password: str = "admin123") -> str:
    response = client.post(
        "/api/v1/auth/login",
        json={"username": username, "password": password},
    )
    assert response.status_code == 200
    return response.json()["access_token"]


def test_admin_without_roles_is_forbidden(client):
    username = f"limited-{_suffix()}"
    _create_admin(username)
    token = _login(client, username)

    response = client.get("/api/v1/users", headers={"Authorization": f"Bearer {token}"})
    assert response.status_code == 403
    assert "Missing permissions" in response.json()["detail"]


def test_rbac_assignment_enables_read_only_access(client, auth_headers):
    username = f"reader-{_suffix()}"
    admin_id = _create_admin(username)

    roles_response = client.get("/api/v1/rbac/roles", headers=auth_headers)
    assert roles_response.status_code == 200
    roles = roles_response.json()
    read_only = next(role for role in roles if role["name"] == "read-only")

    assign_response = client.patch(
        f"/api/v1/rbac/admins/{admin_id}/roles",
        headers=auth_headers,
        json={"role_ids": [read_only["id"]]},
    )
    assert assign_response.status_code == 200
    assigned_role_names = [role["name"] for role in assign_response.json()["roles"]]
    assert "read-only" in assigned_role_names

    token = _login(client, username)
    headers = {"Authorization": f"Bearer {token}"}

    list_users = client.get("/api/v1/users", headers=headers)
    assert list_users.status_code == 200

    create_user = client.post(
        "/api/v1/users",
        headers=headers,
        json={
            "username": f"new-{_suffix()}",
            "email": "new@example.com",
            "status": "active",
            "quota_bytes": 1_000_000,
            "used_bytes": 0,
            "tags": [],
        },
    )
    assert create_user.status_code == 403


def test_rbac_admins_and_roles_endpoints(client, auth_headers):
    roles_response = client.get("/api/v1/rbac/roles", headers=auth_headers)
    assert roles_response.status_code == 200
    roles = roles_response.json()
    assert any(role["name"] == "owner" for role in roles)

    admins_response = client.get("/api/v1/rbac/admins", headers=auth_headers)
    assert admins_response.status_code == 200
    admins = admins_response.json()
    admin = next(item for item in admins if item["username"] == "admin")
    assert any(role["name"] == "owner" for role in admin["roles"])
