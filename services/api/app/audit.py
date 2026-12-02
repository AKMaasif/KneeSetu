from __future__ import annotations

from sqlalchemy.orm import Session

from app.auth import new_id
from app.models import AuditEvent


def add_audit(db: Session, actor_id: str | None, action: str, case_id: str | None, detail: dict | None = None) -> None:
    # case_id is nullable, so Postgres will not order this insert after the case.
    if case_id is not None:
        db.flush()
    db.add(
        AuditEvent(
            id=new_id(),
            actor_id=actor_id,
            action=action,
            case_id=case_id,
            detail=detail or {},
        )
    )
