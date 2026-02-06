from pydantic import BaseModel, Field


class RoleResponse(BaseModel):
    id: str
    name: str
    description: str
    is_system: bool
    permissions: list[str] = Field(default_factory=list)


class AdminRoleRef(BaseModel):
    id: str
    name: str


class AdminAccessResponse(BaseModel):
    id: str
    username: str
    is_active: bool
    roles: list[AdminRoleRef] = Field(default_factory=list)


class AdminRoleUpdateRequest(BaseModel):
    role_ids: list[str] = Field(default_factory=list)
