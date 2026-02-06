from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.api.deps import require_permissions
from app.db.session import get_db
from app.models.entities import Admin, AdminRole, Role
from app.schemas.rbac import AdminAccessResponse, AdminRoleRef, AdminRoleUpdateRequest, RoleResponse
from app.services.audit import write_audit
from app.services.rbac import replace_admin_roles

router = APIRouter(prefix="/rbac", tags=["rbac"])


def _role_response(role: Role) -> RoleResponse:
    return RoleResponse(
        id=role.id,
        name=role.name,
        description=role.description,
        is_system=role.is_system,
        permissions=sorted(permission.key for permission in role.permissions),
    )


def _admin_response(admin: Admin) -> AdminAccessResponse:
    return AdminAccessResponse(
        id=admin.id,
        username=admin.username,
        is_active=admin.is_active,
        roles=[AdminRoleRef(id=role.id, name=role.name) for role in admin.roles],
    )


@router.get("/roles", response_model=list[RoleResponse])
def list_roles(
    db: Session = Depends(get_db),
    _: Admin = Depends(require_permissions("rbac:read")),
) -> list[RoleResponse]:
    roles = db.scalars(select(Role).order_by(Role.name.asc())).all()
    return [_role_response(role) for role in roles]


@router.get("/admins", response_model=list[AdminAccessResponse])
def list_admins(
    db: Session = Depends(get_db),
    _: Admin = Depends(require_permissions("rbac:read")),
) -> list[AdminAccessResponse]:
    admins = db.scalars(select(Admin).order_by(Admin.username.asc())).all()
    return [_admin_response(admin) for admin in admins]


@router.patch("/admins/{admin_id}/roles", response_model=AdminAccessResponse)
def update_admin_roles(
    admin_id: str,
    payload: AdminRoleUpdateRequest,
    db: Session = Depends(get_db),
    actor: Admin = Depends(require_permissions("rbac:write")),
) -> AdminAccessResponse:
    admin = db.get(Admin, admin_id)
    if not admin:
        raise HTTPException(status_code=404, detail="Admin not found")

    desired_role_ids = set(payload.role_ids)
    known_role_ids = set(db.scalars(select(Role.id)).all())
    unknown_role_ids = sorted(desired_role_ids - known_role_ids)
    if unknown_role_ids:
        raise HTTPException(status_code=400, detail=f"Unknown role ids: {', '.join(unknown_role_ids)}")

    owner_role = db.scalar(select(Role).where(Role.name == "owner"))
    if owner_role:
        currently_has_owner = db.scalar(
            select(AdminRole).where(AdminRole.admin_id == admin_id, AdminRole.role_id == owner_role.id)
        )
        if currently_has_owner and owner_role.id not in desired_role_ids:
            owner_admin_count = db.scalar(
                select(func.count()).select_from(AdminRole).where(AdminRole.role_id == owner_role.id)
            ) or 0
            if owner_admin_count <= 1:
                raise HTTPException(status_code=400, detail="At least one owner must remain assigned")

    previous_role_names = sorted(role.name for role in admin.roles)
    next_role_names = sorted(replace_admin_roles(db, admin_id, desired_role_ids))

    write_audit(
        db,
        actor.username,
        "update_roles",
        "admin",
        admin.id,
        {
            "previous_roles": previous_role_names,
            "next_roles": next_role_names,
        },
    )
    db.commit()
    db.refresh(admin)
    return _admin_response(admin)
