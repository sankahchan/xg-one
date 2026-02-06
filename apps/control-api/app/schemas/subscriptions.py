from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class SubscriptionCreate(BaseModel):
    user_id: str
    formats_enabled: list[str] = Field(default_factory=lambda: ["v2rayn", "clash", "singbox"])


class SubscriptionResponse(BaseModel):
    id: str
    user_id: str
    token: str
    formats_enabled: list[str]
    revoked_at: datetime | None = None

    model_config = ConfigDict(from_attributes=True)


class SubscriptionViewResponse(BaseModel):
    user_id: str
    urls: list[str]


class SubscriptionAdminResponse(BaseModel):
    id: str
    user_id: str
    username: str
    token: str
    formats_enabled: list[str]
    revoked_at: datetime | None = None
    updated_at: datetime
    urls: list[str]

    model_config = ConfigDict(from_attributes=True)
