from datetime import UTC, datetime, timedelta
import secrets
from urllib.parse import urlparse

import httpx

from app.core.config import get_settings
from app.services.signing import sign_payload


class NodeTrustError(RuntimeError):
    pass


def _agent_base_url(node_host: str) -> str:
    settings = get_settings()
    raw_host = node_host.strip()
    parsed = urlparse(raw_host if "://" in raw_host else f"{settings.agent_api_scheme}://{raw_host}")

    if not parsed.hostname:
        raise NodeTrustError(f"Invalid node host: {node_host}")

    scheme = parsed.scheme or settings.agent_api_scheme
    port = parsed.port or settings.agent_api_port
    path_prefix = parsed.path.rstrip("/") if parsed.path and parsed.path != "/" else ""
    return f"{scheme}://{parsed.hostname}:{port}{path_prefix}"


def build_rotation_payload(
    node_id: str,
    expected_fingerprint: str | None,
    validity_days: int,
) -> dict:
    now = datetime.now(UTC)
    expires_at = now + timedelta(minutes=5)
    return {
        "op": "rotate_cert",
        "node_id": node_id,
        "expected_fingerprint": expected_fingerprint,
        "validity_days": validity_days,
        "issued_at": now.isoformat(),
        "expires_at": expires_at.isoformat(),
        "nonce": secrets.token_urlsafe(12),
    }


def issue_rotation_token(
    node_id: str,
    expected_fingerprint: str | None,
    validity_days: int,
) -> dict:
    payload = build_rotation_payload(node_id, expected_fingerprint, validity_days)
    signature = sign_payload(payload)
    return {"signed_payload": payload, "signature": signature}


def fetch_agent_trust_state(node_host: str) -> dict:
    base = _agent_base_url(node_host)
    settings = get_settings()

    try:
        with httpx.Client(timeout=settings.agent_api_timeout_seconds) as client:
            response = client.get(f"{base}/agent/trust")
            response.raise_for_status()
            data = response.json()
    except Exception as exc:
        raise NodeTrustError(f"Unable to reach node trust endpoint: {exc}") from exc

    required = {"fingerprint", "not_after", "serial"}
    if not required.issubset(data):
        raise NodeTrustError("Agent trust response missing required fields")

    return data


def rotate_agent_certificate(
    node_id: str,
    node_host: str,
    expected_fingerprint: str | None,
    validity_days: int,
) -> dict:
    base = _agent_base_url(node_host)
    token_bundle = issue_rotation_token(node_id, expected_fingerprint, validity_days)
    settings = get_settings()

    try:
        with httpx.Client(timeout=settings.agent_api_timeout_seconds) as client:
            response = client.post(f"{base}/agent/trust/rotate", json=token_bundle)
            response.raise_for_status()
            agent_response = response.json()
    except Exception as exc:
        raise NodeTrustError(f"Agent certificate rotation failed: {exc}") from exc

    if "fingerprint" not in agent_response or "not_after" not in agent_response:
        raise NodeTrustError("Agent rotation response missing fingerprint metadata")

    return {
        "token_bundle": token_bundle,
        "agent_response": agent_response,
    }
