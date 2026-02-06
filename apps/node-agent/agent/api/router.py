from datetime import UTC, datetime

from fastapi import APIRouter, HTTPException, status

from agent.api.schemas import (
    AgentApplyRequest,
    AgentStateResponse,
    AgentTrustRotateRequest,
    AgentTrustRotateResponse,
    AgentTrustStateResponse,
    EventReport,
    UsageReport,
)
from agent.core.config import get_settings
from agent.core.signing import verify_signature
from agent.core.state import state
from agent.services.adapters.registry import get_node_adapters
from agent.services.certs import get_certificate_info, rotate_certificate

router = APIRouter(prefix="/agent", tags=["agent"])


def _parse_utc_iso(raw: str) -> datetime:
    try:
        parsed = datetime.fromisoformat(raw)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid timestamp") from exc
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=UTC)
    return parsed.astimezone(UTC)


@router.get("/state", response_model=AgentStateResponse)
def get_state() -> AgentStateResponse:
    settings = get_settings()
    state.heartbeat()
    return AgentStateResponse(
        node_id=settings.node_id,
        node_name=settings.node_name,
        last_seen=state.last_seen,
        last_apply_status=state.last_apply_status,
        last_bundle_hash=state.last_bundle_hash,
        running_cores=list(get_node_adapters().keys()),
    )


@router.get("/trust", response_model=AgentTrustStateResponse)
def get_trust_state() -> AgentTrustStateResponse:
    settings = get_settings()
    trust = get_certificate_info()
    return AgentTrustStateResponse(
        node_id=settings.node_id,
        node_name=settings.node_name,
        fingerprint=trust["fingerprint"],
        serial=trust["serial"],
        not_before=trust["not_before"],
        not_after=trust["not_after"],
        certificate_pem=trust["certificate_pem"],
    )


@router.post("/trust/rotate", response_model=AgentTrustRotateResponse)
def rotate_trust(payload: AgentTrustRotateRequest) -> AgentTrustRotateResponse:
    if not verify_signature(payload.signed_payload, payload.signature):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid signature")

    settings = get_settings()
    operation = payload.signed_payload.get("op")
    if operation != "rotate_cert":
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Unsupported trust operation")

    if payload.signed_payload.get("node_id") != settings.node_id:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Node mismatch")

    expires_at = payload.signed_payload.get("expires_at")
    if not expires_at:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Missing expires_at")
    if _parse_utc_iso(expires_at) <= datetime.now(UTC):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Rotation token expired")

    current_trust = get_certificate_info()
    expected_fingerprint = payload.signed_payload.get("expected_fingerprint")
    if expected_fingerprint and expected_fingerprint != current_trust["fingerprint"]:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Pinned fingerprint mismatch. Manual reconciliation required.",
        )

    validity_days = int(payload.signed_payload.get("validity_days", settings.cert_validity_days))
    if validity_days < 1 or validity_days > 365:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="validity_days out of range")

    rotated = rotate_certificate(validity_days)
    rotated_at = datetime.now(UTC)
    state.events.append(
        {
            "event_type": "trust.rotate",
            "old_fingerprint": current_trust["fingerprint"],
            "new_fingerprint": rotated["fingerprint"],
            "rotated_at": rotated_at.isoformat(),
        }
    )

    return AgentTrustRotateResponse(
        node_id=settings.node_id,
        node_name=settings.node_name,
        fingerprint=rotated["fingerprint"],
        serial=rotated["serial"],
        not_before=rotated["not_before"],
        not_after=rotated["not_after"],
        certificate_pem=rotated["certificate_pem"],
        rotated_at=rotated_at,
    )


@router.post("/apply")
def apply_bundle(payload: AgentApplyRequest) -> dict:
    if not verify_signature(payload.signed_payload, payload.signature):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid signature")

    expected_fingerprint = payload.signed_payload.get("expected_fingerprint")
    if expected_fingerprint:
        current = get_certificate_info()["fingerprint"]
        if current != expected_fingerprint:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Agent certificate mismatch with pinned fingerprint",
            )

    core_type = payload.signed_payload.get("core")
    bundle = payload.signed_payload.get("bundle")
    adapters = get_node_adapters()
    adapter = adapters.get(core_type)
    if not adapter:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Unsupported core")

    validation = adapter.validate(bundle)
    if not validation["ok"]:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=validation["errors"])

    result = adapter.apply(bundle)
    state.apply_result(result["status"], result.get("bundle_hash"))
    state.events.append({"event_type": "apply", "detail": result})
    return {"validation": validation, "result": result}


@router.post("/report-usage")
def report_usage(payload: UsageReport) -> dict:
    state.usage_reports.append(payload.model_dump())
    state.heartbeat()
    return {"ok": True, "count": len(state.usage_reports)}


@router.post("/report-events")
def report_events(payload: EventReport) -> dict:
    state.events.append(payload.model_dump())
    state.heartbeat()
    return {"ok": True, "count": len(state.events)}
