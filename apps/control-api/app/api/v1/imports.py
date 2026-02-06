from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.api.deps import require_permissions
from app.db.session import get_db
from app.schemas.imports import (
    ImportApplyResponse,
    ImportPreviewResponse,
    ImportPreviewSummary,
    ImportRequest,
)
from app.services.audit import write_audit
from app.services.importers import (
    ImportApplyOptions,
    ImportSource,
    apply_import,
    build_preview_metadata,
    normalize_import,
)

router = APIRouter(prefix="/import", tags=["import"])


def _preview(
    db: Session,
    source: ImportSource,
    payload: dict,
    default_node_name: str,
) -> ImportPreviewResponse:
    normalized = normalize_import(source, payload)
    metadata = build_preview_metadata(
        db,
        normalized=normalized,
        default_node_name=default_node_name,
    )
    summary = ImportPreviewSummary(
        source=source,
        users_total=len(normalized.users),
        inbounds_total=len(normalized.inbounds),
        subscriptions_hint=sum(1 for user in normalized.users if user.has_subscription),
        assignable_relations=sum(len(user.protocols) for user in normalized.users),
        warnings=normalized.warnings,
    )
    return ImportPreviewResponse(
        summary=summary,
        sample_users=[
            {
                "username": user.username,
                "status": user.status,
                "protocols": user.protocols,
                "quota_bytes": user.quota_bytes,
            }
            for user in normalized.users[:5]
        ],
        sample_inbounds=[
            {
                "name": inbound.name,
                "protocol": inbound.protocol,
                "port": inbound.port,
                "transport": inbound.transport,
                "tls_mode": inbound.tls_mode,
            }
            for inbound in normalized.inbounds[:5]
        ],
        detected_protocols=metadata.detected_protocols,
        available_inbounds=metadata.available_inbounds,
        suggested_protocol_map=metadata.suggested_protocol_map,
        port_conflicts=metadata.port_conflicts,
    )


@router.post("/marzban/preview", response_model=ImportPreviewResponse)
def preview_marzban(
    request: ImportRequest,
    db: Session = Depends(get_db),
    _: str = Depends(require_permissions("imports:preview")),
) -> ImportPreviewResponse:
    return _preview(
        db=db,
        source="marzban",
        payload=request.payload,
        default_node_name=request.default_node_name,
    )


@router.post("/3x-ui/preview", response_model=ImportPreviewResponse)
def preview_3xui(
    request: ImportRequest,
    db: Session = Depends(get_db),
    _: str = Depends(require_permissions("imports:preview")),
) -> ImportPreviewResponse:
    return _preview(
        db=db,
        source="3x-ui",
        payload=request.payload,
        default_node_name=request.default_node_name,
    )


@router.post("/marzban/apply", response_model=ImportApplyResponse)
def apply_marzban(
    request: ImportRequest,
    db: Session = Depends(get_db),
    admin=Depends(require_permissions("imports:apply")),
) -> ImportApplyResponse:
    normalized = normalize_import("marzban", request.payload)
    result = apply_import(
        db,
        source="marzban",
        normalized=normalized,
        default_node_name=request.default_node_name,
        default_node_host=request.default_node_host,
        options=ImportApplyOptions(
            conflict_strategy=request.conflict_strategy,
            create_missing_inbounds=request.create_missing_inbounds,
            protocol_inbound_map=request.protocol_inbound_map,
        ),
    )

    write_audit(
        db,
        admin.username,
        "import",
        "migration",
        result.node_id,
        {
            "source": result.source,
            "users_created": result.users_created,
            "users_updated": result.users_updated,
            "inbounds_created": result.inbounds_created,
            "inbounds_overwritten": result.inbounds_overwritten,
            "inbounds_renumbered": result.inbounds_renumbered,
            "assignments_created": result.assignments_created,
            "subscriptions_created": result.subscriptions_created,
        },
    )
    db.commit()

    return ImportApplyResponse(
        source=result.source,
        node_id=result.node_id,
        users_created=result.users_created,
        users_updated=result.users_updated,
        inbounds_created=result.inbounds_created,
        inbounds_overwritten=result.inbounds_overwritten,
        inbounds_renumbered=result.inbounds_renumbered,
        inbounds_skipped=result.inbounds_skipped,
        assignments_created=result.assignments_created,
        subscriptions_created=result.subscriptions_created,
        warnings=result.warnings,
    )


@router.post("/3x-ui/apply", response_model=ImportApplyResponse)
def apply_3xui(
    request: ImportRequest,
    db: Session = Depends(get_db),
    admin=Depends(require_permissions("imports:apply")),
) -> ImportApplyResponse:
    normalized = normalize_import("3x-ui", request.payload)
    result = apply_import(
        db,
        source="3x-ui",
        normalized=normalized,
        default_node_name=request.default_node_name,
        default_node_host=request.default_node_host,
        options=ImportApplyOptions(
            conflict_strategy=request.conflict_strategy,
            create_missing_inbounds=request.create_missing_inbounds,
            protocol_inbound_map=request.protocol_inbound_map,
        ),
    )

    write_audit(
        db,
        admin.username,
        "import",
        "migration",
        result.node_id,
        {
            "source": result.source,
            "users_created": result.users_created,
            "users_updated": result.users_updated,
            "inbounds_created": result.inbounds_created,
            "inbounds_overwritten": result.inbounds_overwritten,
            "inbounds_renumbered": result.inbounds_renumbered,
            "assignments_created": result.assignments_created,
            "subscriptions_created": result.subscriptions_created,
        },
    )
    db.commit()

    return ImportApplyResponse(
        source=result.source,
        node_id=result.node_id,
        users_created=result.users_created,
        users_updated=result.users_updated,
        inbounds_created=result.inbounds_created,
        inbounds_overwritten=result.inbounds_overwritten,
        inbounds_renumbered=result.inbounds_renumbered,
        inbounds_skipped=result.inbounds_skipped,
        assignments_created=result.assignments_created,
        subscriptions_created=result.subscriptions_created,
        warnings=result.warnings,
    )
