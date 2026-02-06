from datetime import UTC, datetime

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.api.deps import require_permissions
from app.db.session import get_db
from app.models.entities import Core, Node
from app.schemas.common import Message
from app.schemas.nodes import (
    NodeCreate,
    NodeResponse,
    NodeTrustRotateRequest,
    NodeTrustRotateResponse,
    NodeTrustRotationTokenResponse,
    NodeTrustStateResponse,
    NodeUpdate,
)
from app.services.audit import write_audit
from app.services.node_trust import (
    NodeTrustError,
    fetch_agent_trust_state,
    issue_rotation_token,
    rotate_agent_certificate,
)
from app.tasks.reconcile import queue_node_sync

router = APIRouter(prefix="/nodes", tags=["nodes"])


def _parse_rotated_at(node: Node) -> datetime | None:
    cert_meta = (node.capabilities or {}).get("cert", {})
    raw = cert_meta.get("rotated_at")
    if not isinstance(raw, str):
        return None
    try:
        parsed = datetime.fromisoformat(raw)
    except ValueError:
        return None
    if parsed.tzinfo is None:
        return parsed.replace(tzinfo=UTC)
    return parsed.astimezone(UTC)


@router.get("", response_model=list[NodeResponse])
def list_nodes(
    db: Session = Depends(get_db),
    _: str = Depends(require_permissions("nodes:read")),
) -> list[NodeResponse]:
    return db.scalars(select(Node).options(selectinload(Node.cores)).order_by(Node.created_at.desc())).all()


@router.post("", response_model=NodeResponse, status_code=status.HTTP_201_CREATED)
def create_node(
    payload: NodeCreate,
    db: Session = Depends(get_db),
    admin=Depends(require_permissions("nodes:write")),
) -> NodeResponse:
    existing = db.scalar(select(Node).where(Node.name == payload.name))
    if existing:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Node already exists")

    node_data = payload.model_dump(exclude={"cores"})
    node = Node(**node_data)
    db.add(node)
    db.flush()

    for core in payload.cores:
        db.add(Core(node_id=node.id, core_type=core.core_type, version=core.version))

    write_audit(db, admin.username, "create", "node", node.id, payload.model_dump())
    db.commit()
    db.refresh(node)
    return node


@router.patch("/{node_id}", response_model=NodeResponse)
def update_node(
    node_id: str,
    payload: NodeUpdate,
    db: Session = Depends(get_db),
    admin=Depends(require_permissions("nodes:write")),
) -> NodeResponse:
    node = db.scalar(select(Node).where(Node.id == node_id).options(selectinload(Node.cores)))
    if not node:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Node not found")

    changes = payload.model_dump(exclude_none=True)
    for key, value in changes.items():
        setattr(node, key, value)
    if node.status == "online":
        node.last_seen = datetime.now(UTC)

    write_audit(db, admin.username, "update", "node", node_id, changes)
    db.commit()
    db.refresh(node)
    return node


@router.post("/{node_id}/sync", response_model=Message)
def sync_node(
    node_id: str,
    db: Session = Depends(get_db),
    admin=Depends(require_permissions("nodes:sync")),
) -> Message:
    node = db.get(Node, node_id)
    if not node:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Node not found")

    queue_node_sync(node_id)
    write_audit(db, admin.username, "sync", "node", node_id, {"queued": True})
    db.commit()
    return Message(message="Node sync queued")


@router.get("/{node_id}/trust", response_model=NodeTrustStateResponse)
def node_trust_state(
    node_id: str,
    db: Session = Depends(get_db),
    _: str = Depends(require_permissions("nodes:read")),
) -> NodeTrustStateResponse:
    node = db.get(Node, node_id)
    if not node:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Node not found")

    baseline = {
        "node_id": node.id,
        "node_name": node.name,
        "pinned_fingerprint": node.cert_fingerprint,
        "last_rotated_at": _parse_rotated_at(node),
    }

    try:
        agent_state = fetch_agent_trust_state(node.host)
    except NodeTrustError as exc:
        return NodeTrustStateResponse(
            **baseline,
            agent_reachable=False,
            message=str(exc),
        )

    return NodeTrustStateResponse(
        **baseline,
        agent_reachable=True,
        agent_fingerprint=agent_state.get("fingerprint"),
        agent_serial=agent_state.get("serial"),
        agent_not_after=agent_state.get("not_after"),
    )


@router.post("/{node_id}/trust/rotation-token", response_model=NodeTrustRotationTokenResponse)
def node_trust_rotation_token(
    node_id: str,
    payload: NodeTrustRotateRequest,
    db: Session = Depends(get_db),
    admin=Depends(require_permissions("nodes:trust:rotate")),
) -> NodeTrustRotationTokenResponse:
    node = db.get(Node, node_id)
    if not node:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Node not found")

    token_bundle = issue_rotation_token(
        node_id=node.id,
        expected_fingerprint=node.cert_fingerprint,
        validity_days=payload.validity_days,
    )
    write_audit(
        db,
        admin.username,
        "issue_rotation_token",
        "node",
        node.id,
        {"validity_days": payload.validity_days},
    )
    db.commit()

    return NodeTrustRotationTokenResponse(node_id=node.id, **token_bundle)


@router.post("/{node_id}/trust/rotate", response_model=NodeTrustRotateResponse)
def rotate_node_trust(
    node_id: str,
    payload: NodeTrustRotateRequest,
    db: Session = Depends(get_db),
    admin=Depends(require_permissions("nodes:trust:rotate")),
) -> NodeTrustRotateResponse:
    node = db.get(Node, node_id)
    if not node:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Node not found")

    previous_fingerprint = node.cert_fingerprint
    try:
        rotation_result = rotate_agent_certificate(
            node_id=node.id,
            node_host=node.host,
            expected_fingerprint=node.cert_fingerprint,
            validity_days=payload.validity_days,
        )
    except NodeTrustError as exc:
        raise HTTPException(status_code=status.HTTP_502_BAD_GATEWAY, detail=str(exc)) from exc

    agent = rotation_result["agent_response"]
    rotated_at = datetime.now(UTC)
    node.cert_fingerprint = agent["fingerprint"]
    node.last_seen = rotated_at

    cert_meta = {
        "fingerprint": agent["fingerprint"],
        "serial": agent.get("serial"),
        "not_before": agent.get("not_before"),
        "not_after": agent.get("not_after"),
        "rotated_at": rotated_at.isoformat(),
    }
    node.capabilities = {**(node.capabilities or {}), "cert": cert_meta}

    write_audit(
        db,
        admin.username,
        "rotate_cert",
        "node",
        node.id,
        {
            "previous_fingerprint": previous_fingerprint,
            "new_fingerprint": node.cert_fingerprint,
            "validity_days": payload.validity_days,
        },
    )
    db.commit()

    return NodeTrustRotateResponse(
        node_id=node.id,
        previous_fingerprint=previous_fingerprint,
        new_fingerprint=node.cert_fingerprint,
        agent_serial=agent["serial"],
        agent_not_after=agent["not_after"],
        rotated_at=rotated_at,
    )
