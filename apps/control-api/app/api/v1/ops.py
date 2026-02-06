from fastapi import APIRouter, Depends
from fastapi.responses import PlainTextResponse
from prometheus_client import CONTENT_TYPE_LATEST, Counter, Gauge, generate_latest
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.api.deps import require_permissions
from app.db.session import get_db
from app.models.entities import AuditLog, Node, User
from app.schemas.ops import (
    BackupExportResponse,
    BackupImportApplyRequest,
    BackupImportApplyResponse,
    BackupImportPreviewRequest,
    BackupImportPreviewResponse,
    HealthResponse,
)
from app.services.audit import write_audit
from app.services.backup import apply_backup_snapshot, export_backup_snapshot, preview_backup_snapshot

router = APIRouter(tags=["ops"])

http_requests_total = Counter("xg_one_http_requests_total", "Total HTTP requests")
active_users_gauge = Gauge("xg_one_active_users", "Active users")
online_nodes_gauge = Gauge("xg_one_online_nodes", "Online nodes")


@router.get("/health", response_model=HealthResponse)
def healthcheck() -> HealthResponse:
    http_requests_total.inc()
    return HealthResponse(status="ok", service="control-api")


@router.get("/audit")
def list_audit_logs(
    db: Session = Depends(get_db),
    _: str = Depends(require_permissions("audit:read")),
    limit: int = 100,
) -> list[dict]:
    logs = db.scalars(select(AuditLog).order_by(AuditLog.timestamp.desc()).limit(limit)).all()
    return [
        {
            "id": log.id,
            "actor": log.actor,
            "action": log.action,
            "object_type": log.object_type,
            "object_id": log.object_id,
            "diff": log.diff,
            "timestamp": log.timestamp,
        }
        for log in logs
    ]


@router.get("/metrics")
def metrics(db: Session = Depends(get_db)) -> PlainTextResponse:
    active_users = db.scalar(select(func.count()).select_from(User).where(User.status == "active"))
    online_nodes = db.scalar(select(func.count()).select_from(Node).where(Node.status == "online"))
    active_users_gauge.set(active_users or 0)
    online_nodes_gauge.set(online_nodes or 0)
    data = generate_latest()
    return PlainTextResponse(content=data.decode(), media_type=CONTENT_TYPE_LATEST)


@router.get("/backup/export", response_model=BackupExportResponse)
def export_backup(
    db: Session = Depends(get_db),
    admin=Depends(require_permissions("backup:read")),
) -> BackupExportResponse:
    snapshot = export_backup_snapshot(db)
    write_audit(
        db,
        admin.username,
        "backup.export",
        "snapshot",
        "latest",
        {
            "profiles_total": len(snapshot["profiles"]),
            "users_total": len(snapshot["users"]),
            "nodes_total": len(snapshot["nodes"]),
            "inbounds_total": len(snapshot["inbounds"]),
        },
    )
    db.commit()
    return BackupExportResponse(**snapshot)


@router.post("/backup/import/preview", response_model=BackupImportPreviewResponse)
def preview_backup_import(
    payload: BackupImportPreviewRequest,
    _: str = Depends(require_permissions("backup:write")),
) -> BackupImportPreviewResponse:
    preview = preview_backup_snapshot(payload.snapshot)
    return BackupImportPreviewResponse(
        profiles_total=preview.profiles_total,
        users_total=preview.users_total,
        nodes_total=preview.nodes_total,
        inbounds_total=preview.inbounds_total,
        assignments_total=preview.assignments_total,
        subscriptions_total=preview.subscriptions_total,
        warnings=preview.warnings,
    )


@router.post("/backup/import/apply", response_model=BackupImportApplyResponse)
def apply_backup_import(
    payload: BackupImportApplyRequest,
    db: Session = Depends(get_db),
    admin=Depends(require_permissions("backup:write")),
) -> BackupImportApplyResponse:
    result = apply_backup_snapshot(db, payload.snapshot, payload.mode)
    write_audit(
        db,
        admin.username,
        "backup.import",
        "snapshot",
        payload.mode,
        {
            "mode": result.mode,
            "profiles_created": result.profiles_created,
            "profiles_updated": result.profiles_updated,
            "users_created": result.users_created,
            "users_updated": result.users_updated,
            "nodes_created": result.nodes_created,
            "nodes_updated": result.nodes_updated,
            "inbounds_created": result.inbounds_created,
            "inbounds_updated": result.inbounds_updated,
            "assignments_created": result.assignments_created,
            "assignments_updated": result.assignments_updated,
            "subscriptions_created": result.subscriptions_created,
            "subscriptions_updated": result.subscriptions_updated,
        },
    )
    db.commit()
    return BackupImportApplyResponse(
        mode=result.mode,
        profiles_created=result.profiles_created,
        profiles_updated=result.profiles_updated,
        users_created=result.users_created,
        users_updated=result.users_updated,
        nodes_created=result.nodes_created,
        nodes_updated=result.nodes_updated,
        inbounds_created=result.inbounds_created,
        inbounds_updated=result.inbounds_updated,
        assignments_created=result.assignments_created,
        assignments_updated=result.assignments_updated,
        subscriptions_created=result.subscriptions_created,
        subscriptions_updated=result.subscriptions_updated,
        warnings=result.warnings,
    )
