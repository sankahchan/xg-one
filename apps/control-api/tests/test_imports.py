from datetime import UTC, datetime
import json


def _suffix() -> str:
    return str(int(datetime.now(UTC).timestamp() * 1000))


def test_marzban_preview_and_apply(client, auth_headers):
    suffix = _suffix()
    username = f"mz-user-{suffix}"

    payload = {
        "users": [
            {
                "username": username,
                "email": f"{username}@example.com",
                "status": "active",
                "data_limit": 1_000_000_000,
                "used_traffic": 120_000_000,
                "proxies": {"vless": {"id": "uuid"}},
                "subscription_url": "https://example.com/sub",
            }
        ],
        "inbounds": [
            {
                "name": f"mz-vless-{suffix}",
                "protocol": "vless",
                "network": "tcp",
                "tls": "reality",
                "port": 24443,
                "settings": {},
            }
        ],
    }

    preview = client.post(
        "/api/v1/import/marzban/preview",
        headers=auth_headers,
        json={"payload": payload, "default_node_name": f"mz-node-{suffix}", "default_node_host": "10.8.0.2"},
    )
    assert preview.status_code == 200
    summary = preview.json()["summary"]
    assert summary["users_total"] == 1
    assert summary["inbounds_total"] == 1
    assert preview.json()["detected_protocols"] == ["vless"]

    apply = client.post(
        "/api/v1/import/marzban/apply",
        headers=auth_headers,
        json={"payload": payload, "default_node_name": f"mz-node-{suffix}", "default_node_host": "10.8.0.2"},
    )
    assert apply.status_code == 200
    result = apply.json()
    assert result["users_created"] == 1
    assert result["inbounds_created"] == 1
    assert result["inbounds_overwritten"] == 0
    assert result["inbounds_renumbered"] == 0
    assert result["subscriptions_created"] == 1

    users = client.get("/api/v1/users", headers=auth_headers)
    assert users.status_code == 200
    usernames = [item["username"] for item in users.json()["items"]]
    assert username in usernames


def test_3xui_preview_and_apply(client, auth_headers):
    suffix = _suffix()
    username = f"x3-user-{suffix}"

    payload = {
        "inbounds": [
            {
                "remark": f"x3-main-{suffix}",
                "protocol": "vless",
                "port": 25443,
                "settings": json.dumps(
                    {
                        "clients": [
                            {
                                "email": username,
                                "enable": True,
                                "totalGB": 20,
                                "expiryTime": 1893456000000,
                            }
                        ]
                    }
                ),
                "streamSettings": json.dumps({"network": "ws", "security": "tls"}),
            }
        ]
    }

    preview = client.post(
        "/api/v1/import/3x-ui/preview",
        headers=auth_headers,
        json={"payload": payload, "default_node_name": f"x3-node-{suffix}", "default_node_host": "10.8.0.3"},
    )
    assert preview.status_code == 200
    summary = preview.json()["summary"]
    assert summary["users_total"] == 1
    assert summary["inbounds_total"] == 1
    assert preview.json()["detected_protocols"] == ["vless"]

    apply = client.post(
        "/api/v1/import/3x-ui/apply",
        headers=auth_headers,
        json={"payload": payload, "default_node_name": f"x3-node-{suffix}", "default_node_host": "10.8.0.3"},
    )
    assert apply.status_code == 200
    result = apply.json()
    assert result["users_created"] == 1
    assert result["inbounds_created"] == 1
    assert result["inbounds_overwritten"] == 0
    assert result["inbounds_renumbered"] == 0

    subscriptions = client.get("/api/v1/subscriptions", headers=auth_headers)
    assert subscriptions.status_code == 200
    assert any(item["username"] == username for item in subscriptions.json())


def test_preview_returns_conflicts_and_protocol_mapping_suggestions(client, auth_headers):
    suffix = _suffix()
    node_name = f"preview-node-{suffix}"

    node = client.post(
        "/api/v1/nodes",
        headers=auth_headers,
        json={
            "name": node_name,
            "host": "10.8.0.9",
            "status": "offline",
            "cores": [{"core_type": "xray", "version": "test"}],
        },
    )
    assert node.status_code == 201
    node_id = node.json()["id"]

    inbound = client.post(
        "/api/v1/inbounds",
        headers=auth_headers,
        json={
            "node_id": node_id,
            "name": f"existing-vless-{suffix}",
            "protocol": "vless",
            "transport": "tcp",
            "tls_mode": "reality",
            "port": 443,
            "settings": {},
        },
    )
    assert inbound.status_code == 201
    existing_inbound_id = inbound.json()["id"]

    payload = {
        "users": [
            {
                "username": f"preview-user-{suffix}",
                "proxies": {
                    "vless": {"id": "uuid-1"},
                    "trojan": {"password": "pass"},
                },
            }
        ],
        "inbounds": [
            {
                "name": f"incoming-vless-{suffix}",
                "protocol": "vless",
                "network": "tcp",
                "tls": "reality",
                "port": 443,
                "settings": {},
            }
        ],
    }

    preview = client.post(
        "/api/v1/import/marzban/preview",
        headers=auth_headers,
        json={
            "payload": payload,
            "default_node_name": node_name,
            "default_node_host": "10.8.0.9",
        },
    )
    assert preview.status_code == 200
    body = preview.json()
    assert body["detected_protocols"] == ["trojan", "vless"]
    assert len(body["available_inbounds"]) == 1
    assert body["available_inbounds"][0]["id"] == existing_inbound_id
    assert body["suggested_protocol_map"]["vless"] == existing_inbound_id
    assert body["suggested_protocol_map"]["trojan"] == ""
    assert any("Port 443" in conflict for conflict in body["port_conflicts"])


def test_apply_supports_renumber_conflict_strategy(client, auth_headers):
    suffix = _suffix()
    node_name = f"renumber-node-{suffix}"

    payload = {
        "users": [{"username": f"renumber-user-{suffix}", "proxies": {"vless": {"id": "uuid"}}}],
        "inbounds": [
            {
                "name": f"renumber-vless-{suffix}",
                "protocol": "vless",
                "network": "tcp",
                "tls": "none",
                "port": 34443,
                "settings": {},
            }
        ],
    }

    first_apply = client.post(
        "/api/v1/import/marzban/apply",
        headers=auth_headers,
        json={
            "payload": payload,
            "default_node_name": node_name,
            "default_node_host": "10.8.0.11",
            "conflict_strategy": "skip",
        },
    )
    assert first_apply.status_code == 200
    node_id = first_apply.json()["node_id"]

    second_apply = client.post(
        "/api/v1/import/marzban/apply",
        headers=auth_headers,
        json={
            "payload": payload,
            "default_node_name": node_name,
            "default_node_host": "10.8.0.11",
            "conflict_strategy": "renumber",
        },
    )
    assert second_apply.status_code == 200
    second_result = second_apply.json()
    assert second_result["inbounds_created"] == 1
    assert second_result["inbounds_renumbered"] == 1
    assert second_result["inbounds_skipped"] == 0
    assert any("renumbered" in warning for warning in second_result["warnings"])

    inbounds = client.get("/api/v1/inbounds", headers=auth_headers)
    assert inbounds.status_code == 200
    node_inbounds = [item for item in inbounds.json() if item["node_id"] == node_id]
    ports = sorted(item["port"] for item in node_inbounds)
    assert ports == [34443, 34444]


def test_apply_supports_overwrite_conflict_strategy(client, auth_headers):
    suffix = _suffix()
    node_name = f"overwrite-node-{suffix}"
    inbound_port = 36443

    first_payload = {
        "users": [{"username": f"overwrite-user-{suffix}", "proxies": {"vless": {"id": "uuid"}}}],
        "inbounds": [
            {
                "name": f"old-vless-{suffix}",
                "protocol": "vless",
                "network": "ws",
                "tls": "none",
                "port": inbound_port,
                "settings": {"tag": "old"},
            }
        ],
    }

    second_payload = {
        "users": [{"username": f"overwrite-user-{suffix}", "proxies": {"vless": {"id": "uuid"}}}],
        "inbounds": [
            {
                "name": f"new-vless-{suffix}",
                "protocol": "vless",
                "network": "grpc",
                "tls": "reality",
                "port": inbound_port,
                "settings": {"tag": "new"},
            }
        ],
    }

    first_apply = client.post(
        "/api/v1/import/marzban/apply",
        headers=auth_headers,
        json={
            "payload": first_payload,
            "default_node_name": node_name,
            "default_node_host": "10.8.0.12",
            "conflict_strategy": "skip",
        },
    )
    assert first_apply.status_code == 200
    node_id = first_apply.json()["node_id"]

    inbounds_after_first = client.get("/api/v1/inbounds", headers=auth_headers)
    assert inbounds_after_first.status_code == 200
    original_inbound = next(
        item
        for item in inbounds_after_first.json()
        if item["node_id"] == node_id and item["port"] == inbound_port
    )

    overwrite_apply = client.post(
        "/api/v1/import/marzban/apply",
        headers=auth_headers,
        json={
            "payload": second_payload,
            "default_node_name": node_name,
            "default_node_host": "10.8.0.12",
            "conflict_strategy": "overwrite",
        },
    )
    assert overwrite_apply.status_code == 200
    overwrite_result = overwrite_apply.json()
    assert overwrite_result["inbounds_created"] == 0
    assert overwrite_result["inbounds_overwritten"] == 1
    assert overwrite_result["inbounds_renumbered"] == 0
    assert overwrite_result["inbounds_skipped"] == 0

    inbounds_after_overwrite = client.get("/api/v1/inbounds", headers=auth_headers)
    assert inbounds_after_overwrite.status_code == 200
    updated_inbound = next(
        item
        for item in inbounds_after_overwrite.json()
        if item["node_id"] == node_id and item["port"] == inbound_port
    )
    assert updated_inbound["id"] == original_inbound["id"]
    assert updated_inbound["name"] == second_payload["inbounds"][0]["name"]
    assert updated_inbound["transport"] == "grpc"
    assert updated_inbound["tls_mode"] == "reality"


def test_apply_respects_case_insensitive_protocol_map_with_no_new_inbounds(client, auth_headers):
    suffix = _suffix()
    node_name = f"mapped-node-{suffix}"
    username = f"mapped-user-{suffix}"

    node = client.post(
        "/api/v1/nodes",
        headers=auth_headers,
        json={
            "name": node_name,
            "host": "10.8.0.13",
            "status": "offline",
            "cores": [{"core_type": "xray", "version": "test"}],
        },
    )
    assert node.status_code == 201
    node_id = node.json()["id"]

    inbound = client.post(
        "/api/v1/inbounds",
        headers=auth_headers,
        json={
            "node_id": node_id,
            "name": f"existing-vless-{suffix}",
            "protocol": "vless",
            "transport": "tcp",
            "tls_mode": "none",
            "port": 443,
            "settings": {},
        },
    )
    assert inbound.status_code == 201
    inbound_id = inbound.json()["id"]

    payload = {
        "users": [
            {
                "username": username,
                "proxies": {"vless": {"id": "uuid"}},
            }
        ]
    }

    apply = client.post(
        "/api/v1/import/marzban/apply",
        headers=auth_headers,
        json={
            "payload": payload,
            "default_node_name": node_name,
            "default_node_host": "10.8.0.13",
            "conflict_strategy": "skip",
            "create_missing_inbounds": False,
            "protocol_inbound_map": {"  VLESS  ": inbound_id},
        },
    )
    assert apply.status_code == 200
    result = apply.json()
    assert result["inbounds_created"] == 0
    assert result["assignments_created"] == 1
    assert result["subscriptions_created"] == 1
    assert all("No inbound available for protocol=vless" not in warning for warning in result["warnings"])


def test_apply_warns_for_unsupported_protocol_map_entries(client, auth_headers):
    suffix = _suffix()
    node_name = f"map-warning-node-{suffix}"

    node = client.post(
        "/api/v1/nodes",
        headers=auth_headers,
        json={
            "name": node_name,
            "host": "10.8.0.14",
            "status": "offline",
            "cores": [{"core_type": "xray", "version": "test"}],
        },
    )
    assert node.status_code == 201
    node_id = node.json()["id"]

    inbound = client.post(
        "/api/v1/inbounds",
        headers=auth_headers,
        json={
            "node_id": node_id,
            "name": f"warning-vless-{suffix}",
            "protocol": "vless",
            "transport": "tcp",
            "tls_mode": "none",
            "port": 36443,
            "settings": {},
        },
    )
    assert inbound.status_code == 201
    inbound_id = inbound.json()["id"]

    payload = {
        "users": [{"username": f"map-warning-user-{suffix}", "proxies": {"vless": {"id": "uuid"}}}],
        "inbounds": [],
    }

    apply = client.post(
        "/api/v1/import/marzban/apply",
        headers=auth_headers,
        json={
            "payload": payload,
            "default_node_name": node_name,
            "default_node_host": "10.8.0.14",
            "create_missing_inbounds": False,
            "protocol_inbound_map": {"badproto": inbound_id},
        },
    )
    assert apply.status_code == 200
    warnings = apply.json()["warnings"]
    assert any("unsupported protocol" in warning for warning in warnings)
