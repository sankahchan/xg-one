from datetime import UTC, datetime


def _create_node(client, headers):
    unique_name = f"trust-node-{datetime.now(UTC).timestamp()}"
    response = client.post(
        "/api/v1/nodes",
        headers=headers,
        json={
            "name": unique_name,
            "host": "127.0.0.1",
            "status": "online",
            "capabilities": {},
            "cores": [{"core_type": "xray", "version": "1.8.24"}],
        },
    )
    assert response.status_code == 201
    return response.json()["id"]


def test_node_trust_state(client, auth_headers, monkeypatch):
    node_id = _create_node(client, auth_headers)

    monkeypatch.setattr(
        "app.api.v1.nodes.fetch_agent_trust_state",
        lambda _host: {
            "fingerprint": "abc123",
            "serial": "99",
            "not_after": "2030-01-01T00:00:00+00:00",
        },
    )

    response = client.get(f"/api/v1/nodes/{node_id}/trust", headers=auth_headers)
    assert response.status_code == 200
    body = response.json()
    assert body["agent_reachable"] is True
    assert body["agent_fingerprint"] == "abc123"


def test_node_trust_rotation_token(client, auth_headers):
    node_id = _create_node(client, auth_headers)

    response = client.post(
        f"/api/v1/nodes/{node_id}/trust/rotation-token",
        headers=auth_headers,
        json={"validity_days": 45},
    )
    assert response.status_code == 200
    payload = response.json()
    assert payload["signature"]
    assert payload["signed_payload"]["node_id"] == node_id
    assert payload["signed_payload"]["op"] == "rotate_cert"


def test_node_trust_rotate(client, auth_headers, monkeypatch):
    node_id = _create_node(client, auth_headers)

    rotated_at = datetime.now(UTC).isoformat()

    monkeypatch.setattr(
        "app.api.v1.nodes.rotate_agent_certificate",
        lambda **_kwargs: {
            "token_bundle": {"signature": "sig", "signed_payload": {}},
            "agent_response": {
                "fingerprint": "new-fingerprint",
                "serial": "101",
                "not_before": "2026-02-04T00:00:00+00:00",
                "not_after": "2026-04-04T00:00:00+00:00",
                "rotated_at": rotated_at,
            },
        },
    )

    response = client.post(
        f"/api/v1/nodes/{node_id}/trust/rotate",
        headers=auth_headers,
        json={"validity_days": 60},
    )
    assert response.status_code == 200
    body = response.json()
    assert body["new_fingerprint"] == "new-fingerprint"

    listed = client.get("/api/v1/nodes", headers=auth_headers)
    assert listed.status_code == 200
    node = [item for item in listed.json() if item["id"] == node_id][0]
    assert node["cert_fingerprint"] == "new-fingerprint"
