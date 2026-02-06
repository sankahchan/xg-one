from datetime import UTC, datetime, timedelta
from typing import Any

import pyotp
from jose import JWTError, jwt
from passlib.context import CryptContext

from app.core.config import get_settings

pwd_context = CryptContext(schemes=["pbkdf2_sha256"], deprecated="auto")


def verify_password(plain_password: str, hashed_password: str) -> bool:
    return pwd_context.verify(plain_password, hashed_password)


def get_password_hash(password: str) -> str:
    return pwd_context.hash(password)


def _create_token(
    subject: str,
    token_type: str,
    expires_delta: timedelta,
    extra_claims: dict[str, Any] | None = None,
) -> str:
    settings = get_settings()
    expire = datetime.now(UTC) + expires_delta
    payload = {"sub": subject, "type": token_type, "exp": expire, "iat": datetime.now(UTC)}
    if extra_claims:
        payload.update(extra_claims)
    return jwt.encode(payload, settings.secret_key, algorithm=settings.algorithm)


def create_access_token(subject: str, session_id: str | None = None) -> str:
    settings = get_settings()
    extra_claims: dict[str, Any] = {}
    if session_id:
        extra_claims["sid"] = session_id
    return _create_token(
        subject,
        "access",
        timedelta(minutes=settings.access_token_expire_minutes),
        extra_claims=extra_claims or None,
    )


def create_refresh_token(subject: str, refresh_jti: str | None = None, session_id: str | None = None) -> str:
    settings = get_settings()
    extra_claims: dict[str, Any] = {}
    if refresh_jti:
        extra_claims["jti"] = refresh_jti
    if session_id:
        extra_claims["sid"] = session_id
    return _create_token(
        subject,
        "refresh",
        timedelta(minutes=settings.refresh_token_expire_minutes),
        extra_claims=extra_claims or None,
    )


def decode_token(token: str, expected_type: str) -> dict[str, Any]:
    settings = get_settings()
    try:
        payload = jwt.decode(token, settings.secret_key, algorithms=[settings.algorithm])
    except JWTError as exc:
        raise ValueError("Invalid token") from exc
    if payload.get("type") != expected_type:
        raise ValueError("Invalid token type")
    return payload


def generate_totp_secret() -> str:
    return pyotp.random_base32()


def verify_totp(secret: str, otp: str) -> bool:
    return pyotp.TOTP(secret).verify(otp, valid_window=1)
