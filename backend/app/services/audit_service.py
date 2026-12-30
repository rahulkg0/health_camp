from typing import Optional
from sqlalchemy.orm import Session

from app.models.models import AuditLog, User


def log_audit(
    db: Session,
    action: str,
    target_type: str,
    target_id: Optional[str] = None,
    details: Optional[str] = None,
    actor: Optional[User] = None,
    actor_username: str = "public_portal",
    actor_role: str = "public",
    ip_address: Optional[str] = None,
) -> AuditLog:
    entry = AuditLog(
        actor_id=actor.id if actor else None,
        actor_username=actor.username if actor else actor_username,
        actor_role=actor.role.value if actor else actor_role,
        action=action,
        target_type=target_type,
        target_id=str(target_id) if target_id is not None else None,
        details=details,
        ip_address=ip_address,
    )
    db.add(entry)
    db.flush()
    return entry
