from sqlalchemy import select

from app.models.entities import Profile
from conftest import TestingSessionLocal


def test_inbound_apply(client, auth_headers):
    node_resp = client.post(
        "/api/v1/nodes",
        headers=auth_headers,
        json={
            "name": "node-1",
            "host": "10.0.0.1",
            "status": "online",
            "capabilities": {},
            "cores": [{"core_type": "xray", "version": "1.8.24"}],
        },
    )
    assert node_resp.status_code == 201
    node_id = node_resp.json()["id"]

    inbound_resp = client.post(
        "/api/v1/inbounds",
        headers=auth_headers,
        json={
            "node_id": node_id,
            "name": "main-vless",
            "protocol": "vless",
            "transport": "tcp",
            "tls_mode": "reality",
            "port": 443,
            "settings": {},
        },
    )
    assert inbound_resp.status_code == 201

    inbound_id = inbound_resp.json()["id"]
    apply_resp = client.post(f"/api/v1/inbounds/{inbound_id}/apply?core_type=xray", headers=auth_headers)
    assert apply_resp.status_code == 200
    assert apply_resp.json()["validation"]["ok"] is True


def test_inbound_apply_auto_selects_singbox(client, auth_headers):
    with TestingSessionLocal() as db:
        existing = db.scalar(
            select(Profile).where(Profile.protocol == "wireguard", Profile.core_type == "singbox")
        )
        if not existing:
            db.add(
                Profile(
                    name="WireGuard",
                    core_type="singbox",
                    protocol="wireguard",
                    preset_key="wireguard-default",
                    capabilities={"transport": ["udp"], "tls": ["none"]},
                    template={"mtu": 1420},
                )
            )
            db.commit()

    node_resp = client.post(
        "/api/v1/nodes",
        headers=auth_headers,
        json={
            "name": "node-auto",
            "host": "10.0.0.2",
            "status": "online",
            "capabilities": {},
            "cores": [
                {"core_type": "xray", "version": "1.8.24"},
                {"core_type": "singbox", "version": "1.10.2"},
            ],
        },
    )
    assert node_resp.status_code == 201
    node_id = node_resp.json()["id"]

    inbound_resp = client.post(
        "/api/v1/inbounds",
        headers=auth_headers,
        json={
            "node_id": node_id,
            "name": "wg-main",
            "protocol": "wireguard",
            "transport": "udp",
            "tls_mode": "none",
            "port": 51820,
            "settings": {},
        },
    )
    assert inbound_resp.status_code == 201

    inbound_id = inbound_resp.json()["id"]
    apply_resp = client.post(f"/api/v1/inbounds/{inbound_id}/apply?core_type=auto", headers=auth_headers)
    assert apply_resp.status_code == 200
    assert apply_resp.json()["apply_result"]["core"] == "singbox"


def test_inbound_apply_rejects_core_not_installed_on_node(client, auth_headers):
    node_resp = client.post(
        "/api/v1/nodes",
        headers=auth_headers,
        json={
            "name": "node-singbox-only",
            "host": "10.0.0.4",
            "status": "online",
            "capabilities": {},
            "cores": [{"core_type": "singbox", "version": "1.10.2"}],
        },
    )
    assert node_resp.status_code == 201
    node_id = node_resp.json()["id"]

    inbound_resp = client.post(
        "/api/v1/inbounds",
        headers=auth_headers,
        json={
            "node_id": node_id,
            "name": "vless-main",
            "protocol": "vless",
            "transport": "tcp",
            "tls_mode": "reality",
            "port": 24443,
            "settings": {},
        },
    )
    assert inbound_resp.status_code == 201

    inbound_id = inbound_resp.json()["id"]
    apply_resp = client.post(f"/api/v1/inbounds/{inbound_id}/apply?core_type=xray", headers=auth_headers)
    assert apply_resp.status_code == 400
    assert "not installed on node" in apply_resp.json()["detail"]
