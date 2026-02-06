from datetime import UTC, datetime
import secrets

from fastapi import APIRouter, Depends, HTTPException, Query, status
from fastapi.responses import PlainTextResponse
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.deps import require_permissions
from app.db.session import get_db
from app.models.entities import Subscription, User
from app.schemas.common import Message
from app.schemas.subscriptions import (
    SubscriptionAdminResponse,
    SubscriptionCreate,
    SubscriptionResponse,
    SubscriptionViewResponse,
)
from app.services.audit import write_audit
from app.services.subscription import build_subscription_urls

router = APIRouter(prefix="/subscriptions", tags=["subscriptions"])


def _new_token() -> str:
    return secrets.token_urlsafe(36)


@router.post("", response_model=SubscriptionResponse, status_code=status.HTTP_201_CREATED)
def create_or_rotate_subscription(
    payload: SubscriptionCreate,
    db: Session = Depends(get_db),
    admin=Depends(require_permissions("subscriptions:write")),
) -> SubscriptionResponse:
    user = db.get(User, payload.user_id)
    if not user:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found")

    sub = db.scalar(select(Subscription).where(Subscription.user_id == payload.user_id))
    if sub:
        sub.token = _new_token()
        sub.formats_enabled = payload.formats_enabled
        sub.revoked_at = None
        action = "rotate"
    else:
        sub = Subscription(
            user_id=payload.user_id,
            token=_new_token(),
            formats_enabled=payload.formats_enabled,
        )
        db.add(sub)
        action = "create"

    write_audit(
        db,
        admin.username,
        action,
        "subscription",
        sub.user_id,
        {"formats": payload.formats_enabled},
    )
    db.commit()
    db.refresh(sub)
    return sub


@router.get("", response_model=list[SubscriptionAdminResponse])
def list_subscriptions(
    include_revoked: bool = Query(default=True),
    db: Session = Depends(get_db),
    _=Depends(require_permissions("subscriptions:read")),
) -> list[SubscriptionAdminResponse]:
    stmt = select(Subscription, User.username).join(User, Subscription.user_id == User.id)
    if not include_revoked:
        stmt = stmt.where(Subscription.revoked_at.is_(None))
    stmt = stmt.order_by(Subscription.updated_at.desc())

    rows = db.execute(stmt).all()
    return [
        SubscriptionAdminResponse(
            id=sub.id,
            user_id=sub.user_id,
            username=username,
            token=sub.token,
            formats_enabled=sub.formats_enabled,
            revoked_at=sub.revoked_at,
            updated_at=sub.updated_at,
            urls=build_subscription_urls(sub.token, sub.formats_enabled),
        )
        for sub, username in rows
    ]


@router.post("/{user_id}/revoke", response_model=Message)
def revoke_subscription(
    user_id: str,
    db: Session = Depends(get_db),
    admin=Depends(require_permissions("subscriptions:write")),
) -> Message:
    sub = db.scalar(select(Subscription).where(Subscription.user_id == user_id))
    if not sub:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Subscription not found")

    sub.revoked_at = datetime.now(UTC)
    write_audit(db, admin.username, "revoke", "subscription", sub.user_id, {})
    db.commit()
    return Message(message="Subscription revoked")


@router.get("/{token}", response_model=SubscriptionViewResponse)
def get_subscription(
    token: str,
    format: str | None = Query(default=None),
    db: Session = Depends(get_db),
):
    sub = db.scalar(select(Subscription).where(Subscription.token == token))
    if not sub or sub.revoked_at is not None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Subscription not found")

    urls = build_subscription_urls(sub.token, sub.formats_enabled)
    if format:
        selected = [url for url in urls if f"format={format}" in url]
        if not selected:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Format not enabled")
        return PlainTextResponse(content="\n".join(selected))

    return SubscriptionViewResponse(user_id=sub.user_id, urls=urls)
