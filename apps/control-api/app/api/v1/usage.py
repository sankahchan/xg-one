from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.deps import require_permissions
from app.db.session import get_db
from app.models.entities import Inbound, UsageHourly
from app.schemas.usage import UsagePoint, UsageResponse

router = APIRouter(prefix="/usage", tags=["usage"])


@router.get("/users/{user_id}", response_model=UsageResponse)
def usage_by_user(
    user_id: str,
    db: Session = Depends(get_db),
    _: str = Depends(require_permissions("usage:read")),
) -> UsageResponse:
    rows = db.scalars(
        select(UsageHourly)
        .where(UsageHourly.user_id == user_id)
        .order_by(UsageHourly.timestamp.desc())
        .limit(168)
    ).all()
    return UsageResponse(
        subject_id=user_id,
        points=[UsagePoint(timestamp=r.timestamp, up_bytes=r.up_bytes, down_bytes=r.down_bytes) for r in rows],
    )


@router.get("/nodes/{node_id}", response_model=UsageResponse)
def usage_by_node(
    node_id: str,
    db: Session = Depends(get_db),
    _: str = Depends(require_permissions("usage:read")),
) -> UsageResponse:
    inbound_ids = db.scalars(select(Inbound.id).where(Inbound.node_id == node_id)).all()
    if not inbound_ids:
        raise HTTPException(status_code=404, detail="Node not found or no inbounds")

    rows = db.scalars(
        select(UsageHourly)
        .where(UsageHourly.inbound_id.in_(inbound_ids))
        .order_by(UsageHourly.timestamp.desc())
        .limit(168)
    ).all()
    return UsageResponse(
        subject_id=node_id,
        points=[UsagePoint(timestamp=r.timestamp, up_bytes=r.up_bytes, down_bytes=r.down_bytes) for r in rows],
    )
