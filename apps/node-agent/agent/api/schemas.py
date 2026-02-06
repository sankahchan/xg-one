from datetime import datetime

from pydantic import BaseModel, Field


class AgentApplyRequest(BaseModel):
    signature: str
    signed_payload: dict


class AgentTrustRotateRequest(BaseModel):
    signature: str
    signed_payload: dict


class UsageReport(BaseModel):
    user_id: str
    inbound_id: str
    up_bytes: int
    down_bytes: int
    timestamp: datetime


class EventReport(BaseModel):
    event_type: str
    message: str
    context: dict = Field(default_factory=dict)


class AgentStateResponse(BaseModel):
    node_id: str
    node_name: str
    last_seen: datetime
    last_apply_status: str
    last_bundle_hash: str | None
    running_cores: list[str]


class AgentTrustStateResponse(BaseModel):
    node_id: str
    node_name: str
    fingerprint: str
    serial: str
    not_before: datetime
    not_after: datetime
    certificate_pem: str


class AgentTrustRotateResponse(AgentTrustStateResponse):
    rotated_at: datetime
