from datetime import UTC, datetime

from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.security import decode_token
from app.db.session import get_db
from app.models.entities import Admin, AdminSession
from app.services.audit import write_audit
from app.services.rbac import get_admin_permission_keys

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/api/v1/auth/login")


def _is_expired(expires_at: datetime, now: datetime) -> bool:
    if expires_at.tzinfo is None:
        return expires_at <= now.replace(tzinfo=None)
    return expires_at <= now


def _minutes_since(moment: datetime, now: datetime) -> float:
    if moment.tzinfo is None:
        return (now.replace(tzinfo=None) - moment).total_seconds() / 60
    return (now - moment).total_seconds() / 60


def get_current_admin(
    token: str = Depends(oauth2_scheme),
    db: Session = Depends(get_db),
) -> Admin:
    try:
        payload = decode_token(token, expected_type="access")
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail=str(exc)) from exc

    username = payload.get("sub")
    admin = db.scalar(select(Admin).where(Admin.username == username))
    if not admin:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Admin not found")
    if not admin.is_active:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Admin is inactive")

    session_id = payload.get("sid")
    if session_id:
        settings = get_settings()
        session = db.scalar(
            select(AdminSession).where(
                AdminSession.id == session_id,
                AdminSession.admin_id == admin.id,
            )
        )
        now = datetime.now(UTC)
        if not session or session.revoked_at is not None or _is_expired(session.expires_at, now):
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Session is invalid")

        inactivity_limit = settings.session_inactivity_timeout_minutes
        inactive_minutes = _minutes_since(session.last_seen_at, now)
        if inactivity_limit > 0 and inactive_minutes > inactivity_limit:
            session.revoked_at = now
            write_audit(
                db,
                actor=admin.username,
                action="auth.session.timeout",
                object_type="admin_session",
                object_id=session.id,
                diff={"reason": "inactivity", "inactive_minutes": round(inactive_minutes, 2)},
            )
            db.commit()
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Session timed out due to inactivity",
            )

        # Heartbeat updates are throttled to avoid writing on every request.
        if inactive_minutes >= 1:
            session.last_seen_at = now
            db.commit()

    return admin


def require_permissions(*required_permissions: str):
    def dependency(
        admin: Admin = Depends(get_current_admin),
        db: Session = Depends(get_db),
    ) -> Admin:
        available_permissions = get_admin_permission_keys(db, admin.id)
        missing = [permission for permission in required_permissions if permission not in available_permissions]
        if missing:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Missing permissions: {', '.join(missing)}",
            )
        return admin

    return dependency
