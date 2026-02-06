from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.api.deps import require_permissions
from app.db.session import get_db
from app.models.entities import User
from app.schemas.common import Message, PaginatedResponse
from app.schemas.users import UserCreate, UserResponse, UserUpdate
from app.services.audit import write_audit

router = APIRouter(prefix="/users", tags=["users"])


@router.get("", response_model=PaginatedResponse[UserResponse])
def list_users(
    db: Session = Depends(get_db),
    _: str = Depends(require_permissions("users:read")),
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
    search: str | None = None,
) -> PaginatedResponse[UserResponse]:
    stmt = select(User)
    count_stmt = select(func.count()).select_from(User)
    if search:
        pattern = f"%{search}%"
        stmt = stmt.where(User.username.ilike(pattern))
        count_stmt = count_stmt.where(User.username.ilike(pattern))

    total = db.scalar(count_stmt) or 0
    items = db.scalars(stmt.order_by(User.created_at.desc()).offset(offset).limit(limit)).all()
    return PaginatedResponse(total=total, items=items)


@router.post("", response_model=UserResponse, status_code=status.HTTP_201_CREATED)
def create_user(
    payload: UserCreate,
    db: Session = Depends(get_db),
    admin=Depends(require_permissions("users:write")),
) -> UserResponse:
    existing = db.scalar(select(User).where(User.username == payload.username))
    if existing:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Username already exists")

    user = User(**payload.model_dump())
    db.add(user)
    db.flush()
    write_audit(db, admin.username, "create", "user", user.id, payload.model_dump())
    db.commit()
    db.refresh(user)
    return user


@router.patch("/{user_id}", response_model=UserResponse)
def update_user(
    user_id: str,
    payload: UserUpdate,
    db: Session = Depends(get_db),
    admin=Depends(require_permissions("users:write")),
) -> UserResponse:
    user = db.get(User, user_id)
    if not user:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found")

    changes = payload.model_dump(exclude_none=True)
    for key, value in changes.items():
        setattr(user, key, value)

    write_audit(db, admin.username, "update", "user", user.id, changes)
    db.commit()
    db.refresh(user)
    return user


@router.delete("/{user_id}", response_model=Message)
def delete_user(
    user_id: str,
    db: Session = Depends(get_db),
    admin=Depends(require_permissions("users:write")),
) -> Message:
    user = db.get(User, user_id)
    if not user:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found")

    db.delete(user)
    write_audit(db, admin.username, "delete", "user", user_id, {})
    db.commit()
    return Message(message="User deleted")
