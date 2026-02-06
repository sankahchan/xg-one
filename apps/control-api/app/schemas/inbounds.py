from pydantic import BaseModel, ConfigDict, Field


class InboundBase(BaseModel):
    node_id: str
    name: str
    protocol: str
    transport: str = "tcp"
    tls_mode: str = "none"
    port: int
    settings: dict = Field(default_factory=dict)


class InboundCreate(InboundBase):
    pass


class InboundUpdate(BaseModel):
    name: str | None = None
    protocol: str | None = None
    transport: str | None = None
    tls_mode: str | None = None
    port: int | None = None
    settings: dict | None = None


class InboundResponse(InboundBase):
    id: str

    model_config = ConfigDict(from_attributes=True)
