from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, Depends
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.config import Settings, get_settings
from app.core.db import get_session
from app.models import SyncLog, Vulnerability
from app.models.sync_log import SUCCESS_STATUSES
from app.schemas.status import SourceStatus

router = APIRouter(prefix="/api/sources", tags=["sources"])


@router.get("/status", response_model=SourceStatus)
def source_status(session: Session = Depends(get_session),
                  settings: Settings = Depends(get_settings)):
    """Hata metinleri bilerek döndürülmez; yalnızca durum bilgisi verilir."""
    latest = select(SyncLog).order_by(SyncLog.id.desc()).limit(1)
    success = session.scalars(latest.where(SyncLog.status.in_(SUCCESS_STATUSES))).first()
    attempt = session.scalars(latest).first()
    count = session.scalar(select(func.count()).select_from(Vulnerability)
                           .where(Vulnerability.removed_at.is_(None)))
    interval = settings.sync_interval_minutes
    return SourceStatus(
        last_success_at=success.completed_at if success else None,
        source=success.source if success else None,
        source_url=dict(settings.sources)[success.source] if success else None,
        catalog_version=success.catalog_version if success else None,
        date_released=success.date_released if success else None,
        record_count=count,
        last_attempt_at=attempt.completed_at if attempt else None,
        last_attempt_ok=attempt.status in SUCCESS_STATUSES if attempt else None,
        stale=success is None
        or datetime.now(timezone.utc) - success.completed_at > timedelta(minutes=3 * interval),
        interval_minutes=interval,
    )
