from __future__ import annotations

from dataclasses import dataclass, field
from datetime import UTC, datetime
from typing import Any, Literal

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.entities import Core, Inbound, Node, Profile, Subscription, User, UserAssignment

BackupMode = Literal["merge", "replace"]


@dataclass
class BackupPreview:
    profiles_total: int = 0
    users_total: int = 0
    nodes_total: int = 0
    inbounds_total: int = 0
    assignments_total: int = 0
    subscriptions_total: int = 0
    warnings: list[str] = field(default_factory=list)


@dataclass
class BackupApplyResult:
    mode: BackupMode
    profiles_created: int = 0
    profiles_updated: int = 0
    users_created: int = 0
    users_updated: int = 0
    nodes_created: int = 0
    nodes_updated: int = 0
    inbounds_created: int = 0
    inbounds_updated: int = 0
    assignments_created: int = 0
    assignments_updated: int = 0
    subscriptions_created: int = 0
    subscriptions_updated: int = 0
    warnings: list[str] = field(default_factory=list)


def _as_dict(value: Any) -> dict:
    return value if isinstance(value, dict) else {}


def _as_list(value: Any) -> list:
    return value if isinstance(value, list) else []


def _parse_datetime(value: Any) -> datetime | None:
    if value is None:
        return None
    if isinstance(value, (int, float)):
        epoch = float(value)
        if epoch > 10**12:
            epoch = epoch / 1000.0
        try:
            return datetime.fromtimestamp(epoch, tz=UTC)
        except (OSError, ValueError):
            return None
    if isinstance(value, str):
        raw = value.strip()
        if not raw:
            return None
        if raw.isdigit():
            return _parse_datetime(int(raw))
        try:
            parsed = datetime.fromisoformat(raw.replace("Z", "+00:00"))
        except ValueError:
            return None
        if parsed.tzinfo is None:
            parsed = parsed.replace(tzinfo=UTC)
        return parsed.astimezone(UTC)
    return None


def export_backup_snapshot(db: Session) -> dict[str, Any]:
    profiles = db.scalars(select(Profile).order_by(Profile.name.asc())).all()
    users = db.scalars(select(User).order_by(User.username.asc())).all()
    nodes = db.scalars(select(Node).order_by(Node.name.asc())).all()
    inbounds = db.scalars(select(Inbound).order_by(Inbound.name.asc())).all()
    assignments = db.scalars(select(UserAssignment)).all()
    subscriptions = db.scalars(select(Subscription)).all()

    user_by_id = {user.id: user for user in users}
    node_by_id = {node.id: node for node in nodes}
    inbound_by_id = {inbound.id: inbound for inbound in inbounds}

    return {
        "version": 1,
        "created_at": datetime.now(UTC).isoformat(),
        "profiles": [
            {
                "name": profile.name,
                "core_type": profile.core_type,
                "protocol": profile.protocol,
                "preset_key": profile.preset_key,
                "capabilities": profile.capabilities,
                "template": profile.template,
            }
            for profile in profiles
        ],
        "users": [
            {
                "username": user.username,
                "email": user.email,
                "status": user.status,
                "quota_bytes": user.quota_bytes,
                "used_bytes": user.used_bytes,
                "expires_at": user.expires_at.isoformat() if user.expires_at else None,
                "tags": user.tags,
            }
            for user in users
        ],
        "nodes": [
            {
                "name": node.name,
                "host": node.host,
                "status": node.status,
                "capabilities": node.capabilities,
                "cores": [
                    {"core_type": core.core_type, "version": core.version}
                    for core in sorted(node.cores, key=lambda value: value.core_type)
                ],
            }
            for node in nodes
        ],
        "inbounds": [
            {
                "node_name": node_by_id[inbound.node_id].name if inbound.node_id in node_by_id else None,
                "name": inbound.name,
                "protocol": inbound.protocol,
                "transport": inbound.transport,
                "tls_mode": inbound.tls_mode,
                "port": inbound.port,
                "settings": inbound.settings,
            }
            for inbound in inbounds
        ],
        "assignments": [
            {
                "username": user_by_id[assignment.user_id].username
                if assignment.user_id in user_by_id
                else None,
                "node_name": node_by_id[inbound_by_id[assignment.inbound_id].node_id].name
                if assignment.inbound_id in inbound_by_id
                and inbound_by_id[assignment.inbound_id].node_id in node_by_id
                else None,
                "inbound_name": inbound_by_id[assignment.inbound_id].name
                if assignment.inbound_id in inbound_by_id
                else None,
                "inbound_port": inbound_by_id[assignment.inbound_id].port
                if assignment.inbound_id in inbound_by_id
                else None,
                "credential": assignment.credential,
                "status": assignment.status,
                "deleted_at": assignment.deleted_at.isoformat() if assignment.deleted_at else None,
            }
            for assignment in assignments
        ],
        "subscriptions": [
            {
                "username": user_by_id[subscription.user_id].username
                if subscription.user_id in user_by_id
                else None,
                "token": subscription.token,
                "formats_enabled": subscription.formats_enabled,
                "revoked_at": subscription.revoked_at.isoformat() if subscription.revoked_at else None,
            }
            for subscription in subscriptions
        ],
    }


def preview_backup_snapshot(snapshot: dict[str, Any]) -> BackupPreview:
    preview = BackupPreview(
        profiles_total=len(_as_list(snapshot.get("profiles"))),
        users_total=len(_as_list(snapshot.get("users"))),
        nodes_total=len(_as_list(snapshot.get("nodes"))),
        inbounds_total=len(_as_list(snapshot.get("inbounds"))),
        assignments_total=len(_as_list(snapshot.get("assignments"))),
        subscriptions_total=len(_as_list(snapshot.get("subscriptions"))),
    )

    if snapshot.get("version") != 1:
        preview.warnings.append("Snapshot version is not 1; attempting best-effort import.")

    if not preview.users_total:
        preview.warnings.append("Snapshot includes no users.")
    if not preview.nodes_total:
        preview.warnings.append("Snapshot includes no nodes.")

    return preview


def _upsert_profiles(db: Session, snapshot: dict[str, Any], result: BackupApplyResult) -> None:
    existing = {profile.preset_key: profile for profile in db.scalars(select(Profile)).all()}
    for raw in _as_list(snapshot.get("profiles")):
        item = _as_dict(raw)
        preset_key = str(item.get("preset_key") or "").strip()
        if not preset_key:
            result.warnings.append("Skipped profile without preset_key.")
            continue
        profile = existing.get(preset_key)
        if profile:
            profile.name = str(item.get("name") or profile.name)
            profile.core_type = str(item.get("core_type") or profile.core_type)
            profile.protocol = str(item.get("protocol") or profile.protocol)
            profile.capabilities = _as_dict(item.get("capabilities")) or profile.capabilities
            profile.template = _as_dict(item.get("template")) or profile.template
            result.profiles_updated += 1
            continue

        profile = Profile(
            name=str(item.get("name") or preset_key),
            core_type=str(item.get("core_type") or "xray"),
            protocol=str(item.get("protocol") or "vless"),
            preset_key=preset_key,
            capabilities=_as_dict(item.get("capabilities")),
            template=_as_dict(item.get("template")),
        )
        db.add(profile)
        db.flush()
        existing[preset_key] = profile
        result.profiles_created += 1


def _upsert_users(db: Session, snapshot: dict[str, Any], result: BackupApplyResult) -> dict[str, User]:
    existing = {user.username: user for user in db.scalars(select(User)).all()}
    for raw in _as_list(snapshot.get("users")):
        item = _as_dict(raw)
        username = str(item.get("username") or "").strip()
        if not username:
            result.warnings.append("Skipped user without username.")
            continue
        user = existing.get(username)
        if user:
            user.email = str(item.get("email")) if item.get("email") else None
            user.status = str(item.get("status") or "active")
            user.quota_bytes = int(item.get("quota_bytes") or 0)
            user.used_bytes = int(item.get("used_bytes") or 0)
            user.expires_at = _parse_datetime(item.get("expires_at"))
            user.tags = [str(tag) for tag in _as_list(item.get("tags"))]
            result.users_updated += 1
            continue

        user = User(
            username=username,
            email=str(item.get("email")) if item.get("email") else None,
            status=str(item.get("status") or "active"),
            quota_bytes=int(item.get("quota_bytes") or 0),
            used_bytes=int(item.get("used_bytes") or 0),
            expires_at=_parse_datetime(item.get("expires_at")),
            tags=[str(tag) for tag in _as_list(item.get("tags"))],
        )
        db.add(user)
        db.flush()
        existing[username] = user
        result.users_created += 1
    return existing


def _upsert_nodes(db: Session, snapshot: dict[str, Any], result: BackupApplyResult) -> dict[str, Node]:
    existing = {node.name: node for node in db.scalars(select(Node)).all()}
    for raw in _as_list(snapshot.get("nodes")):
        item = _as_dict(raw)
        name = str(item.get("name") or "").strip()
        if not name:
            result.warnings.append("Skipped node without name.")
            continue
        node = existing.get(name)
        if node:
            node.host = str(item.get("host") or node.host)
            node.status = str(item.get("status") or node.status)
            node.capabilities = _as_dict(item.get("capabilities")) or node.capabilities
            result.nodes_updated += 1
        else:
            node = Node(
                name=name,
                host=str(item.get("host") or "127.0.0.1"),
                status=str(item.get("status") or "offline"),
                capabilities=_as_dict(item.get("capabilities")),
            )
            db.add(node)
            db.flush()
            existing[name] = node
            result.nodes_created += 1

        cores_by_type = {
            core.core_type: core
            for core in db.scalars(select(Core).where(Core.node_id == node.id)).all()
        }
        for core_raw in _as_list(item.get("cores")):
            core_item = _as_dict(core_raw)
            core_type = str(core_item.get("core_type") or "").strip()
            if not core_type:
                continue
            existing_core = cores_by_type.get(core_type)
            if existing_core:
                existing_core.version = str(core_item.get("version") or existing_core.version)
                continue
            db.add(
                Core(
                    node_id=node.id,
                    core_type=core_type,
                    version=str(core_item.get("version") or "unknown"),
                )
            )
            db.flush()
    return existing


def _upsert_inbounds(
    db: Session,
    snapshot: dict[str, Any],
    nodes_by_name: dict[str, Node],
    result: BackupApplyResult,
) -> dict[tuple[str, int], Inbound]:
    by_node_port: dict[tuple[str, int], Inbound] = {}
    for inbound in db.scalars(select(Inbound)).all():
        node_name = next((name for name, node in nodes_by_name.items() if node.id == inbound.node_id), None)
        if node_name is not None:
            by_node_port[(node_name, inbound.port)] = inbound

    for raw in _as_list(snapshot.get("inbounds")):
        item = _as_dict(raw)
        node_name = str(item.get("node_name") or "").strip()
        node = nodes_by_name.get(node_name)
        if not node:
            result.warnings.append(f"Skipped inbound for unknown node '{node_name}'.")
            continue

        port = item.get("port")
        if not isinstance(port, int):
            try:
                port = int(port)
            except (TypeError, ValueError):
                result.warnings.append(f"Skipped inbound '{item.get('name')}' with invalid port.")
                continue

        existing = db.scalar(select(Inbound).where(Inbound.node_id == node.id, Inbound.port == port))
        if existing:
            existing.name = str(item.get("name") or existing.name)
            existing.protocol = str(item.get("protocol") or existing.protocol)
            existing.transport = str(item.get("transport") or existing.transport)
            existing.tls_mode = str(item.get("tls_mode") or existing.tls_mode)
            existing.settings = _as_dict(item.get("settings")) or existing.settings
            result.inbounds_updated += 1
            by_node_port[(node_name, port)] = existing
            continue

        created = Inbound(
            node_id=node.id,
            name=str(item.get("name") or f"{node_name}-{port}"),
            protocol=str(item.get("protocol") or "vless"),
            transport=str(item.get("transport") or "tcp"),
            tls_mode=str(item.get("tls_mode") or "none"),
            port=port,
            settings=_as_dict(item.get("settings")),
        )
        db.add(created)
        db.flush()
        by_node_port[(node_name, port)] = created
        result.inbounds_created += 1

    return by_node_port


def _upsert_assignments(
    db: Session,
    snapshot: dict[str, Any],
    users_by_name: dict[str, User],
    inbounds_by_node_port: dict[tuple[str, int], Inbound],
    result: BackupApplyResult,
) -> None:
    for raw in _as_list(snapshot.get("assignments")):
        item = _as_dict(raw)
        username = str(item.get("username") or "").strip()
        node_name = str(item.get("node_name") or "").strip()
        inbound_port = item.get("inbound_port")
        if not isinstance(inbound_port, int):
            try:
                inbound_port = int(inbound_port)
            except (TypeError, ValueError):
                result.warnings.append(f"Skipped assignment for '{username}' with invalid inbound_port.")
                continue

        user = users_by_name.get(username)
        inbound = inbounds_by_node_port.get((node_name, inbound_port))
        if not user or not inbound:
            result.warnings.append(f"Skipped assignment for '{username}' due to missing user/inbound.")
            continue

        existing = db.scalar(
            select(UserAssignment).where(
                UserAssignment.user_id == user.id,
                UserAssignment.inbound_id == inbound.id,
                UserAssignment.deleted_at.is_(None),
            )
        )
        if existing:
            existing.credential = _as_dict(item.get("credential"))
            existing.status = str(item.get("status") or existing.status)
            result.assignments_updated += 1
            continue

        db.add(
            UserAssignment(
                user_id=user.id,
                inbound_id=inbound.id,
                credential=_as_dict(item.get("credential")),
                status=str(item.get("status") or "active"),
                deleted_at=_parse_datetime(item.get("deleted_at")),
            )
        )
        result.assignments_created += 1
    db.flush()


def _upsert_subscriptions(
    db: Session,
    snapshot: dict[str, Any],
    users_by_name: dict[str, User],
    result: BackupApplyResult,
) -> None:
    existing_by_user = {subscription.user_id: subscription for subscription in db.scalars(select(Subscription)).all()}
    existing_token_owner = {subscription.token: subscription.user_id for subscription in existing_by_user.values()}

    for raw in _as_list(snapshot.get("subscriptions")):
        item = _as_dict(raw)
        username = str(item.get("username") or "").strip()
        user = users_by_name.get(username)
        if not user:
            result.warnings.append(f"Skipped subscription for unknown user '{username}'.")
            continue

        token = str(item.get("token") or "").strip()
        if not token:
            result.warnings.append(f"Skipped subscription for '{username}' without token.")
            continue

        owner = existing_token_owner.get(token)
        if owner and owner != user.id:
            result.warnings.append(f"Token collision for '{username}'. Skipped subscription.")
            continue

        existing = existing_by_user.get(user.id)
        if existing:
            existing.token = token
            existing.formats_enabled = [str(fmt) for fmt in _as_list(item.get("formats_enabled"))]
            existing.revoked_at = _parse_datetime(item.get("revoked_at"))
            result.subscriptions_updated += 1
            continue

        created = Subscription(
            user_id=user.id,
            token=token,
            formats_enabled=[str(fmt) for fmt in _as_list(item.get("formats_enabled"))],
            revoked_at=_parse_datetime(item.get("revoked_at")),
        )
        db.add(created)
        db.flush()
        existing_by_user[user.id] = created
        existing_token_owner[token] = user.id
        result.subscriptions_created += 1


def _clear_runtime_tables(db: Session) -> None:
    db.query(UserAssignment).delete(synchronize_session=False)
    db.query(Subscription).delete(synchronize_session=False)
    db.query(Inbound).delete(synchronize_session=False)
    db.query(Core).delete(synchronize_session=False)
    db.query(Node).delete(synchronize_session=False)
    db.query(User).delete(synchronize_session=False)
    db.query(Profile).delete(synchronize_session=False)
    db.flush()


def apply_backup_snapshot(db: Session, snapshot: dict[str, Any], mode: BackupMode) -> BackupApplyResult:
    result = BackupApplyResult(mode=mode)
    preview = preview_backup_snapshot(snapshot)
    result.warnings.extend(preview.warnings)

    if mode == "replace":
        _clear_runtime_tables(db)

    _upsert_profiles(db, snapshot, result)
    users_by_name = _upsert_users(db, snapshot, result)
    nodes_by_name = _upsert_nodes(db, snapshot, result)
    inbounds_by_node_port = _upsert_inbounds(db, snapshot, nodes_by_name, result)
    _upsert_assignments(db, snapshot, users_by_name, inbounds_by_node_port, result)
    _upsert_subscriptions(db, snapshot, users_by_name, result)

    db.flush()
    return result
