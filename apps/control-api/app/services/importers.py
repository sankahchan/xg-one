from __future__ import annotations

from dataclasses import dataclass, field
from datetime import UTC, datetime
import json
import secrets
from typing import Any, Literal

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.entities import Core, Inbound, Node, Subscription, User, UserAssignment

ImportSource = Literal["marzban", "3x-ui"]
ImportConflictStrategy = Literal["skip", "renumber", "overwrite"]

SUPPORTED_PROTOCOLS = {
    "vless",
    "vmess",
    "trojan",
    "shadowsocks",
    "wireguard",
    "hysteria2",
    "tuic",
    "socks",
    "http",
    "dokodemo-door",
}

DEFAULT_FORMATS = ["v2rayn", "clash", "singbox"]


@dataclass
class ParsedUser:
    username: str
    email: str | None
    status: str
    quota_bytes: int
    used_bytes: int
    expires_at: datetime | None
    tags: list[str]
    protocols: list[str]
    has_subscription: bool


@dataclass
class ParsedInbound:
    name: str
    protocol: str
    transport: str
    tls_mode: str
    port: int
    settings: dict


@dataclass
class NormalizedImport:
    source: ImportSource
    users: list[ParsedUser] = field(default_factory=list)
    inbounds: list[ParsedInbound] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)


@dataclass
class ImportApplyOptions:
    conflict_strategy: ImportConflictStrategy = "skip"
    create_missing_inbounds: bool = True
    protocol_inbound_map: dict[str, str] = field(default_factory=dict)


@dataclass
class ImportResult:
    source: ImportSource
    node_id: str
    users_created: int = 0
    users_updated: int = 0
    inbounds_created: int = 0
    inbounds_overwritten: int = 0
    inbounds_renumbered: int = 0
    inbounds_skipped: int = 0
    assignments_created: int = 0
    subscriptions_created: int = 0
    warnings: list[str] = field(default_factory=list)


@dataclass
class ImportPreviewMetadata:
    detected_protocols: list[str] = field(default_factory=list)
    available_inbounds: list[dict] = field(default_factory=list)
    suggested_protocol_map: dict[str, str] = field(default_factory=dict)
    port_conflicts: list[str] = field(default_factory=list)


def _as_dict(value: Any) -> dict:
    return value if isinstance(value, dict) else {}


def _as_list(value: Any) -> list:
    return value if isinstance(value, list) else []


def _maybe_json(value: Any) -> dict:
    if isinstance(value, dict):
        return value
    if isinstance(value, str):
        stripped = value.strip()
        if not stripped:
            return {}
        try:
            parsed = json.loads(stripped)
        except json.JSONDecodeError:
            return {}
        return parsed if isinstance(parsed, dict) else {}
    return {}


def _parse_int(value: Any) -> int | None:
    if value is None:
        return None
    if isinstance(value, bool):
        return int(value)
    if isinstance(value, int):
        return value
    if isinstance(value, float):
        return int(value)
    if isinstance(value, str):
        stripped = value.strip().lower()
        if not stripped:
            return None
        units = {"kb": 10**3, "mb": 10**6, "gb": 10**9, "tb": 10**12}
        for suffix, multiplier in units.items():
            if stripped.endswith(suffix):
                try:
                    return int(float(stripped[: -len(suffix)].strip()) * multiplier)
                except ValueError:
                    return None
        try:
            return int(float(stripped))
        except ValueError:
            return None
    return None


def _parse_bytes(value: Any, assume_gb_if_small: bool = False) -> int:
    parsed = _parse_int(value)
    if parsed is None or parsed < 0:
        return 0
    if assume_gb_if_small and parsed < 10_000_000:
        return parsed * 10**9
    return parsed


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


def _sanitize_protocol(raw: Any) -> str | None:
    if not isinstance(raw, str):
        return None
    protocol = raw.strip().lower()
    if protocol in SUPPORTED_PROTOCOLS:
        return protocol
    return None


def _parse_marzban(payload: dict) -> NormalizedImport:
    normalized = NormalizedImport(source="marzban")

    users_raw = _as_list(payload.get("users"))
    if not users_raw:
        users_raw = _as_list(_as_dict(payload.get("obj")).get("users"))

    inbounds_raw = _as_list(payload.get("inbounds"))
    if not inbounds_raw:
        inbounds_raw = _as_list(_as_dict(payload.get("obj")).get("inbounds"))

    for index, user in enumerate(users_raw):
        data = _as_dict(user)
        username = (
            data.get("username")
            or data.get("email")
            or data.get("remark")
            or f"marzban-user-{index + 1}"
        )
        status = "active"
        if data.get("status") in {"disabled", "inactive", "expired"} or data.get("is_active") is False:
            status = "suspended"

        proxies = _as_dict(data.get("proxies"))
        protocols = [proto for proto in {_sanitize_protocol(key) for key in proxies.keys()} if proto]
        direct_protocol = _sanitize_protocol(data.get("protocol"))
        if direct_protocol and direct_protocol not in protocols:
            protocols.append(direct_protocol)

        normalized.users.append(
            ParsedUser(
                username=str(username),
                email=str(data.get("email")) if data.get("email") else None,
                status=status,
                quota_bytes=_parse_bytes(
                    data.get("data_limit") or data.get("quota") or data.get("total_traffic")
                ),
                used_bytes=_parse_bytes(data.get("used_traffic") or data.get("used_bytes")),
                expires_at=_parse_datetime(
                    data.get("expire") or data.get("expire_at") or data.get("expiry_time")
                ),
                tags=["imported", "marzban"],
                protocols=protocols,
                has_subscription=bool(data.get("subscription_url") or protocols),
            )
        )

    for index, inbound in enumerate(inbounds_raw):
        data = _as_dict(inbound)
        protocol = _sanitize_protocol(data.get("protocol") or data.get("type"))
        if not protocol:
            normalized.warnings.append(f"Skipped inbound #{index + 1}: unsupported protocol")
            continue

        port = _parse_int(data.get("port") or data.get("listen_port"))
        if not port:
            normalized.warnings.append(f"Skipped inbound #{index + 1}: missing port")
            continue

        stream = _as_dict(data.get("stream_settings"))
        normalized.inbounds.append(
            ParsedInbound(
                name=str(data.get("remark") or data.get("name") or f"marzban-{protocol}-{port}"),
                protocol=protocol,
                transport=str(
                    data.get("network")
                    or stream.get("network")
                    or data.get("transport")
                    or "tcp"
                ).lower(),
                tls_mode=str(
                    data.get("tls")
                    or stream.get("security")
                    or data.get("security")
                    or "none"
                ).lower(),
                port=port,
                settings={"import_source": "marzban", **_as_dict(data.get("settings"))},
            )
        )

    if not normalized.inbounds:
        protocol_defaults = {
            "vless": 443,
            "trojan": 8443,
            "vmess": 10086,
            "shadowsocks": 8388,
            "wireguard": 51820,
            "hysteria2": 4443,
            "tuic": 5443,
            "socks": 1080,
            "http": 8080,
        }
        seen_ports: set[int] = set()
        for user in normalized.users:
            for protocol in user.protocols:
                base_port = protocol_defaults.get(protocol, 20000)
                port = base_port
                while port in seen_ports:
                    port += 1
                if protocol in {inbound.protocol for inbound in normalized.inbounds}:
                    continue
                seen_ports.add(port)
                normalized.inbounds.append(
                    ParsedInbound(
                        name=f"auto-{protocol}-{port}",
                        protocol=protocol,
                        transport="tcp",
                        tls_mode="none",
                        port=port,
                        settings={"import_source": "marzban", "autogenerated": True},
                    )
                )
        if normalized.inbounds:
            normalized.warnings.append("No inbound list found; generated protocol-matching defaults.")

    return normalized


def _parse_3xui(payload: dict) -> NormalizedImport:
    normalized = NormalizedImport(source="3x-ui")

    inbounds_raw = _as_list(payload.get("inbounds"))
    if not inbounds_raw:
        inbounds_raw = _as_list(_as_dict(payload.get("obj")).get("inbounds"))

    user_stats: dict[str, int] = {}
    for stat in _as_list(payload.get("clientStats")):
        stat_data = _as_dict(stat)
        key = str(stat_data.get("email") or stat_data.get("username") or "").strip()
        if not key:
            continue
        user_stats[key] = _parse_bytes(stat_data.get("up"), False) + _parse_bytes(stat_data.get("down"), False)

    for index, inbound in enumerate(inbounds_raw):
        data = _as_dict(inbound)
        protocol = _sanitize_protocol(data.get("protocol"))
        if not protocol:
            normalized.warnings.append(f"Skipped inbound #{index + 1}: unsupported protocol")
            continue

        port = _parse_int(data.get("port"))
        if not port:
            normalized.warnings.append(f"Skipped inbound #{index + 1}: missing port")
            continue

        settings_json = _maybe_json(data.get("settings"))
        stream_json = _maybe_json(data.get("streamSettings"))

        normalized.inbounds.append(
            ParsedInbound(
                name=str(data.get("remark") or f"3xui-{protocol}-{port}"),
                protocol=protocol,
                transport=str(stream_json.get("network") or "tcp").lower(),
                tls_mode=str(stream_json.get("security") or "none").lower(),
                port=port,
                settings={
                    "import_source": "3x-ui",
                    "settings": settings_json,
                    "stream_settings": stream_json,
                },
            )
        )

        clients = _as_list(settings_json.get("clients"))
        for client_index, client in enumerate(clients):
            client_data = _as_dict(client)
            username = (
                client_data.get("email")
                or client_data.get("remark")
                or client_data.get("name")
                or f"3xui-client-{index + 1}-{client_index + 1}"
            )
            username_text = str(username)
            enabled = client_data.get("enable")
            status = "active" if enabled is not False else "suspended"
            quota = _parse_bytes(client_data.get("totalGB"), assume_gb_if_small=True)
            used = user_stats.get(username_text, 0)
            if used == 0:
                used = _parse_bytes(client_data.get("up"), False) + _parse_bytes(client_data.get("down"), False)

            user = ParsedUser(
                username=username_text,
                email=str(client_data.get("email")) if client_data.get("email") else None,
                status=status,
                quota_bytes=quota,
                used_bytes=used,
                expires_at=_parse_datetime(client_data.get("expiryTime")),
                tags=["imported", "3x-ui"],
                protocols=[protocol],
                has_subscription=True,
            )
            normalized.users.append(user)

    unique_users: dict[str, ParsedUser] = {}
    for user in normalized.users:
        existing = unique_users.get(user.username)
        if not existing:
            unique_users[user.username] = user
            continue
        existing.protocols = sorted(set(existing.protocols) | set(user.protocols))
        existing.used_bytes = max(existing.used_bytes, user.used_bytes)
        existing.quota_bytes = max(existing.quota_bytes, user.quota_bytes)
        if user.expires_at and (not existing.expires_at or user.expires_at > existing.expires_at):
            existing.expires_at = user.expires_at

    normalized.users = list(unique_users.values())
    return normalized


def normalize_import(source: ImportSource, payload: dict) -> NormalizedImport:
    if source == "marzban":
        return _parse_marzban(payload)
    return _parse_3xui(payload)


def _ensure_import_node(db: Session, name: str, host: str, source: ImportSource) -> Node:
    node = db.scalar(select(Node).where(Node.name == name))
    if node:
        return node

    node = Node(name=name, host=host, status="offline", capabilities={"import_source": source})
    db.add(node)
    db.flush()
    db.add(Core(node_id=node.id, core_type="xray", version="imported"))
    db.flush()
    return node


def _node_by_name(db: Session, name: str) -> Node | None:
    return db.scalar(select(Node).where(Node.name == name))


def _next_available_port(used_ports: set[int], preferred_start: int) -> int:
    port = max(preferred_start, 1)
    while port in used_ports:
        port += 1
    used_ports.add(port)
    return port


def _detected_protocols(normalized: NormalizedImport) -> list[str]:
    protocols = {inbound.protocol for inbound in normalized.inbounds}
    for user in normalized.users:
        protocols.update(user.protocols)
    return sorted(protocols)


def _normalize_protocol_map(protocol_inbound_map: dict[str, str]) -> tuple[dict[str, str], list[str]]:
    normalized: dict[str, str] = {}
    warnings: list[str] = []

    for raw_protocol, raw_inbound_id in protocol_inbound_map.items():
        protocol = _sanitize_protocol(raw_protocol)
        inbound_id = str(raw_inbound_id or "").strip()

        if not protocol:
            warnings.append(f"Ignored mapping '{raw_protocol}': unsupported protocol")
            continue
        if not inbound_id:
            continue

        normalized[protocol] = inbound_id

    return normalized, warnings


def build_preview_metadata(
    db: Session,
    normalized: NormalizedImport,
    default_node_name: str,
) -> ImportPreviewMetadata:
    detected_protocols = _detected_protocols(normalized)
    node = _node_by_name(db, default_node_name)
    if not node:
        return ImportPreviewMetadata(detected_protocols=detected_protocols)

    existing_inbounds = db.scalars(select(Inbound).where(Inbound.node_id == node.id)).all()
    by_protocol: dict[str, list[Inbound]] = {}
    by_port: dict[int, Inbound] = {}
    available = []

    for inbound in existing_inbounds:
        protocol_key = _sanitize_protocol(inbound.protocol) or str(inbound.protocol).strip().lower()
        by_protocol.setdefault(protocol_key, []).append(inbound)
        by_port[inbound.port] = inbound
        available.append(
            {
                "id": inbound.id,
                "name": inbound.name,
                "protocol": inbound.protocol,
                "port": inbound.port,
            }
        )

    suggested: dict[str, str] = {}
    for protocol in detected_protocols:
        candidates = by_protocol.get(protocol, [])
        suggested[protocol] = candidates[0].id if len(candidates) == 1 else ""

    conflicts = []
    for inbound in normalized.inbounds:
        existing = by_port.get(inbound.port)
        if existing:
            conflicts.append(
                f"Port {inbound.port}: imported {inbound.protocol} conflicts with existing '{existing.name}' ({existing.protocol})"
            )

    return ImportPreviewMetadata(
        detected_protocols=detected_protocols,
        available_inbounds=available,
        suggested_protocol_map=suggested,
        port_conflicts=conflicts,
    )


def _inbounds_for_node(db: Session, node_id: str) -> list[Inbound]:
    return db.scalars(select(Inbound).where(Inbound.node_id == node_id)).all()


def apply_import(
    db: Session,
    source: ImportSource,
    normalized: NormalizedImport,
    default_node_name: str,
    default_node_host: str,
    options: ImportApplyOptions | None = None,
) -> ImportResult:
    opts = options or ImportApplyOptions()
    node = _ensure_import_node(db, default_node_name, default_node_host, source)
    result = ImportResult(source=source, node_id=node.id)
    result.warnings.extend(normalized.warnings)

    existing_inbounds = _inbounds_for_node(db, node.id)
    used_ports = {inbound.port for inbound in existing_inbounds}

    for inbound in normalized.inbounds:
        existing = db.scalar(
            select(Inbound).where(Inbound.node_id == node.id, Inbound.port == inbound.port)
        )

        if existing:
            if opts.conflict_strategy == "overwrite":
                existing.name = inbound.name
                existing.protocol = inbound.protocol
                existing.transport = inbound.transport
                existing.tls_mode = inbound.tls_mode
                existing.settings = inbound.settings
                result.inbounds_overwritten += 1
                continue

            if opts.conflict_strategy == "renumber":
                if not opts.create_missing_inbounds:
                    result.inbounds_skipped += 1
                    result.warnings.append(
                        f"Skipped inbound {inbound.name}: port conflict and create_missing_inbounds=false"
                    )
                    continue

                new_port = _next_available_port(used_ports, inbound.port + 1)
                db.add(
                    Inbound(
                        node_id=node.id,
                        name=inbound.name,
                        protocol=inbound.protocol,
                        transport=inbound.transport,
                        tls_mode=inbound.tls_mode,
                        port=new_port,
                        settings={**inbound.settings, "renumbered_from": inbound.port},
                    )
                )
                result.inbounds_created += 1
                result.inbounds_renumbered += 1
                result.warnings.append(
                    f"Inbound {inbound.name} renumbered from {inbound.port} to {new_port}"
                )
                continue

            result.inbounds_skipped += 1
            result.warnings.append(f"Skipped inbound {inbound.name}: port {inbound.port} already exists")
            continue

        if not opts.create_missing_inbounds:
            result.inbounds_skipped += 1
            result.warnings.append(
                f"Skipped inbound {inbound.name}: create_missing_inbounds=false"
            )
            continue

        used_ports.add(inbound.port)
        db.add(
            Inbound(
                node_id=node.id,
                name=inbound.name,
                protocol=inbound.protocol,
                transport=inbound.transport,
                tls_mode=inbound.tls_mode,
                port=inbound.port,
                settings=inbound.settings,
            )
        )
        result.inbounds_created += 1

    db.flush()

    node_inbounds = _inbounds_for_node(db, node.id)
    protocol_lookup: dict[str, list[Inbound]] = {}
    inbounds_by_id: dict[str, Inbound] = {}
    for inbound in node_inbounds:
        inbounds_by_id[inbound.id] = inbound
        protocol_key = _sanitize_protocol(inbound.protocol) or str(inbound.protocol).strip().lower()
        protocol_lookup.setdefault(protocol_key, []).append(inbound)

    mapped_inbounds: dict[str, Inbound] = {}
    normalized_protocol_map, map_warnings = _normalize_protocol_map(opts.protocol_inbound_map)
    result.warnings.extend(map_warnings)

    for protocol, inbound_id in normalized_protocol_map.items():
        inbound = inbounds_by_id.get(inbound_id)
        if not inbound:
            result.warnings.append(f"Ignored mapping {protocol}->{inbound_id}: inbound not found on target node")
            continue
        inbound_protocol = _sanitize_protocol(inbound.protocol) or str(inbound.protocol).strip().lower()
        if inbound_protocol != protocol:
            result.warnings.append(
                f"Ignored mapping {protocol}->{inbound.name}: protocol mismatch ({inbound.protocol})"
            )
            continue
        mapped_inbounds[protocol] = inbound

    for parsed_user in normalized.users:
        user = db.scalar(select(User).where(User.username == parsed_user.username))
        if user:
            user.email = parsed_user.email or user.email
            user.status = parsed_user.status
            user.quota_bytes = parsed_user.quota_bytes
            user.used_bytes = max(user.used_bytes, parsed_user.used_bytes)
            user.expires_at = parsed_user.expires_at
            user.tags = sorted(set((user.tags or []) + parsed_user.tags))
            result.users_updated += 1
        else:
            user = User(
                username=parsed_user.username,
                email=parsed_user.email,
                status=parsed_user.status,
                quota_bytes=parsed_user.quota_bytes,
                used_bytes=parsed_user.used_bytes,
                expires_at=parsed_user.expires_at,
                tags=parsed_user.tags,
            )
            db.add(user)
            db.flush()
            result.users_created += 1

        for protocol in parsed_user.protocols:
            inbound = mapped_inbounds.get(protocol)
            if not inbound:
                candidates = protocol_lookup.get(protocol) or []
                inbound = candidates[0] if candidates else None
            if not inbound:
                result.warnings.append(
                    f"No inbound available for protocol={protocol} (user={parsed_user.username})"
                )
                continue

            assignment = db.scalar(
                select(UserAssignment).where(
                    UserAssignment.user_id == user.id,
                    UserAssignment.inbound_id == inbound.id,
                    UserAssignment.deleted_at.is_(None),
                )
            )
            if assignment:
                continue

            db.add(
                UserAssignment(
                    user_id=user.id,
                    inbound_id=inbound.id,
                    credential={"imported": True, "source": source},
                    status="active",
                )
            )
            result.assignments_created += 1

        if parsed_user.has_subscription:
            subscription = db.scalar(select(Subscription).where(Subscription.user_id == user.id))
            if not subscription:
                db.add(
                    Subscription(
                        user_id=user.id,
                        token=secrets.token_urlsafe(32),
                        formats_enabled=DEFAULT_FORMATS,
                        revoked_at=None,
                    )
                )
                result.subscriptions_created += 1

    db.flush()
    return result
