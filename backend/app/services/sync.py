"""KEV senkronizasyonu: indir, doğrula, karşılaştır, tek işlemde yaz, logla."""
import hashlib
import json
import logging
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone

from pydantic import ValidationError
from sqlalchemy import Engine, func, select, text, update
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.models import SyncLog, Vulnerability
from app.models.sync_log import SUCCESS_STATUSES
from app.schemas.kev import KevFeed
from app.services import kev_client

log = logging.getLogger("cybermap.sync")

LOCK_KEY = 0x4B4556  # "KEV": aynı anda tek senkron
FULL_FETCH_EVERY = timedelta(hours=24)
MIN_KEPT_RATIO = 0.9  # katalog bir seferde %10'dan fazla küçülürse uygulanmaz
BATCH = 500


class Rejected(Exception):
    """Dosya okunabildi ama güvenlik kuralları nedeniyle uygulanmadı."""


@dataclass(frozen=True)
class Outcome:
    status: str  # updated | unchanged | failed | locked
    source: str | None = None
    added: int = 0
    updated: int = 0
    removed: int = 0


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


def run_sync(engine: Engine, sources: list[tuple[str, str]], fetch=None) -> Outcome:
    """Kaynakları sırayla dener; ilk başarılı kaynakta durur."""
    fetch = fetch or kev_client.fetch
    with engine.connect() as lock:
        if not lock.scalar(text("SELECT pg_try_advisory_lock(:k)"), {"k": LOCK_KEY}):
            log.warning("Başka bir senkron çalışıyor; bu tur atlandı")
            return Outcome("locked")
        lock.commit()
        try:
            for name, url in sources:
                outcome = _try_source(engine, name, url, fetch)
                if outcome:
                    return outcome
            log.error("Hiçbir kaynak kullanılamadı; son başarılı veri korunuyor")
            return Outcome("failed")
        finally:
            lock.execute(text("SELECT pg_advisory_unlock(:k)"), {"k": LOCK_KEY})
            lock.commit()


def _try_source(engine, name, url, fetch) -> Outcome | None:
    started = utcnow()
    http_status = None
    try:
        with Session(engine) as session, session.begin():
            previous = session.scalars(
                select(SyncLog).where(SyncLog.status.in_(SUCCESS_STATUSES))
                .order_by(SyncLog.id.desc()).limit(1)).first()
            # Koşullu istek yalnızca veritabanındaki veri bu kaynaktan geldiyse anlamlıdır.
            same_source = previous is not None and previous.source == name
            last_full = session.scalar(
                select(func.max(SyncLog.completed_at)).where(
                    SyncLog.source == name, SyncLog.http_status == 200,
                    SyncLog.status.in_(SUCCESS_STATUSES)))
            conditional = same_source and last_full and started - last_full < FULL_FETCH_EVERY

            result = fetch(url, previous.etag if conditional else None,
                           previous.last_modified if conditional else None)
            http_status = result.status
            entry = SyncLog(source=name, started_at=started, http_status=result.status,
                            etag=result.etag, last_modified=result.last_modified,
                            records_fetched=0, records_added=0, records_updated=0,
                            records_removed=0)

            sha256 = hashlib.sha256(result.body).hexdigest() if result.status == 200 else None
            if result.status == 304 or (same_source and sha256 == previous.content_sha256):
                entry.status = "unchanged"
                entry.content_sha256 = previous.content_sha256
                entry.catalog_version = previous.catalog_version
                entry.date_released = previous.date_released
            else:
                raw = json.loads(result.body.decode("utf-8-sig"))
                feed = KevFeed.model_validate(raw)
                if previous and feed.dateReleased < previous.date_released:
                    raise Rejected(
                        f"dosya son uygulanandan eski ({feed.dateReleased.isoformat()})")
                added, changed, removed = _apply(session, name, url, raw, feed)
                entry.status = "updated" if added or changed or removed else "unchanged"
                entry.content_sha256 = sha256
                entry.catalog_version = feed.catalogVersion
                entry.date_released = feed.dateReleased
                entry.records_fetched = feed.count
                entry.records_added, entry.records_updated = added, changed
                entry.records_removed = removed
            entry.completed_at = utcnow()
            session.add(entry)  # veri ve log aynı işlemde onaylanır
            outcome = Outcome(entry.status, name, entry.records_added,
                              entry.records_updated, entry.records_removed)
        log.info("Kaynak=%s durum=%s yeni=%d güncellenen=%d kaldırılan=%d", name,
                 outcome.status, outcome.added, outcome.updated, outcome.removed)
        return outcome
    except Exception as error:  # sonraki kaynak denenmeli
        status = "rejected" if isinstance(error, Rejected) else "failed"
        message = _describe(error)
        log.error("Kaynak=%s durum=%s neden=%s", name, status, message,
                  exc_info=not isinstance(error, (Rejected, kev_client.SourceError, ValueError)))
        with Session(engine) as session, session.begin():
            session.add(SyncLog(source=name, started_at=started, completed_at=utcnow(),
                                status=status, error_message=message, http_status=http_status))
        return None


def _describe(error: Exception) -> str:
    """Loga yazılacak kısa açıklama; SQL ve parametre içermez."""
    if isinstance(error, ValidationError):
        parts = [f"{'.'.join(map(str, e['loc'])) or 'dosya'}: {e['msg']}"
                 for e in error.errors(include_input=False)[:5]]
        return f"Doğrulama ({error.error_count()} hata): " + "; ".join(parts)
    if isinstance(error, SQLAlchemyError):
        return f"Veritabanı hatası: {type(error).__name__}"
    return f"{type(error).__name__}: {error}"[:500]


def _row(name: str, url: str, raw: dict, record) -> dict:
    canonical = json.dumps(raw, sort_keys=True, ensure_ascii=False, separators=(",", ":"))
    return {
        "cve_id": record.cveID,
        "vendor_project": record.vendorProject,
        "product": record.product,
        "vulnerability_name": record.vulnerabilityName,
        "short_description": record.shortDescription,
        "required_action": record.requiredAction,
        "date_added": record.dateAdded,
        "due_date": record.dueDate,
        "ransomware_campaign_use": record.knownRansomwareCampaignUse,
        "forensic_triage": record.forensicTriage,
        "notes": record.notes,
        "cwes": record.cwes,
        "source": name,
        "source_url": url,
        "raw_record": raw,
        "content_hash": hashlib.sha256(canonical.encode()).hexdigest(),
    }


def _apply(session: Session, name: str, url: str, raw: dict, feed: KevFeed):
    existing = {
        row.cve_id: row for row in session.execute(select(
            Vulnerability.cve_id, Vulnerability.content_hash, Vulnerability.removed_at))
    }
    active = sum(1 for row in existing.values() if row.removed_at is None)
    if feed.count < active * MIN_KEPT_RATIO:
        raise Rejected(f"katalog beklenmedik biçimde küçüldü ({active} -> {feed.count})")

    now = utcnow()
    writes, added, changed = [], 0, 0
    for raw_record, record in zip(raw["vulnerabilities"], feed.vulnerabilities):
        row = _row(name, url, raw_record, record)
        old = existing.get(record.cveID)
        if old is None:
            added += 1
        elif old.content_hash != row["content_hash"] or old.removed_at is not None:
            changed += 1
        else:
            continue
        writes.append({**row, "from_initial_import": not existing, "removed_at": None,
                       "updated_at": now})

    for start in range(0, len(writes), BATCH):
        statement = insert(Vulnerability).values(writes[start:start + BATCH])
        keep = {"cve_id", "from_initial_import"}  # first_seen_at da korunur
        statement = statement.on_conflict_do_update(
            index_elements=[Vulnerability.cve_id],
            set_={key: statement.excluded[key] for key in writes[0] if key not in keep})
        session.execute(statement)

    in_feed = {record.cveID for record in feed.vulnerabilities}
    gone = [cve for cve, row in existing.items() if row.removed_at is None and cve not in in_feed]
    if gone:
        session.execute(update(Vulnerability).where(Vulnerability.cve_id.in_(gone))
                        .values(removed_at=now, updated_at=now))
    return added, changed, len(gone)
