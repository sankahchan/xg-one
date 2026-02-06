from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.deps import require_permissions
from app.db.session import get_db
from app.models.entities import Profile
from app.schemas.profiles import ProfileCreate, ProfileResponse
from app.services.audit import write_audit

router = APIRouter(prefix="/profiles", tags=["profiles"])


@router.get("", response_model=list[ProfileResponse])
def list_profiles(
    db: Session = Depends(get_db),
    _: str = Depends(require_permissions("profiles:read")),
) -> list[ProfileResponse]:
    return db.scalars(select(Profile).order_by(Profile.created_at.desc())).all()


@router.post("", response_model=ProfileResponse, status_code=status.HTTP_201_CREATED)
def create_profile(
    payload: ProfileCreate,
    db: Session = Depends(get_db),
    admin=Depends(require_permissions("profiles:write")),
) -> ProfileResponse:
    existing = db.scalar(select(Profile).where(Profile.preset_key == payload.preset_key))
    if existing:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="preset_key already exists")

    profile = Profile(**payload.model_dump())
    db.add(profile)
    db.flush()
    write_audit(db, admin.username, "create", "profile", profile.id, payload.model_dump())
    db.commit()
    db.refresh(profile)
    return profile
