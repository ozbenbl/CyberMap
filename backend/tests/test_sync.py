import pytest
from sqlalchemy import select, text
from sqlalchemy.orm import Session

from app.models import SyncLog, Vulnerability
from app.services.sync import LOCK_KEY, run_sync
from tests.helpers import SOURCES, FakeSources, feed, record


def rows(engine, model):
    with Session(engine) as session:
        return session.scalars(select(model).order_by(model.id)).all()


def sync(engine, **responses):
    fake = FakeSources(**responses)
    return run_sync(engine, SOURCES, fetch=fake), fake


def test_initial_import(engine):
    outcome, _ = sync(engine, cisa=feed([record(1), record(2)]))
    assert (outcome.status, outcome.source, outcome.added) == ("updated", "cisa", 2)
    assert all(v.from_initial_import for v in rows(engine, Vulnerability))


def test_304_is_success_and_uses_etag(engine):
    sync(engine, cisa=feed([record(1)]))
    outcome, fake = sync(engine, cisa="304")
    assert outcome.status == "unchanged"
    assert fake.calls == [(SOURCES[0][1], '"etag-1"')]
    assert rows(engine, SyncLog)[-1].content_sha256 == rows(engine, SyncLog)[0].content_sha256


def test_same_body_is_unchanged_and_no_duplicates(engine):
    body = feed([record(1), record(2)])
    sync(engine, cisa=body)
    outcome, _ = sync(engine, cisa=body)
    assert outcome.status == "unchanged"
    assert len(rows(engine, Vulnerability)) == 2


def test_changed_content_with_same_version_is_applied(engine):
    sync(engine, cisa=feed([record(1), record(2)]))
    first_seen = rows(engine, Vulnerability)[0].first_seen_at
    outcome, _ = sync(engine, cisa=feed([record(1, product="Yeni"), record(2), record(3)]))
    assert (outcome.added, outcome.updated) == (1, 1)
    found = {v.cve_id: v for v in rows(engine, Vulnerability)}
    assert len(found) == 3
    assert found["CVE-2026-00001"].product == "Yeni"
    assert found["CVE-2026-00001"].first_seen_at == first_seen
    assert found["CVE-2026-00001"].from_initial_import
    assert not found["CVE-2026-00003"].from_initial_import


def test_unknown_field_is_kept(engine):
    sync(engine, cisa=feed([record(1, yeniAlan="x")], baskaAlan=1))
    assert rows(engine, Vulnerability)[0].raw_record["yeniAlan"] == "x"


def test_removed_and_restored(engine):
    full = [record(n) for n in range(1, 21)]
    sync(engine, cisa=feed(full))
    assert sync(engine, cisa=feed(full[:-1]))[0].removed == 1
    assert rows(engine, Vulnerability)[-1].removed_at is not None
    assert sync(engine, cisa=feed(full))[0].updated == 1
    assert all(v.removed_at is None for v in rows(engine, Vulnerability))


def test_fallback_to_mirror(engine):
    outcome, _ = sync(engine, github=feed([record(1)]))
    assert outcome.source == "github"
    assert [(e.source, e.status) for e in rows(engine, SyncLog)] == [
        ("cisa", "failed"), ("github", "updated")]


def test_returning_source_does_not_reuse_other_sources_etag(engine):
    sync(engine, cisa=feed([record(1)]))
    sync(engine, github=feed([record(1), record(2)]))
    _, fake = sync(engine, cisa=feed([record(1), record(2)]))
    assert fake.calls == [(SOURCES[0][1], None)]


def test_stale_mirror_is_rejected(engine):
    sync(engine, cisa=feed([record(1), record(2)]))
    outcome, _ = sync(engine, github=feed([record(1)], released="2026-12-01T00:00:00Z"))
    assert outcome.status == "failed"
    assert rows(engine, SyncLog)[-1].status == "rejected"
    assert all(v.removed_at is None for v in rows(engine, Vulnerability))


def test_shrunk_catalog_is_rejected(engine):
    sync(engine, cisa=feed([record(n) for n in range(1, 21)]))
    outcome, _ = sync(engine, cisa=feed([record(1)]))
    assert outcome.status == "failed"
    assert all(v.removed_at is None for v in rows(engine, Vulnerability))


@pytest.mark.parametrize("bad", [
    b"<html>",
    b'{"catalogVersion": "1"',
    feed([record(1)], count=5),
    feed([record(1)], count="1"),
    feed([record(1), record(1)]),
    feed([record(1, product="  ")]),
    feed([record(1, vendorProject=7)]),
    feed([record(1, dueDate="15.12.2026")]),
    feed([record(1)], released="2026-12-10"),
    feed([]),
])
def test_bad_file_changes_nothing(engine, bad):
    sync(engine, cisa=feed([record(9)]))
    outcome, _ = sync(engine, cisa=bad)
    assert outcome.status == "failed"
    assert [v.cve_id for v in rows(engine, Vulnerability)] == ["CVE-2026-00009"]
    assert rows(engine, SyncLog)[-2].source == "cisa"
    assert rows(engine, SyncLog)[-2].error_message


def test_database_error_rolls_back_everything(engine):
    # NUL karakteri doğrulamadan geçer ama PostgreSQL kabul etmez.
    outcome, _ = sync(engine, cisa=feed([record(1), record(2, notes="a\u0000b")]))
    assert outcome.status == "failed"
    assert rows(engine, Vulnerability) == []
    assert rows(engine, SyncLog)[0].error_message.startswith("Veritabanı hatası")


def test_parallel_sync_is_skipped(engine):
    with engine.connect() as holder:
        holder.execute(text("SELECT pg_advisory_lock(:k)"), {"k": LOCK_KEY})
        try:
            outcome, fake = sync(engine, cisa=feed([record(1)]))
        finally:
            holder.execute(text("SELECT pg_advisory_unlock(:k)"), {"k": LOCK_KEY})
    assert outcome.status == "locked" and fake.calls == []
