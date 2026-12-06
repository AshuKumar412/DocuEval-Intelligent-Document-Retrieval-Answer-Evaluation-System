"""Helper for recording system events in SQLite."""

from typing import Any, Dict, Optional
from sqlalchemy.orm import Session
from app.models.db_models import SystemEvent
from app.core.logging import logger


def record_event(
    db: Session,
    level: str,
    component: str,
    message: str,
    details: Optional[Dict[str, Any]] = None,
) -> None:
    try:
        evt = SystemEvent(
            level=level.upper(),
            component=component,
            message=message,
            details=details,
        )
        db.add(evt)
        db.commit()
    except Exception as exc:
        logger.warning("Failed to persist system event: %s", exc)
        db.rollback()
