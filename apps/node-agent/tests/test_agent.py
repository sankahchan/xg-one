import hashlib
import hmac
import json
from datetime import UTC, datetime, timedelta

from fastapi.testclient import TestClient

from agent.main import app


def _sign(payload: dict, secret: str = "replace-signing-secret") -> str:
    data = json.dumps(payload, separators=(",", ":"), sort_keys=True)
    return hmac.new(secret.encode(), data.encode(), hashlib.sha256).hexdigest()


def test_state_endpoint():
    with TestClient(app) as client:
        response = client.get("/agent/state")
        assert response.status_code == 200
        assert response.json()["node_id"] == "node-local"


def test_apply_endpoint_accepts_valid_signature():
    with TestClient(app) as client:
        signed_payload = {
            "core": "xray",
            "bundle": {"core": "xray", "inbound": {"protocol": "vless"}},
        }
        signature = _sign(signed_payload)
        response = client.post(
            "/agent/apply",
            json={"signature": signature, "signed_payload": signed_payload},
        )
        assert response.status_code == 200
        assert response.json()["validation"]["ok"] is True


def test_apply_endpoint_rejects_bad_signature():
    with TestClient(app) as client:
        signed_payload = {
            "core": "xray",
            "bundle": {"core": "xray", "inbound": {"protocol": "vless"}},
        }
        response = client.post(
            "/agent/apply",
            json={"signature": "invalid", "signed_payload": signed_payload},
        )
        assert response.status_code == 401


def test_trust_state_and_rotation():
    with TestClient(app) as client:
        trust = client.get("/agent/trust")
        assert trust.status_code == 200
        current = trust.json()
        assert current["fingerprint"]

        rotation_payload = {
            "op": "rotate_cert",
            "node_id": current["node_id"],
            "expected_fingerprint": current["fingerprint"],
            "validity_days": 45,
            "issued_at": datetime.now(UTC).isoformat(),
            "expires_at": (datetime.now(UTC) + timedelta(minutes=5)).isoformat(),
            "nonce": "test-nonce",
        }
        signature = _sign(rotation_payload)
        rotated = client.post(
            "/agent/trust/rotate",
            json={"signature": signature, "signed_payload": rotation_payload},
        )
        assert rotated.status_code == 200
        rotated_payload = rotated.json()
        assert rotated_payload["fingerprint"] != current["fingerprint"]


def test_apply_rejects_pinned_fingerprint_mismatch():
    with TestClient(app) as client:
        trust = client.get("/agent/trust").json()
        signed_payload = {
            "core": "xray",
            "expected_fingerprint": "mismatch-fingerprint",
            "bundle": {"core": "xray", "inbound": {"protocol": "vless"}},
            "node_id": trust["node_id"],
        }
        signature = _sign(signed_payload)
        response = client.post(
            "/agent/apply",
            json={"signature": signature, "signed_payload": signed_payload},
        )
        assert response.status_code == 409
