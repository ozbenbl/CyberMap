"""Otomatik senkronizasyon süreci. API'den ayrı ve tek kopya çalışır.

    python -m app.worker          # hemen ve sonra SYNC_INTERVAL_MINUTES aralığıyla
    python -m app.worker --once   # tek tur; başarısızsa çıkış kodu 1
"""
import argparse
import logging
import sys
from datetime import datetime, timezone

from apscheduler.schedulers.blocking import BlockingScheduler

from app.core.config import get_settings
from app.core.db import get_engine
from app.services.sync import Outcome, run_sync

log = logging.getLogger("cybermap.worker")


def sync_once() -> Outcome:
    try:
        return run_sync(get_engine(), get_settings().sources)
    except Exception as error:  # ör. veritabanı kapalı: süreç ayakta kalmalı
        log.error("Senkron çalıştırılamadı: %s", type(error).__name__, exc_info=True)
        return Outcome("failed")


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="CISA KEV senkronizasyonu")
    parser.add_argument("--once", action="store_true", help="tek tur çalıştır ve çık")
    args = parser.parse_args(argv)
    logging.basicConfig(level=logging.INFO,
                        format="%(asctime)s %(levelname)s %(name)s %(message)s")
    logging.getLogger("httpx").setLevel(logging.WARNING)

    if args.once:
        return 0 if sync_once().status in ("updated", "unchanged") else 1

    minutes = get_settings().sync_interval_minutes
    scheduler = BlockingScheduler(timezone=timezone.utc)
    scheduler.add_job(sync_once, "interval", minutes=minutes, max_instances=1, coalesce=True,
                      misfire_grace_time=60, next_run_time=datetime.now(timezone.utc))
    log.info("Zamanlayıcı başladı: her %d dakikada bir", minutes)
    try:
        scheduler.start()
    except (KeyboardInterrupt, SystemExit):
        log.info("Zamanlayıcı durduruldu")
    return 0


if __name__ == "__main__":
    sys.exit(main())
