from typing import Literal

from pydantic import BaseModel, Field

ImportSource = Literal["marzban", "3x-ui"]
ImportConflictStrategy = Literal["skip", "renumber", "overwrite"]


class ImportRequest(BaseModel):
    payload: dict
    default_node_name: str = "import-node"
    default_node_host: str = "127.0.0.1"
    conflict_strategy: ImportConflictStrategy = "skip"
    create_missing_inbounds: bool = True
    protocol_inbound_map: dict[str, str] = Field(default_factory=dict)


class ImportPreviewSummary(BaseModel):
    source: ImportSource
    users_total: int
    inbounds_total: int
    subscriptions_hint: int
    assignable_relations: int
    warnings: list[str] = Field(default_factory=list)


class ImportInboundOption(BaseModel):
    id: str
    name: str
    protocol: str
    port: int


class ImportPreviewResponse(BaseModel):
    summary: ImportPreviewSummary
    sample_users: list[dict] = Field(default_factory=list)
    sample_inbounds: list[dict] = Field(default_factory=list)
    detected_protocols: list[str] = Field(default_factory=list)
    available_inbounds: list[ImportInboundOption] = Field(default_factory=list)
    suggested_protocol_map: dict[str, str] = Field(default_factory=dict)
    port_conflicts: list[str] = Field(default_factory=list)


class ImportApplyResponse(BaseModel):
    source: ImportSource
    node_id: str
    users_created: int
    users_updated: int
    inbounds_created: int
    inbounds_overwritten: int
    inbounds_renumbered: int
    inbounds_skipped: int
    assignments_created: int
    subscriptions_created: int
    warnings: list[str] = Field(default_factory=list)
