from datetime import datetime
from typing import Literal

from pydantic import BaseModel


class SourceStatus(BaseModel):
    last_success_at: datetime | None
    source: Literal["cisa", "github"] | None
    source_url: str | None
    catalog_version: str | None
    date_released: datetime | None
    record_count: int
    last_attempt_at: datetime | None
    last_attempt_ok: bool | None
    stale: bool
    interval_minutes: int
