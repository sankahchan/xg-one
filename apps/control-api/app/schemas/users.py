from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class UserBase(BaseModel):
    username: str
    email: str | None = None
    status: str = "active"
    quota_bytes: int = 0
    used_bytes: int = 0
    expires_at: datetime | None = None
    tags: list[str] = Field(default_factory=list)


class UserCreate(UserBase):
    pass


class UserUpdate(BaseModel):
    email: str | None = None
    status: str | None = None
    quota_bytes: int | None = None
    used_bytes: int | None = None
    expires_at: datetime | None = None
    tags: list[str] | None = None


class UserResponse(UserBase):
    id: str

    model_config = ConfigDict(from_attributes=True)
