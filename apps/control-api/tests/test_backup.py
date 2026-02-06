from datetime import UTC, datetime


def _suffix() -> str:
    return str(int(datetime.now(UTC).timestamp() * 1000))


def test_backup_export_and_preview(client, auth_headers):
    suffix = _suffix()
    username = f"backup-user-{suffix}"
    node_name = f"backup-node-{suffix}"

    create_user = client.post(
        "/api/v1/users",
        headers=auth_headers,
        json={
            "username": username,
            "email": f"{username}@example.com",
            "status": "active",
            "quota_bytes": 1_000_000,
            "used_bytes": 10,
            "tags": ["backup"],
        },
    )
    assert create_user.status_code == 201
    user_id = create_user.json()["id"]

    create_node = client.post(
        "/api/v1/nodes",
        headers=auth_headers,
        json={
            "name": node_name,
            "host": "10.9.0.10",
            "status": "offline",
            "cores": [{"core_type": "xray", "version": "1.8.0"}],
        },
    )
    assert create_node.status_code == 201
    node_id = create_node.json()["id"]

    create_inbound = client.post(
        "/api/v1/inbounds",
        headers=auth_headers,
        json={
            "node_id": node_id,
            "name": f"backup-inbound-{suffix}",
            "protocol": "vless",
            "transport": "tcp",
            "tls_mode": "reality",
            "port": 45443,
            "settings": {"tag": "backup"},
        },
    )
    assert create_inbound.status_code == 201

    create_subscription = client.post(
        "/api/v1/subscriptions",
        headers=auth_headers,
        json={"user_id": user_id, "formats_enabled": ["v2rayn", "clash"]},
    )
    assert create_subscription.status_code == 201

    exported = client.get("/api/v1/backup/export", headers=auth_headers)
    assert exported.status_code == 200
    snapshot = exported.json()
    assert snapshot["version"] == 1
    assert any(item["username"] == username for item in snapshot["users"])
    assert any(item["name"] == node_name for item in snapshot["nodes"])

    preview = client.post(
        "/api/v1/backup/import/preview",
        headers=auth_headers,
        json={"snapshot": snapshot},
    )
    assert preview.status_code == 200
    preview_data = preview.json()
    assert preview_data["users_total"] >= 1
    assert preview_data["nodes_total"] >= 1


def test_backup_apply_merge_creates_resources(client, auth_headers):
    suffix = _suffix()
    username = f"merge-user-{suffix}"
    node_name = f"merge-node-{suffix}"
    inbound_name = f"merge-inbound-{suffix}"
    preset_key = f"merge-profile-{suffix}"

    snapshot = {
        "version": 1,
        "created_at": datetime.now(UTC).isoformat(),
        "profiles": [
            {
                "name": f"Merge Profile {suffix}",
                "core_type": "xray",
                "protocol": "vless",
                "preset_key": preset_key,
                "capabilities": {"transport": ["tcp"]},
                "template": {"flow": "xtls-rprx-vision"},
            }
        ],
        "users": [
            {
                "username": username,
                "email": f"{username}@example.com",
                "status": "active",
                "quota_bytes": 2_000_000,
                "used_bytes": 1234,
                "tags": ["merged"],
            }
        ],
        "nodes": [
            {
                "name": node_name,
                "host": "10.9.0.11",
                "status": "offline",
                "capabilities": {"region": "sg"},
                "cores": [{"core_type": "xray", "version": "1.8.4"}],
            }
        ],
        "inbounds": [
            {
                "node_name": node_name,
                "name": inbound_name,
                "protocol": "vless",
                "transport": "ws",
                "tls_mode": "tls",
                "port": 46443,
                "settings": {"network": "ws"},
            }
        ],
        "assignments": [
            {
                "username": username,
                "node_name": node_name,
                "inbound_name": inbound_name,
                "inbound_port": 46443,
                "credential": {"id": "merge-credential"},
                "status": "active",
            }
        ],
        "subscriptions": [
            {
                "username": username,
                "token": f"merge-token-{suffix}",
                "formats_enabled": ["clash", "singbox"],
                "revoked_at": None,
            }
        ],
    }

    apply = client.post(
        "/api/v1/backup/import/apply",
        headers=auth_headers,
        json={"snapshot": snapshot, "mode": "merge"},
    )
    assert apply.status_code == 200
    result = apply.json()
    assert result["profiles_created"] == 1
    assert result["users_created"] == 1
    assert result["nodes_created"] == 1
    assert result["inbounds_created"] == 1
    assert result["assignments_created"] == 1
    assert result["subscriptions_created"] == 1

    users = client.get("/api/v1/users", headers=auth_headers)
    assert users.status_code == 200
    assert any(item["username"] == username for item in users.json()["items"])

    nodes = client.get("/api/v1/nodes", headers=auth_headers)
    assert nodes.status_code == 200
    assert any(item["name"] == node_name for item in nodes.json())

    profiles = client.get("/api/v1/profiles", headers=auth_headers)
    assert profiles.status_code == 200
    assert any(item["preset_key"] == preset_key for item in profiles.json())


def test_backup_apply_replace_replaces_users(client, auth_headers):
    suffix = _suffix()
    old_username = f"old-user-{suffix}"
    new_username = f"new-user-{suffix}"

    create_old = client.post(
        "/api/v1/users",
        headers=auth_headers,
        json={
            "username": old_username,
            "email": f"{old_username}@example.com",
            "status": "active",
            "quota_bytes": 1_000_000,
            "used_bytes": 0,
            "tags": [],
        },
    )
    assert create_old.status_code == 201

    snapshot = {
        "version": 1,
        "created_at": datetime.now(UTC).isoformat(),
        "profiles": [
            {
                "name": "VLESS TCP Reality",
                "core_type": "xray",
                "protocol": "vless",
                "preset_key": "vless-tcp-reality",
                "capabilities": {"transport": ["tcp"], "tls": ["reality"]},
                "template": {"flow": "xtls-rprx-vision"},
            }
        ],
        "users": [
            {
                "username": new_username,
                "email": f"{new_username}@example.com",
                "status": "active",
                "quota_bytes": 3_000_000,
                "used_bytes": 0,
                "tags": ["restored"],
            }
        ],
        "nodes": [],
        "inbounds": [],
        "assignments": [],
        "subscriptions": [],
    }

    apply = client.post(
        "/api/v1/backup/import/apply",
        headers=auth_headers,
        json={"snapshot": snapshot, "mode": "replace"},
    )
    assert apply.status_code == 200
    assert apply.json()["users_created"] == 1

    users = client.get("/api/v1/users", headers=auth_headers)
    assert users.status_code == 200
    usernames = [item["username"] for item in users.json()["items"]]
    assert new_username in usernames
    assert old_username not in usernames
