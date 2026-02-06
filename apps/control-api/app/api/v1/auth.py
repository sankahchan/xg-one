from datetime import UTC, datetime, timedelta
from uuid import uuid4

from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.deps import get_current_admin, oauth2_scheme
from app.core.config import get_settings
from app.core.security import (
    create_access_token,
    create_refresh_token,
    decode_token,
    verify_password,
    verify_totp,
)
from app.db.session import get_db
from app.models.entities import Admin, AdminSession
from app.schemas.auth import (
    AdminSessionResponse,
    AuthMeResponse,
    AuthStatusResponse,
    LoginRequest,
    LogoutResponse,
    RevokeAllSessionsRequest,
    RevokeAllSessionsResponse,
    TOTPVerifyRequest,
    TokenRefreshRequest,
    TokenResponse,
)
from app.services.audit import write_audit
from app.services.rbac import get_admin_permission_keys, get_admin_role_names

router = APIRouter(prefix="/auth", tags=["auth"])


def _is_expired(expires_at: datetime, now: datetime) -> bool:
    if expires_at.tzinfo is None:
        return expires_at <= now.replace(tzinfo=None)
    return expires_at <= now


def _session_to_response(session: AdminSession, current_session_id: str | None) -> AdminSessionResponse:
    return AdminSessionResponse(
        id=session.id,
        user_agent=session.user_agent,
        ip_address=session.ip_address,
        created_at=session.created_at.isoformat(),
        last_seen_at=session.last_seen_at.isoformat(),
        expires_at=session.expires_at.isoformat(),
        revoked_at=session.revoked_at.isoformat() if session.revoked_at else None,
        is_current=session.id == current_session_id,
    )


@router.post("/login", response_model=TokenResponse)
def login(
    payload: LoginRequest,
    request: Request,
    db: Session = Depends(get_db),
) -> TokenResponse:
    admin = db.scalar(select(Admin).where(Admin.username == payload.username))
    if not admin or not verify_password(payload.password, admin.password_hash):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid credentials")
    if not admin.is_active:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Admin is inactive")

    if admin.totp_secret:
        if not payload.otp or not verify_totp(admin.totp_secret, payload.otp):
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid TOTP")

    now = datetime.now(UTC)
    settings = get_settings()
    refresh_jti = uuid4().hex
    admin_session = AdminSession(
        admin_id=admin.id,
        refresh_jti=refresh_jti,
        user_agent=request.headers.get("user-agent"),
        ip_address=request.client.host if request.client else None,
        last_seen_at=now,
        expires_at=now + timedelta(minutes=settings.refresh_token_expire_minutes),
    )
    db.add(admin_session)
    write_audit(
        db,
        actor=admin.username,
        action="auth.session.login",
        object_type="admin_session",
        object_id=admin_session.id,
        diff={
            "ip_address": admin_session.ip_address,
            "user_agent": admin_session.user_agent,
            "expires_at": admin_session.expires_at.isoformat(),
        },
    )
    db.commit()
    db.refresh(admin_session)

    return TokenResponse(
        access_token=create_access_token(admin.username, session_id=admin_session.id),
        refresh_token=create_refresh_token(admin.username, refresh_jti=refresh_jti, session_id=admin_session.id),
    )


@router.post("/refresh", response_model=TokenResponse)
def refresh_token(
    payload: TokenRefreshRequest,
    request: Request,
    db: Session = Depends(get_db),
) -> TokenResponse:
    try:
        token_payload = decode_token(payload.refresh_token, expected_type="refresh")
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail=str(exc)) from exc

    username = token_payload.get("sub")
    session_id = token_payload.get("sid")
    refresh_jti = token_payload.get("jti")
    if not username or not session_id or not refresh_jti:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid session token")

    admin = db.scalar(select(Admin).where(Admin.username == username))
    if not admin or not admin.is_active:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Admin not found")

    admin_session = db.scalar(
        select(AdminSession).where(
            AdminSession.id == session_id,
            AdminSession.admin_id == admin.id,
            AdminSession.refresh_jti == refresh_jti,
        )
    )
    now = datetime.now(UTC)
    if not admin_session or admin_session.revoked_at is not None or _is_expired(admin_session.expires_at, now):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Session is invalid")

    settings = get_settings()
    next_refresh_jti = uuid4().hex
    admin_session.refresh_jti = next_refresh_jti
    admin_session.last_seen_at = now
    admin_session.expires_at = now + timedelta(minutes=settings.refresh_token_expire_minutes)
    admin_session.user_agent = request.headers.get("user-agent") or admin_session.user_agent
    admin_session.ip_address = (request.client.host if request.client else None) or admin_session.ip_address
    write_audit(
        db,
        actor=admin.username,
        action="auth.session.refresh",
        object_type="admin_session",
        object_id=admin_session.id,
        diff={"expires_at": admin_session.expires_at.isoformat()},
    )
    db.commit()

    return TokenResponse(
        access_token=create_access_token(username, session_id=admin_session.id),
        refresh_token=create_refresh_token(
            username,
            refresh_jti=next_refresh_jti,
            session_id=admin_session.id,
        ),
    )


@router.post("/totp/verify", response_model=AuthStatusResponse)
def verify_admin_totp(
    payload: TOTPVerifyRequest,
    admin: Admin = Depends(get_current_admin),
) -> AuthStatusResponse:
    if not admin.totp_secret:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="TOTP is not configured")
    if not verify_totp(admin.totp_secret, payload.otp):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid TOTP")
    return AuthStatusResponse(username=admin.username, totp_enabled=True)


@router.get("/me", response_model=AuthMeResponse)
def auth_me(
    admin: Admin = Depends(get_current_admin),
    db: Session = Depends(get_db),
) -> AuthMeResponse:
    role_names = sorted(get_admin_role_names(db, admin.id))
    permission_keys = sorted(get_admin_permission_keys(db, admin.id))
    return AuthMeResponse(
        id=admin.id,
        username=admin.username,
        is_active=admin.is_active,
        roles=role_names,
        permissions=permission_keys,
    )


@router.get("/sessions", response_model=list[AdminSessionResponse])
def auth_sessions(
    admin: Admin = Depends(get_current_admin),
    token: str = Depends(oauth2_scheme),
    db: Session = Depends(get_db),
    include_revoked: bool = True,
    limit: int = 100,
) -> list[AdminSessionResponse]:
    try:
        access_payload = decode_token(token, expected_type="access")
    except ValueError:
        access_payload = {}
    current_session_id = access_payload.get("sid")

    query = select(AdminSession).where(AdminSession.admin_id == admin.id)
    if not include_revoked:
        query = query.where(AdminSession.revoked_at.is_(None))
    sessions = db.scalars(query.order_by(AdminSession.created_at.desc()).limit(limit)).all()
    return [_session_to_response(session, current_session_id) for session in sessions]


@router.post("/sessions/{session_id}/revoke", response_model=LogoutResponse)
def revoke_session(
    session_id: str,
    admin: Admin = Depends(get_current_admin),
    db: Session = Depends(get_db),
) -> LogoutResponse:
    session = db.scalar(
        select(AdminSession).where(
            AdminSession.id == session_id,
            AdminSession.admin_id == admin.id,
        )
    )
    if not session:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Session not found")

    if session.revoked_at is None:
        session.revoked_at = datetime.now(UTC)
        write_audit(
            db,
            actor=admin.username,
            action="auth.session.revoke",
            object_type="admin_session",
            object_id=session.id,
            diff={},
        )
        db.commit()

    return LogoutResponse(message="Session revoked")


@router.post("/logout", response_model=LogoutResponse)
def logout(payload: TokenRefreshRequest, db: Session = Depends(get_db)) -> LogoutResponse:
    try:
        token_payload = decode_token(payload.refresh_token, expected_type="refresh")
    except ValueError:
        return LogoutResponse(message="Session revoked")

    session_id = token_payload.get("sid")
    refresh_jti = token_payload.get("jti")
    if not session_id or not refresh_jti:
        return LogoutResponse(message="Session revoked")

    session = db.scalar(
        select(AdminSession).where(
            AdminSession.id == session_id,
            AdminSession.refresh_jti == refresh_jti,
        )
    )
    if session and session.revoked_at is None:
        session.revoked_at = datetime.now(UTC)
        write_audit(
            db,
            actor=token_payload.get("sub", "unknown"),
            action="auth.session.logout",
            object_type="admin_session",
            object_id=session.id,
            diff={},
        )
        db.commit()

    return LogoutResponse(message="Session revoked")


@router.post("/sessions/revoke-all", response_model=RevokeAllSessionsResponse)
def revoke_all_sessions(
    payload: RevokeAllSessionsRequest,
    admin: Admin = Depends(get_current_admin),
    token: str = Depends(oauth2_scheme),
    db: Session = Depends(get_db),
) -> RevokeAllSessionsResponse:
    try:
        access_payload = decode_token(token, expected_type="access")
    except ValueError:
        access_payload = {}
    current_session_id = access_payload.get("sid")

    sessions = db.scalars(
        select(AdminSession).where(
            AdminSession.admin_id == admin.id,
            AdminSession.revoked_at.is_(None),
        )
    ).all()
    now = datetime.now(UTC)
    revoked_count = 0
    for session in sessions:
        if payload.keep_current and current_session_id and session.id == current_session_id:
            continue
        session.revoked_at = now
        revoked_count += 1

    write_audit(
        db,
        actor=admin.username,
        action="auth.session.revoke_all",
        object_type="admin",
        object_id=admin.id,
        diff={"revoked_count": revoked_count, "keep_current": payload.keep_current},
    )
    db.commit()

    return RevokeAllSessionsResponse(
        revoked_count=revoked_count,
        message="Sessions revoked",
    )
