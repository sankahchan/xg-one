from pydantic import BaseModel


class LoginRequest(BaseModel):
    username: str
    password: str
    otp: str | None = None


class TokenRefreshRequest(BaseModel):
    refresh_token: str


class TOTPVerifyRequest(BaseModel):
    otp: str


class TokenResponse(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"


class AuthStatusResponse(BaseModel):
    username: str
    totp_enabled: bool


class AuthMeResponse(BaseModel):
    id: str
    username: str
    is_active: bool
    roles: list[str]
    permissions: list[str]


class AdminSessionResponse(BaseModel):
    id: str
    user_agent: str | None
    ip_address: str | None
    created_at: str
    last_seen_at: str
    expires_at: str
    revoked_at: str | None
    is_current: bool


class LogoutResponse(BaseModel):
    message: str


class RevokeAllSessionsRequest(BaseModel):
    keep_current: bool = True


class RevokeAllSessionsResponse(BaseModel):
    revoked_count: int
    message: str
