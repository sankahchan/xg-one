from collections.abc import Iterable

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.entities import Admin, AdminRole, Permission, Role, RolePermission

PERMISSIONS: dict[str, str] = {
    "users:read": "View users",
    "users:write": "Create, update, delete users",
    "nodes:read": "View nodes and trust state",
    "nodes:write": "Create and update nodes",
    "nodes:sync": "Trigger node sync",
    "nodes:trust:rotate": "Rotate node trust certificates",
    "inbounds:read": "View inbounds",
    "inbounds:write": "Create, update, delete inbounds",
    "inbounds:apply": "Apply inbound bundles",
    "profiles:read": "View profiles",
    "profiles:write": "Create profiles",
    "subscriptions:read": "View subscriptions",
    "subscriptions:write": "Create, rotate, revoke subscriptions",
    "imports:preview": "Preview import payloads",
    "imports:apply": "Apply import payloads",
    "usage:read": "View usage data",
    "audit:read": "View audit logs",
    "backup:read": "Export backup snapshots",
    "backup:write": "Preview and apply backup snapshots",
    "rbac:read": "View roles and admin role assignments",
    "rbac:write": "Update admin role assignments",
}

ROLE_DEFINITIONS: dict[str, dict] = {
    "owner": {
        "description": "Full platform access",
        "permissions": list(PERMISSIONS.keys()),
    },
    "ops": {
        "description": "Operations control access",
        "permissions": [
            "users:read",
            "users:write",
            "nodes:read",
            "nodes:write",
            "nodes:sync",
            "nodes:trust:rotate",
            "inbounds:read",
            "inbounds:write",
            "inbounds:apply",
            "profiles:read",
            "subscriptions:read",
            "subscriptions:write",
            "imports:preview",
            "imports:apply",
            "usage:read",
            "audit:read",
            "backup:read",
            "backup:write",
            "rbac:read",
        ],
    },
    "support": {
        "description": "Support and troubleshooting access",
        "permissions": [
            "users:read",
            "nodes:read",
            "inbounds:read",
            "profiles:read",
            "subscriptions:read",
            "usage:read",
            "audit:read",
            "rbac:read",
        ],
    },
    "read-only": {
        "description": "Read-only operational access",
        "permissions": [
            "users:read",
            "nodes:read",
            "inbounds:read",
            "profiles:read",
            "subscriptions:read",
            "usage:read",
            "audit:read",
            "rbac:read",
        ],
    },
}


def _existing_permission_by_key(db: Session) -> dict[str, Permission]:
    permissions = db.scalars(select(Permission)).all()
    return {permission.key: permission for permission in permissions}


def _existing_role_by_name(db: Session) -> dict[str, Role]:
    roles = db.scalars(select(Role)).all()
    return {role.name: role for role in roles}


def ensure_rbac_seed(db: Session, owner_admin_username: str) -> None:
    permissions_by_key = _existing_permission_by_key(db)
    for key, description in PERMISSIONS.items():
        if key in permissions_by_key:
            continue
        permission = Permission(key=key, description=description)
        db.add(permission)
        permissions_by_key[key] = permission

    db.flush()
    roles_by_name = _existing_role_by_name(db)

    for role_name, definition in ROLE_DEFINITIONS.items():
        role = roles_by_name.get(role_name)
        if not role:
            role = Role(
                name=role_name,
                description=definition["description"],
                is_system=True,
            )
            db.add(role)
            db.flush()
            roles_by_name[role_name] = role

        existing_links = set(
            db.scalars(
                select(RolePermission.permission_id).where(RolePermission.role_id == role.id)
            ).all()
        )
        for permission_key in definition["permissions"]:
            permission = permissions_by_key.get(permission_key)
            if not permission or permission.id in existing_links:
                continue
            db.add(RolePermission(role_id=role.id, permission_id=permission.id))

    db.flush()

    owner_admin = db.scalar(select(Admin).where(Admin.username == owner_admin_username))
    owner_role = roles_by_name.get("owner")
    if not owner_admin or not owner_role:
        return

    existing_owner_link = db.scalar(
        select(AdminRole).where(AdminRole.admin_id == owner_admin.id, AdminRole.role_id == owner_role.id)
    )
    if not existing_owner_link:
        db.add(AdminRole(admin_id=owner_admin.id, role_id=owner_role.id))


def get_admin_permission_keys(db: Session, admin_id: str) -> set[str]:
    keys = db.scalars(
        select(Permission.key)
        .join(RolePermission, RolePermission.permission_id == Permission.id)
        .join(AdminRole, AdminRole.role_id == RolePermission.role_id)
        .where(AdminRole.admin_id == admin_id)
    ).all()
    return set(keys)


def get_admin_role_names(db: Session, admin_id: str) -> set[str]:
    names = db.scalars(
        select(Role.name)
        .join(AdminRole, AdminRole.role_id == Role.id)
        .where(AdminRole.admin_id == admin_id)
    ).all()
    return set(names)


def replace_admin_roles(db: Session, admin_id: str, role_ids: Iterable[str]) -> list[str]:
    desired_role_ids = {role_id for role_id in role_ids if role_id}
    db.query(AdminRole).filter(AdminRole.admin_id == admin_id).delete(synchronize_session=False)
    for role_id in desired_role_ids:
        db.add(AdminRole(admin_id=admin_id, role_id=role_id))

    db.flush()
    return db.scalars(
        select(Role.name).join(AdminRole, AdminRole.role_id == Role.id).where(AdminRole.admin_id == admin_id)
    ).all()
