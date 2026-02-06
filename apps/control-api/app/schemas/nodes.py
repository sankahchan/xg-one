from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class CoreInfo(BaseModel):
    core_type: str
    version: str


class NodeBase(BaseModel):
    name: str
    host: str
    status: str = "offline"
    cert_fingerprint: str | None = None
    last_seen: datetime | None = None
    capabilities: dict = Field(default_factory=dict)


class NodeCreate(NodeBase):
    cores: list[CoreInfo] = Field(default_factory=list)


class NodeUpdate(BaseModel):
    host: str | None = None
    status: str | None = None
    cert_fingerprint: str | None = None
    capabilities: dict | None = None


class NodeResponse(NodeBase):
    id: str
    cores: list[CoreInfo] = Field(default_factory=list)

    model_config = ConfigDict(from_attributes=True)


class NodeTrustStateResponse(BaseModel):
    node_id: str
    node_name: str
    pinned_fingerprint: str | None = None
    last_rotated_at: datetime | None = None
    agent_reachable: bool
    agent_fingerprint: str | None = None
    agent_serial: str | None = None
    agent_not_after: datetime | None = None
    message: str | None = None


class NodeTrustRotateRequest(BaseModel):
    validity_days: int = Field(default=30, ge=1, le=365)


class NodeTrustRotateResponse(BaseModel):
    node_id: str
    previous_fingerprint: str | None = None
    new_fingerprint: str
    agent_serial: str
    agent_not_after: datetime
    rotated_at: datetime


class NodeTrustRotationTokenResponse(BaseModel):
    node_id: str
    signed_payload: dict
    signature: str
