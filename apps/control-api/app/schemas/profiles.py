from pydantic import BaseModel, ConfigDict, Field


class ProfileBase(BaseModel):
    name: str
    core_type: str
    protocol: str
    preset_key: str
    capabilities: dict = Field(default_factory=dict)
    template: dict = Field(default_factory=dict)


class ProfileCreate(ProfileBase):
    pass


class ProfileResponse(ProfileBase):
    id: str

    model_config = ConfigDict(from_attributes=True)
