from sqlalchemy.orm import Session

from .models import AuditLog


def log(db: Session, actor_type: str, action: str, *, actor_id=None, entity="", entity_id=None, **detail):
    """Append an audit row. Never put message bodies or secrets in detail."""
    db.add(AuditLog(actor_type=actor_type, actor_id=actor_id, action=action, entity=entity,
                    entity_id=entity_id, detail=detail))
