from datetime import UTC, datetime

from sqlalchemy.orm import Session

from app.models.entities import AuditLog


def write_audit(
    db: Session,
    actor: str,
    action: str,
    object_type: str,
    object_id: str,
    diff: dict,
) -> None:
    db.add(
        AuditLog(
            actor=actor,
            action=action,
            object_type=object_type,
            object_id=object_id or "unknown",
            diff=diff,
            timestamp=datetime.now(UTC),
        )
    )
