from typing import Literal

from pydantic import BaseModel, Field


class HealthResponse(BaseModel):
    status: str
    service: str


class BackupExportResponse(BaseModel):
    version: int
    created_at: str
    profiles: list[dict] = Field(default_factory=list)
    users: list[dict] = Field(default_factory=list)
    nodes: list[dict] = Field(default_factory=list)
    inbounds: list[dict] = Field(default_factory=list)
    assignments: list[dict] = Field(default_factory=list)
    subscriptions: list[dict] = Field(default_factory=list)


class BackupImportPreviewRequest(BaseModel):
    snapshot: dict


class BackupImportPreviewResponse(BaseModel):
    profiles_total: int
    users_total: int
    nodes_total: int
    inbounds_total: int
    assignments_total: int
    subscriptions_total: int
    warnings: list[str] = Field(default_factory=list)


class BackupImportApplyRequest(BaseModel):
    snapshot: dict
    mode: Literal["merge", "replace"] = "merge"


class BackupImportApplyResponse(BaseModel):
    mode: Literal["merge", "replace"]
    profiles_created: int
    profiles_updated: int
    users_created: int
    users_updated: int
    nodes_created: int
    nodes_updated: int
    inbounds_created: int
    inbounds_updated: int
    assignments_created: int
    assignments_updated: int
    subscriptions_created: int
    subscriptions_updated: int
    warnings: list[str] = Field(default_factory=list)
