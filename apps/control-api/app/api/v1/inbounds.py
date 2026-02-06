from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.deps import require_permissions
from app.db.session import get_db
from app.models.entities import Inbound, Node, Profile, User, UserAssignment
from app.schemas.common import Message
from app.schemas.inbounds import InboundCreate, InboundResponse, InboundUpdate
from app.services.adapters.registry import get_adapters
from app.services.audit import write_audit
from app.services.signing import sign_payload

router = APIRouter(prefix="/inbounds", tags=["inbounds"])


@router.get("", response_model=list[InboundResponse])
def list_inbounds(
    db: Session = Depends(get_db),
    _: str = Depends(require_permissions("inbounds:read")),
) -> list[InboundResponse]:
    return db.scalars(select(Inbound).order_by(Inbound.created_at.desc())).all()


@router.post("", response_model=InboundResponse, status_code=status.HTTP_201_CREATED)
def create_inbound(
    payload: InboundCreate,
    db: Session = Depends(get_db),
    admin=Depends(require_permissions("inbounds:write")),
) -> InboundResponse:
    node = db.get(Node, payload.node_id)
    if not node:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Node not found")

    inbound = Inbound(**payload.model_dump())
    db.add(inbound)
    db.flush()
    write_audit(db, admin.username, "create", "inbound", inbound.id, payload.model_dump())
    db.commit()
    db.refresh(inbound)
    return inbound


@router.patch("/{inbound_id}", response_model=InboundResponse)
def update_inbound(
    inbound_id: str,
    payload: InboundUpdate,
    db: Session = Depends(get_db),
    admin=Depends(require_permissions("inbounds:write")),
) -> InboundResponse:
    inbound = db.get(Inbound, inbound_id)
    if not inbound:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Inbound not found")

    changes = payload.model_dump(exclude_none=True)
    for key, value in changes.items():
        setattr(inbound, key, value)

    write_audit(db, admin.username, "update", "inbound", inbound_id, changes)
    db.commit()
    db.refresh(inbound)
    return inbound


@router.post("/{inbound_id}/apply")
def apply_inbound(
    inbound_id: str,
    core_type: str = Query("auto"),
    db: Session = Depends(get_db),
    admin=Depends(require_permissions("inbounds:apply")),
) -> dict:
    inbound = db.get(Inbound, inbound_id)
    if not inbound:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Inbound not found")
    node = db.get(Node, inbound.node_id)
    if not node:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Node not found")

    adapters = get_adapters()
    requested_core = core_type.lower().strip()

    if requested_core == "auto":
        preference_map = {
            "wireguard": ["singbox"],
            "hysteria2": ["singbox"],
            "tuic": ["singbox"],
            "socks": ["singbox", "xray"],
            "http": ["singbox", "xray"],
            "dokodemo-door": ["xray"],
            "vless": ["xray", "singbox", "v2ray"],
            "vmess": ["xray", "singbox", "v2ray"],
            "trojan": ["xray", "singbox"],
            "shadowsocks": ["xray", "singbox"],
        }

        node_cores = {core.core_type for core in node.cores}
        available_cores = {core for core in node_cores if core in adapters}
        if not available_cores:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="No compatible core installed on node",
            )

        profile_cores = set(
            db.scalars(
                select(Profile.core_type)
                .where(Profile.protocol == inbound.protocol)
                .distinct()
            ).all()
        )
        candidates = [core for core in available_cores if core in profile_cores]
        if not candidates:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"No profile for protocol={inbound.protocol} on available cores",
            )

        preferred = preference_map.get(inbound.protocol, [])
        selected_core = next((core for core in preferred if core in candidates), None)
        core_type = selected_core or sorted(candidates)[0]
    else:
        core_type = requested_core
        installed_cores = {core.core_type for core in node.cores}
        if core_type not in installed_cores:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Core {core_type} is not installed on node",
            )

    adapter = adapters.get(core_type)
    if not adapter:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Unsupported core")

    profile = db.scalar(
        select(Profile).where(Profile.protocol == inbound.protocol, Profile.core_type == core_type)
    )
    if not profile:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"No profile for protocol={inbound.protocol} core={core_type}",
        )

    assignments = db.scalars(
        select(UserAssignment).where(UserAssignment.inbound_id == inbound_id, UserAssignment.deleted_at.is_(None))
    ).all()
    users = [
        user
        for user in (
            db.get(User, assignment.user_id)
            for assignment in assignments
        )
        if user is not None and user.status == "active"
    ]

    bundle = adapter.render_config(
        profile=profile.template,
        inbound={
            "id": inbound.id,
            "protocol": inbound.protocol,
            "transport": inbound.transport,
            "tls_mode": inbound.tls_mode,
            "port": inbound.port,
            "settings": inbound.settings,
        },
        users=[{"id": user.id, "username": user.username} for user in users],
    )

    validation = adapter.validate_config(bundle)
    if not validation["ok"]:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=validation["errors"])

    apply_result = adapter.apply(bundle)
    signed_payload = {
        "inbound_id": inbound.id,
        "node_id": node.id,
        "core": core_type,
        "expected_fingerprint": node.cert_fingerprint,
        "bundle": bundle,
        "apply_result": apply_result,
    }
    signature = sign_payload(signed_payload)

    write_audit(
        db,
        admin.username,
        "apply",
        "inbound",
        inbound.id,
        {"core": core_type, "status": apply_result["status"]},
    )
    db.commit()

    return {
        "validation": validation,
        "apply_result": apply_result,
        "signature": signature,
        "signed_payload": signed_payload,
    }


@router.delete("/{inbound_id}", response_model=Message)
def delete_inbound(
    inbound_id: str,
    db: Session = Depends(get_db),
    admin=Depends(require_permissions("inbounds:write")),
) -> Message:
    inbound = db.get(Inbound, inbound_id)
    if not inbound:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Inbound not found")

    db.delete(inbound)
    write_audit(db, admin.username, "delete", "inbound", inbound_id, {})
    db.commit()
    return Message(message="Inbound deleted")
