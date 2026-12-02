"""Audit logging helper for recording critical governance, approval, and lab actions."""

from sqlalchemy.orm import Session
from app.models.system import AuditLog
from app.models.users import User


def record_audit_log(
    db: Session,
    action: str,
    entity_type: str,
    entity_id: str | int = "",
    details: str = "",
    actor: User | None = None,
    ip_address: str = "",
) -> AuditLog:
    entry = AuditLog(
        actor_id=actor.id if actor else None,
        actor_email=actor.email if actor else "system@seeds.vrsiddhartha.ac.in",
        actor_role=actor.role.name if (actor and actor.role) else "SYSTEM",
        action=action,
        entity_type=entity_type,
        entity_id=str(entity_id),
        details=details,
        ip_address=ip_address,
    )
    db.add(entry)
    return entry
